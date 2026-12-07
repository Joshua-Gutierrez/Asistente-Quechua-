from datetime import datetime
from typing import List, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator


IdiomaType = Literal["es", "qvw"]
ModoEntradaType = Literal["voz", "tactil", "texto"]
VelocidadVozType = Literal["normal", "lenta"]


class IniciarSesionRequest(BaseModel):
    idioma_inicial: Optional[IdiomaType] = Field(
        default=None,
        description="Idioma opcional si el usuario lo escogió al tocar Iniciar conversación ('es' o 'qvw').",
        examples=["qvw"],
    )


class IniciarSesionResponse(BaseModel):
    codigo_sesion: str
    fecha_inicio: datetime
    estado_sesion: str
    aviso_privacidad_es: str
    aviso_privacidad_qvw: str


class ConsentimientoRequest(BaseModel):
    codigo_sesion: str = Field(
        ...,
        min_length=4,
        max_length=36,
        description="Código anónimo de sesión generado al iniciar conversación.",
        examples=["SES-DEMO-001"],
    )
    idioma: IdiomaType = Field(
        ...,
        description="Idioma escogido por el usuario: 'es' (Español) o 'qvw' (Quechua Wanka).",
        examples=["qvw"],
    )
    aceptado: bool = Field(
        ...,
        description="True si acepta usar el micrófono (procesamiento solo en RAM); False para ruta 100 % táctil.",
        examples=[True],
    )


class ConsentimientoResponse(BaseModel):
    codigo_sesion: str
    idioma: IdiomaType
    consentimiento_voz: bool
    modo_habilitado: Literal["voz", "tactil"]
    fecha_hora: datetime
    mensaje: str


class OpcionTactilFaq(BaseModel):
    codigo: str
    categoria: str
    titulo: str


class PasoVisualSchema(BaseModel):
    titulo: str
    detalle: str


class ConsultarTextoRequest(BaseModel):
    codigo_sesion: str = Field(
        ...,
        min_length=4,
        max_length=36,
        description="Código de la sesión activa del kiosco.",
        examples=["SES-DEMO-001"],
    )
    idioma: IdiomaType = Field(
        ...,
        description="Idioma escogido para la consulta y respuesta ('es' o 'qvw').",
        examples=["qvw"],
    )
    pregunta: str = Field(
        ...,
        min_length=2,
        max_length=500,
        description="Pregunta hecha por el usuario (transcrita o escrita).",
        examples=["imanuytaq citata urquu"],
    )
    modo_entrada: ModoEntradaType = Field(
        default="texto",
        description="Canal de entrada: 'texto' (pruebas Fase 1), 'tactil' o 'voz'.",
        examples=["texto"],
    )
    faq_codigo_tactil: Optional[str] = Field(
        default=None,
        description="Opcional: código directo de FAQ (ej. 'CITA_01') cuando el usuario toca un botón en pantalla.",
        examples=[None],
    )


class ConsultarTextoResponse(BaseModel):
    interaccion_id: Optional[int] = None
    codigo_sesion: str
    idioma: IdiomaType
    pregunta_registrada: str
    respuesta: str
    categoria_detectada: Optional[str]
    faq_codigo: Optional[str]
    confianza_nlu: float
    umbral_aplicado: float
    resultado: Literal["resuelta", "baja_confianza", "derivada"]
    requirio_facilitador: bool
    intentos_fallidos_voz: int
    tiempo_atencion_segundos: int
    fecha_hora_consulta: datetime
    estado_validacion_texto: str
    motor_nlu_usado: str = "tfidf_local"
    origen_respuesta: str = "faq_oficial"
    pasos_estructurados: List[PasoVisualSchema] = Field(default_factory=list)
    opciones_tactiles_sugeridas: List[OpcionTactilFaq] = Field(default_factory=list)


class FinalizarSesionRequest(BaseModel):
    codigo_sesion: str = Field(
        ...,
        min_length=4,
        max_length=36,
        description="Código de la sesión que finaliza.",
        examples=["SES-DEMO-001"],
    )
    fue_util: Optional[Union[int, bool]] = Field(
        default=None,
        description="Respuesta final del usuario sobre si le sirvió el kiosco Rimay: 1 (Sí), 0 (No) o null si no respondió.",
        examples=[1],
    )

    @field_validator("fue_util")
    @classmethod
    def validar_bit_utilidad(cls, value: Optional[Union[int, bool]]) -> Optional[int]:
        if value is None:
            return None
        if isinstance(value, bool):
            return 1 if value else 0
        if value in (0, 1):
            return int(value)
        raise ValueError("El campo 'fue_util' solo acepta 1 (Sí), 0 (No) o null.")


class FinalizarSesionResponse(BaseModel):
    codigo_sesion: str
    idioma_escogido: Optional[str]
    fecha_inicio: datetime
    fecha_fin: datetime
    tiempo_atencion_segundos: int
    total_consultas: int
    fue_util: Optional[int]
    estado_sesion: str
    mensaje_despedida: str


class ConsultarVozResponse(BaseModel):
    interaccion_id: int
    codigo_sesion: str
    idioma: IdiomaType
    texto_transcrito_asr: str
    pregunta_registrada: str
    respuesta: str
    categoria_detectada: Optional[str]
    faq_codigo: Optional[str]
    confianza_nlu: float
    umbral_aplicado: float
    resultado: Literal["resuelta", "baja_confianza", "derivada"]
    requirio_facilitador: bool
    intentos_fallidos_voz: int
    tiempo_atencion_segundos: int
    fecha_hora_consulta: datetime
    motor_asr: str
    duracion_audio_usuario_seg: float
    latencia_asr_ms: int
    latencia_total_ms: int
    hubo_cambio_modelo_ram: bool
    estado_validacion_texto: str
    motor_nlu_usado: str = "tfidf_local"
    origen_respuesta: str = "faq_oficial"
    pasos_estructurados: List[PasoVisualSchema] = Field(default_factory=list)
    opciones_tactiles_sugeridas: List[OpcionTactilFaq] = Field(default_factory=list)
    audio_wav_base64: Optional[str] = Field(
        default=None,
        description="Audio WAV en base64 si se solicitó incluir_audio_base64=true.",
    )
    fuente_tts: Optional[str] = None


class SintetizarTTSRequest(BaseModel):
    idioma: IdiomaType = Field(
        default="es",
        description="Idioma de locución ('es' = Windows SAPI5/pyttsx3, 'qvw' = híbrido WAV / mms-tts-qvw).",
        examples=["qvw"],
    )
    velocidad: VelocidadVozType = Field(
        default="normal",
        description="Velocidad de locución: 'normal' o 'lenta' (accesibilidad para adultos mayores).",
        examples=["normal"],
    )
    faq_codigo: Optional[str] = Field(
        default="CITA_01",
        description="Opcional: código de FAQ (ej. 'CITA_01') para locutar su respuesta oficial o su .wav pregrabado.",
        examples=["CITA_01"],
    )
    interaccion_id: Optional[int] = Field(
        default=None,
        description="Opcional: ID de una interacción previa para 'Repetir' o escuchar en 'velocidad lenta'.",
        examples=[None],
    )
    texto_libre: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Opcional: texto administrativo a sintetizar si no se envía faq_codigo ni interaccion_id.",
        examples=[None],
    )
