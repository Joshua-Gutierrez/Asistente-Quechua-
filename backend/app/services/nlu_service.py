import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.privacy import contiene_alerta_clinica
from app.db.models import ConocimientoFaq

CATEGORIAS_PERMITIDAS = {"citas", "horarios", "ubicaciones", "documentos", "sis"}

MENSAJES_SISTEMA = {
    "es": {
        "alerta_clinica": (
            "Rimay brinda únicamente orientación administrativa y no realiza consultas médicas ni triaje. "
            "Si presenta una urgencia o malestar de salud, acérquese de inmediato al área de Triaje / Emergencia "
            "o solicite apoyo al personal orientador del Centro de Salud de Chilca."
        ),
        "baja_confianza": (
            "Disculpe, no logré identificar con seguridad su consulta administrativa. "
            "Puede intentar repetir su pregunta sobre Citas, Horarios, Ubicaciones, Documentos o SIS, "
            "o tocar directamente una de las opciones en pantalla."
        ),
        "derivacion_facilitador": (
            "Para brindarle una atención segura y rápida, por favor acérquese a la ventanilla de Admisión "
            "o consulte con el facilitador intercultural del Centro de Salud de Chilca."
        ),
    },
    "qvw": {
        "alerta_clinica": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Rimayqa tramitekuna willakuyllatam qushunki, manam hampikuqchu. "
            "Nanaywan icha urgenciawan kashpaqa, kananlla Triaje / Emergencia punkuman asuykuy "
            "icha Chilca hampina wasi yanapaqta qayay."
        ),
        "baja_confianza": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Pampachaykullaway, tapukuynikita mana allintachu tantiyarqani. "
            "Yapamanta Citas, Horarios, Ubicaciones, Documentos icha SISmanta tapukuy, "
            "icha pantallachaw botoneskunata ñitiy."
        ),
        "derivacion_facilitador": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Allin yanapayta chaskinaykipaqqa, ama hina kaspa Admisión ventanillaman "
            "icha Chilca hampina wasipa yanapaqninman (facilitador) asuykuy."
        ),
    },
}


def normalizar_fonetica_quechua(texto_base: str) -> str:
    """
    Unifica las diferencias ortográficas y fonéticas entre:
    1) La salida del ASR Meta 'mms-1b-all' adaptador 'qvw' (entrenado con ortografía bíblica SIL:
       usa 'c'/'qu' por 'k', 'ä/ï/ü' para vocales largas, 'x' por 'ks/q', 'i' por 'y' y corta palabras).
    2) El Quechua Huaylla Wanka moderno ('k', 'q', 'aa/ii/uu', '-chaw').
    3) El Quechua Sureño / Google Translate ('-tan', '-saq', '-pi', 'ruway') y préstamos del español
       muy frecuentes en ventanilla ('documentokunata', 'necesitasaq', 'cita', 'posta').
    """
    limpio = re.sub(r"[^a-zñ\s]", " ", texto_base)

    # Proteger dígrafos propios antes de canonizar consonantes simples
    limpio = limpio.replace("ch", "__ch__").replace("sh", "__sh__").replace("ll", "__ll__")

    # Equivalencias consonánticas SIL <-> Panandino <-> Español andino
    limpio = limpio.replace("qu", "k")
    limpio = limpio.replace("ce", "si").replace("ci", "si")
    limpio = limpio.replace("x", "ks")
    limpio = limpio.replace("c", "k").replace("q", "k")
    limpio = limpio.replace("j", "h").replace("z", "s").replace("v", "b")

    # Unificación trivocálica quechua (e->i, o->u, semivocal y->i)
    limpio = limpio.replace("e", "i").replace("o", "u").replace("y", "i")

    # Restaurar dígrafos
    limpio = limpio.replace("__ch__", "ch").replace("__sh__", "sh").replace("__ll__", "ll")

    # Colapsar vocales alargadas (ej. 'quun' -> 'kun', 'munaa' -> 'muna')
    limpio = re.sub(r"a{2,}", "a", limpio)
    limpio = re.sub(r"i{2,}", "i", limpio)
    limpio = re.sub(r"u{2,}", "u", limpio)

    con_espacios = re.sub(r"\s+", " ", limpio).strip()
    if not con_espacios:
        return ""

    # Se adjunta también la cadena fonética continua sin espacios para que TfidfVectorizer(char_wb)
    # sea inmune cuando Wav2Vec2-CTC parte o pega sílabas (ej. 'saxi tamañä quun aipac' == 'sitamañakunaipak').
    sin_espacios = con_espacios.replace(" ", "")
    return f"{con_espacios} {sin_espacios}"


def normalizar_texto_nlu(texto: str, idioma: str = "es") -> str:
    """
    Normaliza mayúsculas, diéresis y tildes (conservando la 'ñ').
    Si el idioma es 'qvw', aplica además canonización fonética quechua.
    """
    if not texto:
        return ""
    texto = texto.lower().strip()
    protegido = texto.replace("ñ", "__enie__")
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", protegido) if unicodedata.category(c) != "Mn"
    )
    base = sin_tildes.replace("__enie__", "ñ")
    if idioma == "qvw":
        return normalizar_fonetica_quechua(base)
    return base


@dataclass
class ResultadoNLU:
    encontrado: bool
    faq: Optional[ConocimientoFaq]
    categoria_detectada: Optional[str]
    confianza: float
    umbral_aplicado: float
    es_alerta_clinica: bool = False


class MotorNLUDeterminista:
    """
    Clasificador determinista ultrarrápido (< 20 MB RAM) basado en n-gramas de caracteres
    TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5)) + similitud coseno.
    Tolera errores fonéticos del ASR y sufijos aglutinantes del Quechua Huaylla Wanka (qvw).
    """

    def __init__(self) -> None:
        self._vectorizers: Dict[str, TfidfVectorizer] = {}
        self._matrices: Dict[str, np.ndarray] = {}
        self._sample_to_faq_id: Dict[str, List[int]] = {"es": [], "qvw": []}
        self._faqs_by_id: Dict[int, ConocimientoFaq] = {}
        self._loaded: bool = False

    @property
    def esta_cargado(self) -> bool:
        return self._loaded and bool(self._faqs_by_id)

    @property
    def total_faqs(self) -> int:
        return len(self._faqs_by_id)

    def entrenar_desde_bd(self, db: Session) -> int:
        """Lee las FAQs vigentes de las 5 categorías permitidas y construye los índices TF-IDF en memoria."""
        faqs = (
            db.query(ConocimientoFaq)
            .filter(ConocimientoFaq.vigente.is_(True))
            .all()
        )

        faqs_validas = [f for f in faqs if f.categoria in CATEGORIAS_PERMITIDAS]
        self._faqs_by_id = {f.id: f for f in faqs_validas}

        for idioma in ("es", "qvw"):
            corpus: List[str] = []
            mapeo_ids: List[int] = []

            for faq in faqs_validas:
                titulo = faq.titulo_es if idioma == "es" else faq.titulo_qvw
                frases = faq.frases_ejemplo_es if idioma == "es" else faq.frases_ejemplo_qvw

                # Incluimos título limpio + todas las frases de ejemplo
                titulo_limpio = titulo.split("(Pendiente")[0].strip()
                ejemplos = [titulo_limpio] + (frases or [])

                for frase in ejemplos:
                    norm = normalizar_texto_nlu(frase, idioma)
                    if norm:
                        corpus.append(norm)
                        mapeo_ids.append(faq.id)

            if corpus:
                vectorizer = TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    lowercase=True,
                    sublinear_tf=True,
                )
                matriz = vectorizer.fit_transform(corpus)
                self._vectorizers[idioma] = vectorizer
                self._matrices[idioma] = matriz
                self._sample_to_faq_id[idioma] = mapeo_ids

        self._loaded = len(faqs_validas) > 0
        return len(faqs_validas)

    def clasificar(self, db: Session, pregunta: str, idioma: str) -> ResultadoNLU:
        """Evalúa la similitud coseno contra las frases ejemplo del idioma seleccionado."""
        umbral = (
            settings.NLU_CONFIDENCE_THRESHOLD_ES
            if idioma == "es"
            else settings.NLU_CONFIDENCE_THRESHOLD_QVW
        )

        # 1. Regla de exclusión estricta: no responder consultas clínicas/médicas
        if contiene_alerta_clinica(pregunta):
            return ResultadoNLU(
                encontrado=False,
                faq=None,
                categoria_detectada="fuera_alcance_clinico",
                confianza=0.0,
                umbral_aplicado=umbral,
                es_alerta_clinica=True,
            )

        if not self.esta_cargado:
            self.entrenar_desde_bd(db)

        if idioma not in self._vectorizers or not self._sample_to_faq_id.get(idioma):
            return ResultadoNLU(
                encontrado=False,
                faq=None,
                categoria_detectada=None,
                confianza=0.0,
                umbral_aplicado=umbral,
            )

        pregunta_norm = normalizar_texto_nlu(pregunta, idioma)
        if not pregunta_norm:
            return ResultadoNLU(
                encontrado=False,
                faq=None,
                categoria_detectada=None,
                confianza=0.0,
                umbral_aplicado=umbral,
            )

        vec_query = self._vectorizers[idioma].transform([pregunta_norm])
        similitudes = cosine_similarity(vec_query, self._matrices[idioma])[0]

        mejor_idx = int(np.argmax(similitudes))
        mejor_puntaje = round(float(similitudes[mejor_idx]), 4)
        faq_id = self._sample_to_faq_id[idioma][mejor_idx]

        # Releer desde la sesión activa para mantener el objeto SQLAlchemy enlazado
        faq_obj = db.query(ConocimientoFaq).filter(ConocimientoFaq.id == faq_id).first()

        if faq_obj and mejor_puntaje >= umbral:
            return ResultadoNLU(
                encontrado=True,
                faq=faq_obj,
                categoria_detectada=faq_obj.categoria,
                confianza=mejor_puntaje,
                umbral_aplicado=umbral,
            )

        return ResultadoNLU(
            encontrado=False,
            faq=None,
            categoria_detectada="fuera_alcance",
            confianza=mejor_puntaje,
            umbral_aplicado=umbral,
        )


# Instancia singleton ligera (< 20 MB RAM)
nlu_engine = MotorNLUDeterminista()
