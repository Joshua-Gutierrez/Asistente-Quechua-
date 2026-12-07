"""
Servicio Conversacional Híbrido con Gemini API (Interactions API + Structured Output).
Características:
1. Grounding estricto en las FAQs vigentes de MySQL (conocimiento_faqs): nunca inventa horarios,
   requisitos ni brinda diagnóstico médico.
2. Memoria conversacional por sesión usando 'previous_interaction_id'.
3. Respuesta estructurada en lista de 1 a 4 pasos cortos (cumple skill diseno-accesible-rimay).
4. Privacidad (Ley N.° 29733): solo recibe texto ya anonimizado en RAM.
5. Resiliencia offline: ante falta de API key, sin internet o timeout, devuelve None para que el
   sistema conmute automáticamente al motor local TF-IDF (nlu_engine).
"""

from collections import OrderedDict
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, settings
from app.core.privacy import contiene_alerta_clinica
from app.db.models import ConocimientoFaq
from app.services.nlu_service import CATEGORIAS_PERMITIDAS, nlu_engine


class PasoVisualGemini(BaseModel):
    titulo: str = Field(
        description="Título corto en negrita (2 a 5 palabras) para la tarjeta numerada."
    )
    detalle: str = Field(
        description="Instrucción breve y clara (máximo 14 palabras) destacando ventanilla, horario o documento."
    )


class RespuestaGeminiEstructurada(BaseModel):
    en_alcance: bool = Field(
        description="True si responde usando las FAQs oficiales o el documento TUPA DIRESA Junín."
    )
    es_urgencia_clinica: bool = Field(
        description="True si menciona síntomas físicos reales, dolor fuerte, fiebre, emergencias o pide diagnóstico."
    )
    origen_respuesta: Literal["faq_oficial", "documento_tupa", "fuera_alcance", "clinica"] = Field(
        default="faq_oficial",
        description="'faq_oficial' si viene del catálogo de atención al usuario; 'documento_tupa' si viene de otro trámite del TUPA DIRESA Junín.",
    )
    categoria: Literal[
        "citas",
        "horarios",
        "ubicaciones",
        "documentos",
        "sis",
        "tupa_general",
        "fuera_alcance",
        "fuera_alcance_clinico",
    ]
    faq_codigo: Optional[str] = Field(
        default=None,
        description="Código de la FAQ de referencia (ej. 'CITA_01', 'DOC_01') o null si está fuera de alcance.",
    )
    confianza: float = Field(
        ge=0.0,
        le=1.0,
        description="Nivel de seguridad entre 0.0 y 1.0.",
    )
    respuesta_texto: str = Field(
        description="Respuesta hablada natural y concisa en el idioma solicitado ('es' o 'qvw'), fiel a los datos oficiales."
    )
    pasos: List[PasoVisualGemini] = Field(
        default_factory=list,
        description="Lista de 1 a 4 pasos numerados claros para pantalla táctil. Vacía si está fuera de alcance.",
    )


class GestorGeminiHibrido:
    """Cliente singleton seguro para usar Gemini Interactions API con fallback offline."""

    def __init__(self) -> None:
        self._client = None
        self._cached_key: str = ""
        # Memoria acotada (LRU máx. 200 sesiones) de previous_interaction_id por codigo_sesion
        self._session_interactions: OrderedDict[str, str] = OrderedDict()

    @property
    def esta_disponible(self) -> bool:
        key = (settings.GEMINI_API_KEY or "").strip()
        return (
            settings.GEMINI_ENABLED
            and bool(key)
            and key != "PEGA_AQUI_TU_API_KEY"
        )

    def _obtener_cliente(self):
        key = (settings.GEMINI_API_KEY or "").strip()
        if not self.esta_disponible:
            return None
        if self._client is not None and self._cached_key == key:
            return self._client

        try:
            from google import genai

            self._client = genai.Client(
                api_key=key,
                http_options={"timeout": int(max(5000, settings.GEMINI_TIMEOUT_SECONDS * 1000))},
            )
            self._cached_key = key
            return self._client
        except Exception as exc:
            print(f"[RIMAY-GEMINI] No se pudo inicializar google-genai: {exc}")
            return None

    def _construir_catalogo_faqs(self, db: Session) -> str:
        faqs = (
            db.query(ConocimientoFaq)
            .filter(ConocimientoFaq.vigente.is_(True))
            .order_by(ConocimientoFaq.categoria, ConocimientoFaq.codigo)
            .all()
        )
        lineas: List[str] = []
        for f in faqs:
            if f.categoria not in CATEGORIAS_PERMITIDAS:
                continue
            lineas.append(
                f"- [{f.codigo}] (categoria={f.categoria})\n"
                f"  ES: {f.respuesta_es}\n"
                f"  QVW: {f.respuesta_qvw}"
            )
        return "\n".join(lineas)

    def _leer_documento_tupa(self) -> str:
        ruta_tupa = PROJECT_ROOT / "data" / "tupa_diresa_junin.txt"
        if ruta_tupa.is_file():
            return ruta_tupa.read_text(encoding="utf-8")
        return ""

    def consultar(
        self,
        db: Session,
        codigo_sesion: str,
        pregunta_segura: str,
        idioma: str,
    ) -> Optional[RespuestaGeminiEstructurada]:
        """
        Consulta a Gemini Interactions API usando el catálogo oficial de MySQL y contexto
        conversacional de la sesión. Devuelve None si no está habilitado o falla la red.
        """
        if not self.esta_disponible or not pregunta_segura.strip():
            return None

        # Bloqueo clínico local previo sin necesidad de consumir API
        if contiene_alerta_clinica(pregunta_segura):
            return None

        cliente = self._obtener_cliente()
        if cliente is None:
            return None

        catalogo = self._construir_catalogo_faqs(db)
        if not catalogo:
            return None

        doc_tupa = self._leer_documento_tupa()

        nombre_idioma = (
            "Quechua Huaylla Wanka (qvw) claro y respetuoso"
            if idioma == "qvw"
            else "Español sencillo y respetuoso"
        )

        system_instruction = (
            "Eres Rimay, asistente administrativo del Centro de Salud de Chilca (Huancayo, Perú).\n"
            "REGLAS:\n"
            "1. Primero busca en el CATÁLOGO OFICIAL (atención al usuario: citas, horarios, ubicaciones, documentos y SIS). "
            "Si responde la consulta, marca origen_respuesta='faq_oficial', incluye faq_codigo y estructura 'pasos' (máx 3 pasos cortos).\n"
            "2. Si la consulta NO es de atención diaria al paciente pero SÍ está en el DOCUMENTO TUPA DIRESA JUNÍN "
            "(ej. registro de título profesional, apertura/cierre de boticas o droguerías, copias certificadas, acceso a información pública, "
            "autorización de traslado/cremación de cadáver, salud ambiental, bancos de sangre, etc.): "
            "marca origen_respuesta='documento_tupa', categoria='tupa_general', en_alcance=true, confianza >= 0.75, "
            "y redacta en 'respuesta_texto' un resumen claro y completo con requisitos, costo (S/.), plazo en días hábiles y oficina de inicio según el TUPA.\n"
            "3. Si no está en ninguno de los dos documentos, marca origen_respuesta='fuera_alcance' y en_alcance=false.\n"
            "4. El texto viene de un MICRÓFONO (ASR) y puede tener errores fonéticos en Quechua o Español "
            "(ej. 'se cura de a unos culpos' -> 'cupos' CITA_02; 'ahora hay tension' -> 'atencion' HOR_01; 'saxi tamañä' -> 'cita mañakunaypaq').\n"
            "5. Prohibido diagnóstico médico o recetas. NO marques es_urgencia_clinica=true por palabras ambiguas como 'cura' o 'tensión' "
            "si suenan a trámites.\n"
            f"6. Responde SIEMPRE en idioma '{idioma}' ({nombre_idioma}).\n\n"
            "CATÁLOGO OFICIAL (conocimiento_faqs):\n"
            f"{catalogo}\n\n"
            "DOCUMENTO TUPA DIRESA JUNÍN (consulta secundaria):\n"
            f"{doc_tupa}"
        )

        prev_id = self._session_interactions.get(codigo_sesion)

        try:
            kwargs = {
                "model": settings.GEMINI_MODEL,
                "input": f"Idioma solicitado: {idioma}\nConsulta del usuario: {pregunta_segura}",
                "system_instruction": system_instruction,
                "generation_config": {"temperature": 0.1},
                "response_format": {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": RespuestaGeminiEstructurada.model_json_schema(),
                },
            }
            if prev_id:
                kwargs["previous_interaction_id"] = prev_id

            interaction = cliente.interactions.create(**kwargs)
            raw_json = interaction.output_text
            if not raw_json:
                return None

            resultado = RespuestaGeminiEstructurada.model_validate_json(raw_json)

            # Guardar ID de interacción para memoria conversacional de esta sesión
            if getattr(interaction, "id", None):
                self._session_interactions[codigo_sesion] = interaction.id
                self._session_interactions.move_to_end(codigo_sesion)
                if len(self._session_interactions) > 200:
                    self._session_interactions.popitem(last=False)

            return resultado

        except Exception as exc:
            print(f"[RIMAY-GEMINI] Fallback a TF-IDF local por error de API/red: {exc}")
            return None


gemini_manager = GestorGeminiHibrido()


def resolver_consulta_hibrida(
    db: Session,
    codigo_sesion: str,
    pregunta_segura: str,
    idioma: str,
) -> dict:
    """
    Orquesta el flujo NLU Híbrido sin duplicar lógica entre /consultar-texto y /consultar-voz:
    1) Bloqueo clínico local inmediato.
    2) Si Gemini API está habilitado y responde, usa su respuesta anclada a MySQL + pasos visuales.
    3) Si no hay API key, red o falla, conmuta automáticamente al motor local TF-IDF (nlu_engine).
    """
    umbral = (
        settings.NLU_CONFIDENCE_THRESHOLD_ES
        if idioma == "es"
        else settings.NLU_CONFIDENCE_THRESHOLD_QVW
    )

    if contiene_alerta_clinica(pregunta_segura):
        return {
            "resuelto": False,
            "es_clinica": True,
            "faq": None,
            "categoria_detectada": "fuera_alcance_clinico",
            "confianza": 0.0,
            "umbral": umbral,
            "respuesta_custom": None,
            "pasos_estructurados": [],
            "motor_nlu_usado": "filtro_clinico_local",
        }

    # Intento 1: Gemini Interactions API (híbrido conversacional)
    res_gem = gemini_manager.consultar(
        db=db,
        codigo_sesion=codigo_sesion,
        pregunta_segura=pregunta_segura,
        idioma=idioma,
    )
    if res_gem is not None:
        if res_gem.es_urgencia_clinica:
            return {
                "resuelto": False,
                "es_clinica": True,
                "faq": None,
                "categoria_detectada": "fuera_alcance_clinico",
                "confianza": round(float(res_gem.confianza), 4),
                "umbral": umbral,
                "respuesta_custom": None,
                "pasos_estructurados": [],
                "motor_nlu_usado": f"gemini:{settings.GEMINI_MODEL}",
            }

        faq_ref = None
        if res_gem.faq_codigo:
            faq_ref = (
                db.query(ConocimientoFaq)
                .filter(
                    ConocimientoFaq.codigo == res_gem.faq_codigo.strip().upper(),
                    ConocimientoFaq.vigente.is_(True),
                )
                .first()
            )

        if res_gem.en_alcance and res_gem.confianza >= 0.55:
            origen = res_gem.origen_respuesta
            if origen == "documento_tupa" or res_gem.categoria == "tupa_general":
                return {
                    "resuelto": True,
                    "es_clinica": False,
                    "faq": None,
                    "categoria_detectada": "tupa_general",
                    "confianza": round(float(res_gem.confianza), 4),
                    "umbral": 0.55,
                    "respuesta_custom": res_gem.respuesta_texto,
                    "pasos_estructurados": [],
                    "origen_respuesta": "documento_tupa",
                    "motor_nlu_usado": f"gemini:{settings.GEMINI_MODEL}:tupa",
                }

            return {
                "resuelto": True,
                "es_clinica": False,
                "faq": faq_ref,
                "categoria_detectada": res_gem.categoria
                if res_gem.categoria in CATEGORIAS_PERMITIDAS
                else (faq_ref.categoria if faq_ref else "citas"),
                "confianza": round(float(res_gem.confianza), 4),
                "umbral": 0.55,
                "respuesta_custom": res_gem.respuesta_texto,
                "pasos_estructurados": [
                    {"titulo": p.titulo, "detalle": p.detalle}
                    for p in res_gem.pasos[:4]
                ],
                "origen_respuesta": "faq_oficial",
                "motor_nlu_usado": f"gemini:{settings.GEMINI_MODEL}",
            }

        return {
            "resuelto": False,
            "es_clinica": False,
            "faq": None,
            "categoria_detectada": "fuera_alcance",
            "confianza": round(float(res_gem.confianza), 4),
            "umbral": 0.55,
            "respuesta_custom": None,
            "pasos_estructurados": [],
            "motor_nlu_usado": f"gemini:{settings.GEMINI_MODEL}",
        }

    # Intento 2 (Fallback automático 100 % offline): Motor determinista TF-IDF char_wb
    res_local = nlu_engine.clasificar(db=db, pregunta=pregunta_segura, idioma=idioma)
    return {
        "resuelto": res_local.encontrado,
        "es_clinica": res_local.es_alerta_clinica,
        "faq": res_local.faq,
        "categoria_detectada": res_local.categoria_detectada,
        "confianza": res_local.confianza,
        "umbral": res_local.umbral_aplicado,
        "respuesta_custom": None,
        "pasos_estructurados": [],
        "motor_nlu_usado": "tfidf_local",
    }
