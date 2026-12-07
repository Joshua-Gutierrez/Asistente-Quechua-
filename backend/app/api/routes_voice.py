"""
Endpoints de Voz (Fase 2):
- POST /api/consultar-voz: Recibe audio del micrófono en RAM, verifica consentimiento previo obligatorio,
  transcribe con ASR Lazy Loading ('qvw' o 'es'), clasifica con NLU determinista, guarda interacción
  anonimizada en MySQL y opcionalmente sintetiza TTS. Destruye todo buffer de voz de usuario al instante.
- POST /api/tts/sintetizar: Genera o repite audio WAV ('normal' o 'velocidad lenta') listo para reproducir.
- GET /api/modelos/estado y POST /api/modelos/liberar-ram: Control transparente de memoria RAM.
"""

import base64
import time
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.routes import _obtener_opciones_tactiles
from app.core.config import settings
from app.core.privacy import anonimizar_consulta
from app.db.database import get_db
from app.db.models import ConocimientoFaq, Interaccion, SesionKiosco
from app.schemas.kiosk import (
    ConsultarVozResponse,
    IdiomaType,
    OpcionTactilFaq,
    PasoVisualSchema,
    SintetizarTTSRequest,
    VelocidadVozType,
)
from app.services.asr_service import asr_manager, obtener_consumo_ram_mb
from app.services.audio_utils import resolver_ejecutable_ffmpeg
from app.services.gemini_service import resolver_consulta_hibrida
from app.services.nlu_service import MENSAJES_SISTEMA, nlu_engine
from app.services.tts_service import ResultadoTTS, tts_manager

router_voice = APIRouter(prefix="/api", tags=["Voz ASR y TTS (Fase 2)"])

# Buffer efímero en RAM del último TTS institucional generado (permite que el reproductor <audio>
# de Swagger UI reproduzca al instante tras un POST sin recalcular en CPU ni tocar disco).
_ultimo_tts_en_ram: Optional[ResultadoTTS] = None


def _construir_respuesta_wav(
    resultado: ResultadoTTS, request: Optional[Request] = None
) -> Response:
    datos = resultado.wav_bytes
    total_len = len(datos)
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store",
        "X-TTS-Idioma": resultado.idioma,
        "X-TTS-Velocidad": resultado.velocidad,
        "X-TTS-Fuente": resultado.fuente,
        "X-TTS-Latencia-Ms": str(resultado.latencia_tts_ms),
        "Content-Disposition": f'inline; filename="rimay_{resultado.idioma}_{resultado.velocidad}.wav"',
    }

    # Soporte completo HTTP 206 Partial Content para que Chrome/Edge <audio> reproduzca
    # respuestas largas hasta el final sin cortarse a mitad del párrafo y permita adelantar/retroceder.
    range_header = request.headers.get("range") if request else None
    if range_header and range_header.startswith("bytes="):
        try:
            rango = range_header.replace("bytes=", "").split(",")[0].strip()
            inicio_str, fin_str = rango.split("-")
            inicio = int(inicio_str) if inicio_str else 0
            fin = int(fin_str) if fin_str else total_len - 1
            inicio = max(0, min(inicio, total_len - 1))
            fin = max(inicio, min(fin, total_len - 1))
            fragmento = datos[inicio : fin + 1]
            headers["Content-Range"] = f"bytes {inicio}-{fin}/{total_len}"
            headers["Content-Length"] = str(len(fragmento))
            return Response(
                content=fragmento,
                status_code=status.HTTP_206_PARTIAL_CONTENT,
                media_type="audio/wav",
                headers=headers,
            )
        except Exception:
            pass

    headers["Content-Length"] = str(total_len)
    return Response(content=datos, media_type="audio/wav", headers=headers)


def _ejecutar_tts_desde_parametros(
    db: Session,
    idioma: str,
    velocidad: VelocidadVozType,
    faq_codigo: Optional[str],
    interaccion_id: Optional[int],
    texto_libre: Optional[str],
) -> ResultadoTTS:
    global _ultimo_tts_en_ram
    texto_objetivo: Optional[str] = None
    ruta_pregrabada: Optional[str] = None
    idioma_efectivo: str = idioma

    if interaccion_id is not None:
        inter = db.query(Interaccion).filter(Interaccion.id == interaccion_id).first()
        if not inter:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No existe la interacción con id={interaccion_id}.",
            )
        texto_objetivo = inter.respuesta_dada
        idioma_efectivo = inter.idioma
        if inter.faq:
            ruta_pregrabada = (
                inter.faq.ruta_audio_es if idioma_efectivo == "es" else inter.faq.ruta_audio_qvw
            )

    elif faq_codigo:
        faq = (
            db.query(ConocimientoFaq)
            .filter(
                ConocimientoFaq.codigo == faq_codigo.strip().upper(),
                ConocimientoFaq.vigente.is_(True),
            )
            .first()
        )
        if not faq:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No existe una FAQ vigente con código '{faq_codigo}'.",
            )
        texto_objetivo = faq.respuesta_es if idioma_efectivo == "es" else faq.respuesta_qvw
        ruta_pregrabada = faq.ruta_audio_es if idioma_efectivo == "es" else faq.ruta_audio_qvw

    elif texto_libre:
        texto_objetivo = texto_libre.strip()

    if not texto_objetivo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe enviar 'faq_codigo', 'interaccion_id' o 'texto_libre' para sintetizar audio.",
        )

    try:
        resultado = tts_manager.sintetizar(
            texto=texto_objetivo,
            idioma=idioma_efectivo,  # type: ignore[arg-type]
            velocidad=velocidad,
            ruta_audio_pregrabado=ruta_pregrabada,
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err)
        ) from val_err
    except RuntimeError as run_err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(run_err)
        ) from run_err

    _ultimo_tts_en_ram = resultado
    return resultado


@router_voice.post(
    "/consultar-voz",
    response_model=ConsultarVozResponse,
    summary="5. Consulta completa por VOZ en RAM (ASR Lazy Loading + NLU + Registro BD + TTS opcional)",
)
async def consultar_por_voz(
    codigo_sesion: str = Form(
        ...,
        description="Código de sesión activa con consentimiento de voz aceptado.",
    ),
    idioma: IdiomaType = Form(
        ...,
        description="Idioma seleccionado por el usuario ('es' o 'qvw').",
    ),
    archivo_audio: UploadFile = File(
        ...,
        description="Audio capturado (.webm, .ogg, .wav, .mp3). Se procesa 100 % en RAM y nunca se guarda en disco.",
    ),
    velocidad_respuesta: VelocidadVozType = Form(
        default="normal",
        description="Velocidad deseada si se incluye síntesis de voz ('normal' o 'lenta').",
    ),
    incluir_audio_base64: bool = Form(
        default=False,
        description="True para recibir el WAV de respuesta en base64 dentro del mismo JSON; False para pedirlo luego vía /api/tts/sintetizar.",
    ),
    db: Session = Depends(get_db),
) -> ConsultarVozResponse:
    inicio_total = time.perf_counter()
    ahora = datetime.now()
    raw_bytes: Optional[bytes] = None

    try:
        # 1. Verificación legal obligatoria ANTES de procesar el audio (Ley N.° 29733)
        sesion = (
            db.query(SesionKiosco)
            .filter(SesionKiosco.codigo_sesion == codigo_sesion)
            .first()
        )
        if not sesion or not sesion.consentimiento_voz:
            await archivo_audio.close()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Captura de voz bloqueada (Ley N.° 29733): la sesión no existe o no aceptó "
                    "el consentimiento previo en POST /api/consentimiento."
                ),
            )

        # 2. Lectura acotada en memoria RAM (sin archivos temporales)
        limite_bytes = settings.MAX_AUDIO_UPLOAD_MB * 1024 * 1024
        raw_bytes = await archivo_audio.read(limite_bytes + 1)
        await archivo_audio.close()

        if not raw_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El archivo de audio enviado está vacío.",
            )
        if len(raw_bytes) > limite_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"El audio supera el límite máximo de {settings.MAX_AUDIO_UPLOAD_MB} MB.",
            )

        # 3. Reconocimiento de voz (ASR) en memoria con Lazy Loading
        try:
            res_asr = asr_manager.transcribir_en_memoria(raw_bytes, idioma)
        except ValueError as val_err:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(val_err),
            ) from val_err
        except RuntimeError as run_err:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(run_err),
            ) from run_err

    finally:
        # Destrucción inmediata de los bytes crudos subidos por el usuario
        if raw_bytes is not None:
            del raw_bytes

    sesion.idioma_escogido = idioma
    if sesion.estado_sesion == "iniciada":
        sesion.estado_sesion = "en_curso"

    texto_asr = res_asr.texto.strip()
    pregunta_segura = (
        anonimizar_consulta(texto_asr) if texto_asr else "[AUDIO_SIN_VOZ_RECONOCIBLE]"
    )

    umbral = (
        settings.NLU_CONFIDENCE_THRESHOLD_ES
        if idioma == "es"
        else settings.NLU_CONFIDENCE_THRESHOLD_QVW
    )
    opciones_sugeridas: List[OpcionTactilFaq] = []
    faq_encontrada: Optional[ConocimientoFaq] = None
    confianza = 0.0
    categoria_detectada: Optional[str] = None
    es_clinica = False
    resuelto_por_nlu = False
    respuesta_custom: Optional[str] = None
    pasos_estructurados: List[PasoVisualSchema] = []
    motor_nlu_usado = "sin_voz"
    origen_respuesta = "faq_oficial"

    # 4. Clasificación Híbrida (Gemini Interactions API -> fallback TF-IDF local)
    if texto_asr:
        res_hibrido = resolver_consulta_hibrida(
            db=db,
            codigo_sesion=sesion.codigo_sesion,
            pregunta_segura=pregunta_segura,
            idioma=idioma,
        )
        resuelto_por_nlu = res_hibrido["resuelto"]
        es_clinica = res_hibrido["es_clinica"]
        faq_encontrada = res_hibrido["faq"]
        categoria_detectada = res_hibrido["categoria_detectada"]
        confianza = res_hibrido["confianza"]
        umbral = res_hibrido["umbral"]
        respuesta_custom = res_hibrido["respuesta_custom"]
        pasos_estructurados = [
            PasoVisualSchema(**p) for p in res_hibrido["pasos_estructurados"]
        ]
        motor_nlu_usado = res_hibrido["motor_nlu_usado"]
        origen_respuesta = res_hibrido.get("origen_respuesta", "faq_oficial")

    # 5. Reglas de flujo de respuesta (máximo 2 intentos fallidos por voz)
    ruta_pregrabada: Optional[str] = None
    if resuelto_por_nlu:
        if respuesta_custom:
            respuesta_texto = respuesta_custom
        elif faq_encontrada:
            respuesta_texto = (
                faq_encontrada.respuesta_es if idioma == "es" else faq_encontrada.respuesta_qvw
            )
        else:
            respuesta_texto = MENSAJES_SISTEMA[idioma]["baja_confianza"]

        if faq_encontrada:
            ruta_pregrabada = (
                faq_encontrada.ruta_audio_es if idioma == "es" else faq_encontrada.ruta_audio_qvw
            )
        estado_val = (
            "validado_es"
            if idioma == "es"
            else (
                faq_encontrada.estado_validacion_qvw
                if faq_encontrada
                else "pendiente_validacion_nativa"
            )
        )
        resultado = "resuelta"
        requirio_facilitador = False
        sesion.intentos_fallidos_voz = 0
        faq_codigo = faq_encontrada.codigo if faq_encontrada else None
        faq_id = faq_encontrada.id if faq_encontrada else None

    elif es_clinica:
        respuesta_texto = MENSAJES_SISTEMA[idioma]["alerta_clinica"]
        estado_val = "validado_es" if idioma == "es" else "pendiente_validacion_nativa"
        resultado = "derivada"
        requirio_facilitador = True
        sesion.requirio_facilitador = True
        sesion.estado_sesion = "derivada"
        faq_codigo = None
        faq_id = None

    else:
        sesion.intentos_fallidos_voz += 1
        opciones_sugeridas = _obtener_opciones_tactiles(db, idioma)
        estado_val = "validado_es" if idioma == "es" else "pendiente_validacion_nativa"
        faq_codigo = None
        faq_id = None
        if not categoria_detectada:
            categoria_detectada = "sin_voz" if not texto_asr else "fuera_alcance"

        if sesion.intentos_fallidos_voz >= settings.MAX_VOICE_FAILED_ATTEMPTS:
            respuesta_texto = MENSAJES_SISTEMA[idioma]["derivacion_facilitador"]
            resultado = "derivada"
            requirio_facilitador = True
            sesion.requirio_facilitador = True
            sesion.estado_sesion = "derivada"
        else:
            respuesta_texto = MENSAJES_SISTEMA[idioma]["baja_confianza"]
            resultado = "baja_confianza"
            requirio_facilitador = False

    # 6. Síntesis TTS opcional en la misma petición
    audio_b64: Optional[str] = None
    fuente_tts: Optional[str] = None
    if incluir_audio_base64:
        res_tts = tts_manager.sintetizar(
            texto=respuesta_texto,
            idioma=idioma,
            velocidad=velocidad_respuesta,
            ruta_audio_pregrabado=ruta_pregrabada,
        )
        audio_b64 = base64.b64encode(res_tts.wav_bytes).decode("ascii")
        fuente_tts = res_tts.fuente

    # 7. Persistencia en MySQL (sesión + interacción con tiempo acumulado desde inicio)
    tiempo_atencion_seg = max(0, int((ahora - sesion.fecha_inicio).total_seconds()))
    latencia_total_ms = max(1, int((time.perf_counter() - inicio_total) * 1000))

    sesion.total_consultas += 1
    sesion.fecha_fin = ahora
    sesion.tiempo_atencion_segundos = tiempo_atencion_seg

    nueva_interaccion = Interaccion(
        sesion_id=sesion.id,
        codigo_sesion=sesion.codigo_sesion,
        fecha_hora=ahora,
        idioma=idioma,
        modo_entrada="voz",
        pregunta_usuario=pregunta_segura,
        respuesta_dada=respuesta_texto,
        categoria_detectada=categoria_detectada,
        faq_id=faq_id,
        confianza_nlu=confianza,
        tiempo_atencion_segundos=tiempo_atencion_seg,
        duracion_procesamiento_ms=latencia_total_ms,
        intentos=max(1, sesion.intentos_fallidos_voz if not resuelto_por_nlu else 1),
        resultado=resultado,
        requirio_facilitador=requirio_facilitador,
    )
    db.add(nueva_interaccion)
    db.commit()
    db.refresh(nueva_interaccion)

    return ConsultarVozResponse(
        interaccion_id=nueva_interaccion.id,
        codigo_sesion=sesion.codigo_sesion,
        idioma=idioma,
        texto_transcrito_asr=pregunta_segura,
        pregunta_registrada=pregunta_segura,
        respuesta=respuesta_texto,
        categoria_detectada=categoria_detectada,
        faq_codigo=faq_codigo,
        confianza_nlu=confianza,
        umbral_aplicado=umbral,
        resultado=resultado,
        requirio_facilitador=requirio_facilitador,
        intentos_fallidos_voz=sesion.intentos_fallidos_voz,
        tiempo_atencion_segundos=tiempo_atencion_seg,
        fecha_hora_consulta=ahora,
        motor_asr=res_asr.motor_usado,
        duracion_audio_usuario_seg=res_asr.duracion_audio_seg,
        latencia_asr_ms=res_asr.latencia_asr_ms,
        latencia_total_ms=latencia_total_ms,
        hubo_cambio_modelo_ram=res_asr.hubo_cambio_modelo_ram,
        estado_validacion_texto=estado_val,
        motor_nlu_usado=motor_nlu_usado,
        origen_respuesta=origen_respuesta,
        pasos_estructurados=pasos_estructurados,
        opciones_tactiles_sugeridas=opciones_sugeridas,
        audio_wav_base64=audio_b64,
        fuente_tts=fuente_tts,
    )


@router_voice.post(
    "/tts/sintetizar",
    response_class=Response,
    responses={
        200: {
            "content": {
                "audio/wav": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
            "description": "Audio WAV binario reproducible directamente (soporta 'Repetir' y 'Velocidad lenta').",
        }
    },
    summary="6A. Sintetizar audio WAV de una respuesta (POST JSON)",
)
def sintetizar_audio_respuesta(
    payload: SintetizarTTSRequest,
    db: Session = Depends(get_db),
) -> Response:
    resultado = _ejecutar_tts_desde_parametros(
        db=db,
        idioma=payload.idioma,
        velocidad=payload.velocidad,
        faq_codigo=payload.faq_codigo,
        interaccion_id=payload.interaccion_id,
        texto_libre=payload.texto_libre,
    )
    return _construir_respuesta_wav(resultado)


@router_voice.get(
    "/tts/sintetizar",
    response_class=Response,
    responses={
        200: {
            "content": {
                "audio/wav": {
                    "schema": {"type": "string", "format": "binary"}
                }
            },
            "description": "Stream WAV directo para etiqueta HTML5 <audio> y reproductor de Swagger UI.",
        }
    },
    summary="6B. Reproducir audio WAV directamente en navegador o etiqueta <audio> (GET)",
)
def reproducir_audio_respuesta_get(
    request: Request,
    idioma: Optional[IdiomaType] = Query(default=None, description="Idioma ('es' o 'qvw')"),
    velocidad: VelocidadVozType = Query(default="normal", description="'normal' o 'lenta'"),
    faq_codigo: Optional[str] = Query(default=None, description="Código de FAQ, ej. CITA_01"),
    interaccion_id: Optional[int] = Query(default=None, description="ID de interacción previa"),
    texto_libre: Optional[str] = Query(default=None, description="Texto libre administrativo"),
    db: Session = Depends(get_db),
) -> Response:
    # Cuando el reproductor <audio> de Swagger UI llama a GET /api/tts/sintetizar sin parámetros
    # inmediatamente después de un POST, entrega al instante el último WAV generado en RAM.
    if (
        idioma is None
        and faq_codigo is None
        and interaccion_id is None
        and texto_libre is None
        and _ultimo_tts_en_ram is not None
    ):
        return _construir_respuesta_wav(_ultimo_tts_en_ram, request)

    resultado = _ejecutar_tts_desde_parametros(
        db=db,
        idioma=idioma or "es",
        velocidad=velocidad,
        faq_codigo=faq_codigo or ("CITA_01" if not interaccion_id and not texto_libre else None),
        interaccion_id=interaccion_id,
        texto_libre=texto_libre,
    )
    return _construir_respuesta_wav(resultado, request)


@router_voice.get(
    "/modelos/estado",
    summary="Ver estado actual de Lazy Loading en RAM y disponibilidad de ffmpeg",
)
def consultar_estado_modelos() -> dict:
    ffmpeg_path = resolver_ejecutable_ffmpeg()
    return {
        "ffmpeg_disponible": ffmpeg_path is not None,
        "ffmpeg_ruta": ffmpeg_path,
        "asr": asr_manager.estado_memoria(),
        "tts": tts_manager.estado_memoria(),
        "ram_total_backend_mb": obtener_consumo_ram_mb(),
    }


@router_voice.post(
    "/modelos/liberar-ram",
    summary="Descargar manualmente de RAM los modelos ASR y TTS activos",
)
def liberar_modelos_ram() -> dict:
    res_asr = asr_manager.liberar_ram()
    tts_manager.liberar_ram()
    return {
        "status": "ok",
        "detalle_asr": res_asr,
        "ram_actual_backend_mb": obtener_consumo_ram_mb(),
    }
