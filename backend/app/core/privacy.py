import re

# Expresiones regulares para evitar almacenar datos personales identificables (Ley N.° 29733)
# si un usuario menciona accidentalmente su DNI, celular o nombre al hablar frente al kiosco.
_RE_DNI = re.compile(r"\b\d{8}\b")
_RE_TELEFONO = re.compile(r"\b9\d{8}\b")
_RE_DIGITOS_LARGOS = re.compile(r"\b\d{7,15}\b")
_RE_EMAIL = re.compile(r"\b[\w\.-]+@[\w\.-]+\.\w{2,}\b")
_RE_NOMBRE_EXPLICITO_ES = re.compile(
    r"\b(me llamo|mi nombre es|soy el señor|soy la señora)\s+[a-záéíóúñ]+(\s+[a-záéíóúñ]+){0,3}",
    re.IGNORECASE,
)
_RE_NOMBRE_EXPLICITO_QVW = re.compile(
    r"\b(shutiymi|shutiiqa|ñuqaqa)\s+[a-záéíóúñ]+(\s+[a-záéíóúñ]+){0,2}",
    re.IGNORECASE,
)

# Palabras clave clínicas fuera de alcance (triaje, diagnóstico o emergencias médicas)
PALABRAS_CLINICAS_EXCLUIDAS = {
    # Español
    "fiebre", "dolor", "sangrado", "sangre", "emergencia", "urgencia", "infarto",
    "desmayo", "receta", "pastilla", "antibiotico", "antibiótico", "ibuprofeno",
    "paracetamol", "sintoma", "síntoma", "diagnostico", "diagnóstico", "herida",
    "asfixia", "convulsion", "convulsión", "embarazada sangrando",
    # Quechua Wanka aproximado (síntomas/urgencias, sin bloquear "hampi" usado al preguntar por farmacia)
    "nanay", "nanan", "yawar", "wañuy", "rupapakuy",
}


def anonimizar_consulta(texto: str) -> str:
    """
    Limpia posibles datos identificatorios (DNI, teléfonos, correos, nombres explícitos)
    antes de guardar la pregunta en MySQL, cumpliendo la Ley N.° 29733.
    """
    if not texto:
        return ""
    limpio = texto.strip()
    limpio = _RE_EMAIL.sub("[CORREO_OCULTO]", limpio)
    limpio = _RE_TELEFONO.sub("[TEL_OCULTO]", limpio)
    limpio = _RE_DNI.sub("[DNI_OCULTO]", limpio)
    limpio = _RE_DIGITOS_LARGOS.sub("[NUM_OCULTO]", limpio)
    limpio = _RE_NOMBRE_EXPLICITO_ES.sub(r"\1 [NOMBRE_OCULTO]", limpio)
    limpio = _RE_NOMBRE_EXPLICITO_QVW.sub(r"\1 [NOMBRE_OCULTO]", limpio)
    return limpio


def contiene_alerta_clinica(texto: str) -> bool:
    """
    Detecta si el usuario está consultando por síntomas, medicamentos o emergencias médicas
    para bloquear cualquier orientación administrativa errónea y derivar de inmediato.
    """
    if not texto:
        return False
    texto_norm = texto.lower()
    tokens = set(re.findall(r"[a-záéíóúñ]+", texto_norm))
    return bool(tokens.intersection(PALABRAS_CLINICAS_EXCLUIDAS))
