from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ConocimientoFaq(Base):
    """
    Catálogo de procesos administrativos de atención del Centro de Salud de Chilca.
    Limitado estrictamente a las 5 categorías permitidas:
    citas, horarios, ubicaciones, documentos, sis.
    """

    __tablename__ = "conocimiento_faqs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    categoria: Mapped[str] = mapped_column(String(30), nullable=False, index=True)

    titulo_es: Mapped[str] = mapped_column(String(200), nullable=False)
    titulo_qvw: Mapped[str] = mapped_column(String(200), nullable=False)

    # Listas JSON de variantes de preguntas para entrenar en memoria el TF-IDF char_wb
    frases_ejemplo_es: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    frases_ejemplo_qvw: Mapped[List[str]] = mapped_column(JSON, nullable=False)

    respuesta_es: Mapped[str] = mapped_column(Text, nullable=False)
    respuesta_qvw: Mapped[str] = mapped_column(Text, nullable=False)

    # Rutas relativas opcionales a audios .wav institucionales pregrabados (TTS híbrido Fase 2)
    ruta_audio_es: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ruta_audio_qvw: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Control lingüístico (Ley N.° 29735): 'pendiente_validacion_nativa' | 'validado_hablante_nativo'
    estado_validacion_qvw: Mapped[str] = mapped_column(
        String(40), nullable=False, default="pendiente_validacion_nativa"
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    vigente: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    interacciones: Mapped[List["Interaccion"]] = relationship(
        "Interaccion", back_populates="faq"
    )


class SesionKiosco(Base):
    """
    Cabecera del ciclo completo de conversación en el kiosco:
    - Inicia cuando el usuario toca 'Iniciar conversación' (fecha_inicio).
    - Registra el idioma escogido ('es' | 'qvw') y el estado del consentimiento de voz.
    - Calcula el tiempo total de atención en segundos desde fecha_inicio hasta fecha_fin.
    - Guarda al final si el kiosco Rimay le fue útil (fue_util: 1 = Sí, 0 = No, NULL = sin respuesta).
    """

    __tablename__ = "sesiones_kiosco"
    __table_args__ = (
        CheckConstraint("fue_util IN (0, 1) OR fue_util IS NULL", name="ck_sesion_fue_util_bit"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo_sesion: Mapped[str] = mapped_column(
        String(36), unique=True, nullable=False, index=True
    )

    idioma_escogido: Mapped[Optional[str]] = mapped_column(String(5), nullable=True, index=True)
    modo_preferido: Mapped[str] = mapped_column(String(10), nullable=False, default="tactil")
    consentimiento_voz: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    fecha_inicio: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    fecha_fin: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    tiempo_atencion_segundos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    total_consultas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    intentos_fallidos_voz: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    requirio_facilitador: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # 'iniciada' | 'en_curso' | 'finalizada' | 'derivada' | 'abandonada'
    estado_sesion: Mapped[str] = mapped_column(String(20), nullable=False, default="iniciada")

    # Dato BIT lógico (1 = Sí le sirvió, 0 = No le sirvió, NULL = se retiró sin calificar)
    fue_util: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)

    consentimientos: Mapped[List["ConsentimientoLog"]] = relationship(
        "ConsentimientoLog", back_populates="sesion"
    )
    interacciones: Mapped[List["Interaccion"]] = relationship(
        "Interaccion", back_populates="sesion"
    )


class ConsentimientoLog(Base):
    """
    Bitácora auditable de consentimiento previo informado (Ley N.° 29733 y D.S. N.° 016-2024-JUS).
    Garantiza trazabilidad del KPI de 100 % de consentimiento previo antes de habilitar micrófono.
    """

    __tablename__ = "consentimientos_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sesion_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("sesiones_kiosco.id"), nullable=True, index=True
    )
    codigo_sesion: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    idioma: Mapped[str] = mapped_column(String(5), nullable=False)  # 'es' | 'qvw'
    aceptado: Mapped[bool] = mapped_column(Boolean, nullable=False)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )

    sesion: Mapped[Optional["SesionKiosco"]] = relationship(
        "SesionKiosco", back_populates="consentimientos"
    )


class Interaccion(Base):
    """
    Detalle de cada consulta hecha por el usuario durante su conversación en el kiosco.
    Almacena exactamente:
    - pregunta_usuario (anonimizada contra DNI/teléfonos/nombres - Ley N.° 29733)
    - idioma ('es' | 'qvw')
    - respuesta_dada (texto exacto entregado según procesos de la BD o derivación)
    - fecha_hora (marca exacta de la consulta)
    - tiempo_atencion_segundos (segundos transcurridos desde que inició la conversación)
    - métricas NLU (categoria_detectada, faq_id, confianza_nlu, intentos, resultado)
    """

    __tablename__ = "interacciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sesion_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sesiones_kiosco.id"), nullable=False, index=True
    )
    codigo_sesion: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    idioma: Mapped[str] = mapped_column(String(5), nullable=False, index=True)  # 'es' | 'qvw'
    modo_entrada: Mapped[str] = mapped_column(String(10), nullable=False)  # 'voz' | 'tactil' | 'texto'

    pregunta_usuario: Mapped[str] = mapped_column(Text, nullable=False)
    respuesta_dada: Mapped[str] = mapped_column(Text, nullable=False)

    categoria_detectada: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, index=True
    )
    faq_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("conocimiento_faqs.id"), nullable=True
    )
    confianza_nlu: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Segundos acumulados desde sesiones_kiosco.fecha_inicio hasta esta consulta
    tiempo_atencion_segundos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duracion_procesamiento_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    intentos: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # 'resuelta' | 'baja_confianza' | 'derivada' | 'abandonada'
    resultado: Mapped[str] = mapped_column(String(20), nullable=False)
    requirio_facilitador: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    sesion: Mapped["SesionKiosco"] = relationship("SesionKiosco", back_populates="interacciones")
    faq: Mapped[Optional["ConocimientoFaq"]] = relationship(
        "ConocimientoFaq", back_populates="interacciones"
    )
