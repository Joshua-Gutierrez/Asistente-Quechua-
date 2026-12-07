import time
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.privacy import anonimizar_consulta
from app.db.database import get_db
from app.db.models import ConocimientoFaq, ConsentimientoLog, Interaccion, SesionKiosco
from app.schemas.kiosk import (
    ConsentimientoRequest,
    ConsentimientoResponse,
    ConsultarTextoRequest,
    ConsultarTextoResponse,
    FinalizarSesionRequest,
    FinalizarSesionResponse,
    IdiomaType,
    IniciarSesionRequest,
    IniciarSesionResponse,
    OpcionTactilFaq,
    PasoVisualSchema,
)
from app.services.gemini_service import resolver_consulta_hibrida
from app.services.nlu_service import MENSAJES_SISTEMA, nlu_engine

router = APIRouter(prefix="/api", tags=["Kiosco Rimay"])

AVISO_PRIVACIDAD_ES = (
    "AVISO DE PRIVACIDAD (Ley N.° 29733): Rimay procesa su voz únicamente en memoria temporal "
    "para responder consultas administrativas sobre citas, horarios, ubicaciones, documentos y SIS. "
    "No grabamos su voz en disco ni pedimos su DNI o nombre. ¿Acepta usar el micrófono? "
    "(También puede elegir el modo solo pantalla táctil)."
)

AVISO_PRIVACIDAD_QVW = (
    "[PENDIENTE DE VALIDACIÓN NATIVA] WILLAKUY (Ley N.° 29733): Rimayqa rimashqaykita ratullam "
    "uyarin yanapashunaykipaq (citas, horarios, ubicaciones, documentos, SIS). Manam kunkaykita "
    "waqaychanchu nitaq DNIykita icha shutiykita mañakunchu. ¿Micrófonowan rimayta munankichu? "
    "(Mana munashpaqa pantallallata ñitiy)."
)


def _generar_codigo_sesion() -> str:
    marca = datetime.now().strftime("%Y%m%d")
    sufijo = uuid.uuid4().hex[:8].upper()
    return f"RIM-{marca}-{sufijo}"


def _obtener_opciones_tactiles(db: Session, idioma: str) -> List[OpcionTactilFaq]:
    faqs = (
        db.query(ConocimientoFaq)
        .filter(ConocimientoFaq.vigente.is_(True))
        .order_by(ConocimientoFaq.categoria, ConocimientoFaq.codigo)
        .all()
    )
    opciones: List[OpcionTactilFaq] = []
    for f in faqs:
        titulo = f.titulo_es if idioma == "es" else f.titulo_qvw
        opciones.append(
            OpcionTactilFaq(
                codigo=f.codigo,
                categoria=f.categoria,
                titulo=titulo,
            )
        )
    return opciones


@router.post(
    "/sesiones/iniciar",
    response_model=IniciarSesionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="1. Iniciar conversación en el kiosco (arranca cronómetro de atención)",
)
def iniciar_sesion(
    payload: Optional[IniciarSesionRequest] = None,
    db: Session = Depends(get_db),
) -> IniciarSesionResponse:
    ahora = datetime.now()
    codigo = _generar_codigo_sesion()
    idioma_ini = payload.idioma_inicial if payload else None

    nueva_sesion = SesionKiosco(
        codigo_sesion=codigo,
        idioma_escogido=idioma_ini,
        modo_preferido="tactil",
        consentimiento_voz=False,
        fecha_inicio=ahora,
        estado_sesion="iniciada",
    )
    db.add(nueva_sesion)
    db.commit()
    db.refresh(nueva_sesion)

    return IniciarSesionResponse(
        codigo_sesion=nueva_sesion.codigo_sesion,
        fecha_inicio=nueva_sesion.fecha_inicio,
        estado_sesion=nueva_sesion.estado_sesion,
        aviso_privacidad_es=AVISO_PRIVACIDAD_ES,
        aviso_privacidad_qvw=AVISO_PRIVACIDAD_QVW,
    )


@router.post(
    "/consentimiento",
    response_model=ConsentimientoResponse,
    summary="2. Registrar idioma escogido y consentimiento previo de voz (Ley N.° 29733)",
)
def registrar_consentimiento(
    payload: ConsentimientoRequest,
    db: Session = Depends(get_db),
) -> ConsentimientoResponse:
    ahora = datetime.now()
    sesion = (
        db.query(SesionKiosco)
        .filter(SesionKiosco.codigo_sesion == payload.codigo_sesion)
        .first()
    )

    if not sesion:
        sesion = SesionKiosco(
            codigo_sesion=payload.codigo_sesion,
            idioma_escogido=payload.idioma,
            consentimiento_voz=payload.aceptado,
            modo_preferido="voz" if payload.aceptado else "tactil",
            fecha_inicio=ahora,
            estado_sesion="en_curso",
        )
        db.add(sesion)
        db.flush()
    else:
        sesion.idioma_escogido = payload.idioma
        sesion.consentimiento_voz = payload.aceptado
        sesion.modo_preferido = "voz" if payload.aceptado else "tactil"
        if sesion.estado_sesion == "iniciada":
            sesion.estado_sesion = "en_curso"

    registro_log = ConsentimientoLog(
        sesion_id=sesion.id,
        codigo_sesion=payload.codigo_sesion,
        idioma=payload.idioma,
        aceptado=payload.aceptado,
        fecha_hora=ahora,
    )
    db.add(registro_log)
    db.commit()

    modo_habilitado = "voz" if payload.aceptado else "tactil"
    if payload.idioma == "es":
        msg = (
            "Consentimiento aceptado. Captura de voz habilitada en memoria temporal."
            if payload.aceptado
            else "Consentimiento de voz rechazado. Micrófono bloqueado; ruta 100 % táctil activa."
        )
    else:
        msg = (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Ari nirqankim. Kanan micrófonowan rimayta atinkim."
            if payload.aceptado
            else "[PENDIENTE DE VALIDACIÓN NATIVA] Micrófono wichqashqam; pantallallachaw akllay."
        )

    return ConsentimientoResponse(
        codigo_sesion=payload.codigo_sesion,
        idioma=payload.idioma,
        consentimiento_voz=payload.aceptado,
        modo_habilitado=modo_habilitado,
        fecha_hora=ahora,
        mensaje=msg,
    )


@router.post(
    "/consultar-texto",
    response_model=ConsultarTextoResponse,
    summary="3. Consultar al motor NLU determinista (TF-IDF char_wb) y registrar interacción",
)
def consultar_texto(
    payload: ConsultarTextoRequest,
    db: Session = Depends(get_db),
) -> ConsultarTextoResponse:
    inicio_perf = time.perf_counter()
    ahora = datetime.now()

    sesion = (
        db.query(SesionKiosco)
        .filter(SesionKiosco.codigo_sesion == payload.codigo_sesion)
        .first()
    )

    # Bloqueo legal estricto: ninguna entrada por voz puede procesarse sin consentimiento previo
    if payload.modo_entrada == "voz":
        if not sesion or not sesion.consentimiento_voz:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Captura de voz bloqueada (Ley N.° 29733): debe aceptar primero el aviso "
                    "de privacidad en POST /api/consentimiento o usar modo_entrada='tactil'."
                ),
            )

    # Para facilitar pruebas rápidas en Swagger con modo 'texto' o 'tactil', crea sesión si no existe
    if not sesion:
        sesion = SesionKiosco(
            codigo_sesion=payload.codigo_sesion,
            idioma_escogido=payload.idioma,
            modo_preferido=payload.modo_entrada if payload.modo_entrada in ("voz", "tactil") else "tactil",
            consentimiento_voz=False,
            fecha_inicio=ahora,
            estado_sesion="en_curso",
        )
        db.add(sesion)
        db.flush()

    sesion.idioma_escogido = payload.idioma
    if sesion.estado_sesion == "iniciada":
        sesion.estado_sesion = "en_curso"

    # Anonimización preventiva en RAM antes de guardar o procesar (Ley N.° 29733)
    pregunta_segura = anonimizar_consulta(payload.pregunta)

    faq_encontrada: Optional[ConocimientoFaq] = None
    confianza: float = 0.0
    umbral: float = (
        settings.NLU_CONFIDENCE_THRESHOLD_ES
        if payload.idioma == "es"
        else settings.NLU_CONFIDENCE_THRESHOLD_QVW
    )
    categoria_detectada: Optional[str] = None
    es_clinica: bool = False
    resuelto_por_nlu: bool = False
    respuesta_custom: Optional[str] = None
    pasos_estructurados: List[PasoVisualSchema] = []
    motor_nlu_usado: str = "tactil_directo"
    origen_respuesta: str = "faq_oficial"

    # Ruta A: Selección directa por botón táctil (confianza 1.0)
    if payload.faq_codigo_tactil:
        faq_encontrada = (
            db.query(ConocimientoFaq)
            .filter(
                ConocimientoFaq.codigo == payload.faq_codigo_tactil,
                ConocimientoFaq.vigente.is_(True),
            )
            .first()
        )
        if faq_encontrada:
            confianza = 1.0
            categoria_detectada = faq_encontrada.categoria
            resuelto_por_nlu = True

    # Ruta B: Clasificación Híbrida (Gemini Interactions API -> fallback TF-IDF local)
    if not resuelto_por_nlu:
        res_hibrido = resolver_consulta_hibrida(
            db=db,
            codigo_sesion=sesion.codigo_sesion,
            pregunta_segura=pregunta_segura,
            idioma=payload.idioma,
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

    opciones_sugeridas: List[OpcionTactilFaq] = []

    if resuelto_por_nlu:
        if respuesta_custom:
            respuesta_texto = respuesta_custom
        elif faq_encontrada:
            respuesta_texto = (
                faq_encontrada.respuesta_es
                if payload.idioma == "es"
                else faq_encontrada.respuesta_qvw
            )
        else:
            respuesta_texto = MENSAJES_SISTEMA[payload.idioma]["baja_confianza"]

        estado_val = (
            "validado_es"
            if payload.idioma == "es"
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
        respuesta_texto = MENSAJES_SISTEMA[payload.idioma]["alerta_clinica"]
        estado_val = "validado_es" if payload.idioma == "es" else "pendiente_validacion_nativa"
        resultado = "derivada"
        requirio_facilitador = True
        sesion.requirio_facilitador = True
        sesion.estado_sesion = "derivada"
        faq_codigo = None
        faq_id = None

    else:
        # No superó umbral calibrado o está fuera de las 5 categorías: NUNCA inventa respuestas
        sesion.intentos_fallidos_voz += 1
        opciones_sugeridas = _obtener_opciones_tactiles(db, payload.idioma)
        estado_val = "validado_es" if payload.idioma == "es" else "pendiente_validacion_nativa"
        faq_codigo = None
        faq_id = None

        if sesion.intentos_fallidos_voz >= settings.MAX_VOICE_FAILED_ATTEMPTS:
            respuesta_texto = MENSAJES_SISTEMA[payload.idioma]["derivacion_facilitador"]
            resultado = "derivada"
            requirio_facilitador = True
            sesion.requirio_facilitador = True
            sesion.estado_sesion = "derivada"
        else:
            respuesta_texto = MENSAJES_SISTEMA[payload.idioma]["baja_confianza"]
            resultado = "baja_confianza"
            requirio_facilitador = False

    # Cálculo exacto del tiempo de atención desde que se inició la conversación
    tiempo_atencion_seg = max(0, int((ahora - sesion.fecha_inicio).total_seconds()))
    duracion_ms = max(1, int((time.perf_counter() - inicio_perf) * 1000))

    sesion.total_consultas += 1
    sesion.fecha_fin = ahora
    sesion.tiempo_atencion_segundos = tiempo_atencion_seg

    nueva_interaccion = Interaccion(
        sesion_id=sesion.id,
        codigo_sesion=sesion.codigo_sesion,
        fecha_hora=ahora,
        idioma=payload.idioma,
        modo_entrada=payload.modo_entrada,
        pregunta_usuario=pregunta_segura,
        respuesta_dada=respuesta_texto,
        categoria_detectada=categoria_detectada,
        faq_id=faq_id,
        confianza_nlu=confianza,
        tiempo_atencion_segundos=tiempo_atencion_seg,
        duracion_procesamiento_ms=duracion_ms,
        intentos=max(1, sesion.intentos_fallidos_voz if not resuelto_por_nlu else 1),
        resultado=resultado,
        requirio_facilitador=requirio_facilitador,
    )
    db.add(nueva_interaccion)
    db.commit()
    db.refresh(nueva_interaccion)

    return ConsultarTextoResponse(
        interaccion_id=nueva_interaccion.id,
        codigo_sesion=sesion.codigo_sesion,
        idioma=payload.idioma,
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
        estado_validacion_texto=estado_val,
        motor_nlu_usado=motor_nlu_usado,
        origen_respuesta=origen_respuesta,
        pasos_estructurados=pasos_estructurados,
        opciones_tactiles_sugeridas=opciones_sugeridas,
    )


@router.post(
    "/sesiones/finalizar",
    response_model=FinalizarSesionResponse,
    summary="4. Finalizar conversación, calcular tiempo total y guardar utilidad (1=Sí, 0=No)",
)
def finalizar_sesion(
    payload: FinalizarSesionRequest,
    db: Session = Depends(get_db),
) -> FinalizarSesionResponse:
    ahora = datetime.now()
    sesion = (
        db.query(SesionKiosco)
        .filter(SesionKiosco.codigo_sesion == payload.codigo_sesion)
        .first()
    )

    if not sesion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe una sesión activa con codigo_sesion='{payload.codigo_sesion}'.",
        )

    tiempo_total = max(0, int((ahora - sesion.fecha_inicio).total_seconds()))
    sesion.fecha_fin = ahora
    sesion.tiempo_atencion_segundos = tiempo_total
    sesion.fue_util = payload.fue_util
    if sesion.estado_sesion != "derivada":
        sesion.estado_sesion = "finalizada"

    db.commit()
    db.refresh(sesion)

    despedida = (
        "[PENDIENTE DE VALIDACIÓN NATIVA] Sulpayki Rimayta llamkachishqaykimanta. Allinlla riy."
        if sesion.idioma_escogido == "qvw"
        else "Muchas gracias por utilizar el kiosco Rimay del Centro de Salud de Chilca."
    )

    return FinalizarSesionResponse(
        codigo_sesion=sesion.codigo_sesion,
        idioma_escogido=sesion.idioma_escogido,
        fecha_inicio=sesion.fecha_inicio,
        fecha_fin=sesion.fecha_fin,
        tiempo_atencion_segundos=sesion.tiempo_atencion_segundos,
        total_consultas=sesion.total_consultas,
        fue_util=sesion.fue_util,
        estado_sesion=sesion.estado_sesion,
        mensaje_despedida=despedida,
    )


@router.get(
    "/faqs",
    response_model=List[OpcionTactilFaq],
    summary="Listar botones de FAQs activas para navegación 100 % táctil",
)
def listar_faqs_tactiles(
    idioma: IdiomaType = Query(default="es", description="Idioma de títulos ('es' o 'qvw')"),
    categoria: Optional[str] = Query(
        default=None,
        description="Filtro opcional: citas | horarios | ubicaciones | documentos | sis",
    ),
    db: Session = Depends(get_db),
) -> List[OpcionTactilFaq]:
    query = db.query(ConocimientoFaq).filter(ConocimientoFaq.vigente.is_(True))
    if categoria:
        query = query.filter(ConocimientoFaq.categoria == categoria.lower().strip())

    faqs = query.order_by(ConocimientoFaq.categoria, ConocimientoFaq.codigo).all()
    return [
        OpcionTactilFaq(
            codigo=f.codigo,
            categoria=f.categoria,
            titulo=f.titulo_es if idioma == "es" else f.titulo_qvw,
        )
        for f in faqs
    ]


@router.post(
    "/nlu/recargar",
    summary="Recargar en memoria las FAQs de MySQL en el motor TF-IDF sin reiniciar servidor",
)
def recargar_nlu(db: Session = Depends(get_db)) -> dict:
    total = nlu_engine.entrenar_desde_bd(db)
    return {
        "status": "ok",
        "faqs_cargadas": total,
        "mensaje": "Índice TF-IDF char_wb actualizado en memoria correctamente.",
    }
