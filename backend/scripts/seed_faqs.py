"""
Script idempotente de inicialización y carga de datos base (Seed) para Rimay.
Crea las tablas en MySQL (o SQLite) e inserta 10 FAQs administrativas realistas
(2 por cada una de las 5 categorías permitidas) para el Centro de Salud de Chilca.

Nota lingüística: Los textos en Quechua Huaylla Wanka (qvw) son borradores funcionales
marcados explícitamente como 'pendiente_validacion_nativa' conforme a la Ley N.° 29735.
"""

import sys
from datetime import datetime
from pathlib import Path

# Permite ejecutar el script desde d:\Rimay o desde d:\Rimay\backend sin errores de importación
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import text
from app.db.database import Base, SessionLocal, engine
from app.db.models import ConocimientoFaq, ConsentimientoLog, Interaccion, SesionKiosco  # noqa: F401


FAQS_INICIALES = [
    # =========================================================================
    # 1. CITAS (2 FAQs)
    # =========================================================================
    {
        "codigo": "CITA_01",
        "categoria": "citas",
        "titulo_es": "Cómo sacar una cita médica en Admisión",
        "titulo_qvw": "Imanuytaq hampichikunapaq citata urquna (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como saco una cita",
            "quiero sacar cita medica",
            "como hago para atenderme con el doctor",
            "pasos para pedir cita en admision",
            "necesito separar una consulta medica",
            "donde pido cita para medicina general odontologia o obstetricia",
            "sacar turno para consulta",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq citata urquu",
            "imanuytaq citata mañakuu",
            "hampikuqwan rikachikuyta munaa",
            "citata urquyta munaa",
            "maychawtaq citata qunman",
            "imanuytaq qillqachikuu hampichikunapaq",
            "cita mañakuy admisionchaw",
            "imaynatan citata ruwasaq postapi",
            "cita ruwanaypaq clinica de salud nisqapi",
            "citata hurquyta munani hampina wasipi",
            "doctorwan qhawachikuyta munani cita",
        ],
        "respuesta_es": (
            "Para sacar una cita en el Centro de Salud de Chilca: "
            "1) Acérquese a la ventanilla de Admisión con su DNI físico. "
            "2) Si tiene SIS activo, indíquelo al personal para verificar su cobertura gratuita; "
            "si no tiene SIS, pasará primero por Caja. "
            "3) Reciba su ticket de turno y pase al área de Triaje antes de ingresar al consultorio."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Chilca hampina wasichaw citata urqunapaqqa: "
            "1) DNI qillqaykita aparikur Admisión ventanillaman asuykuy. "
            "2) SIS seguroyki kaptinqa willakuy mana qullqillapaq kananpaq; mana kaptinqa Cajaman riy. "
            "3) Turno ticketniykita chaskikur Triaje ukuman yaykuy manaraq consultorioman yaykushpa."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "CITA_02",
        "categoria": "citas",
        "titulo_es": "Entrega de cupos del día y reprogramación de citas",
        "titulo_qvw": "Punchaw cupokuna chaskiy hinaspa cita tikray (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "a que hora reparten los cupos para citas",
            "todavia hay cupos para hoy",
            "perdi mi cita como la reprogramo",
            "cambiar fecha de mi cita",
            "turnos de mañana y tarde para sacar cita",
            "desde que hora dan tickets de atencion",
        ],
        "frases_ejemplo_qvw": [
            "ayka urataq cupokunata qunman",
            "kanan punchawpaq cupo kanchu",
            "citayta qunqaruu imanuytaq tikraa",
            "huk punchawpaq citata tikrayta munaa",
            "tutamanta cupo chaskiy",
            "ayka uramantataq ticketta qunman",
            "kunan punchawpaq cupokuna kashanchu",
            "imay horataq cupota qunku citapaq",
            "citayta chinkarachini reprogramayta munani",
        ],
        "respuesta_es": (
            "Los cupos de atención del día se entregan en Admisión por orden de llegada: "
            "para el turno mañana desde las 07:00 a. m. y para el turno tarde desde la 01:00 p. m. "
            "Si no pudo asistir a su cita programada, acérquese a Admisión con su DNI para reprogramarla según disponibilidad."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Kanan punchawpaq cupokunataqa Admisiónchaw chayamushqaykiman hina qunman: "
            "tutamanta turnopaqqa qanchis uramanta (07:00 a. m.), tardepaqñataq huk uramanta (01:00 p. m.). "
            "Citaykiman mana hamushpaqa, DNIykiwan Admisiónman asuykuy huk punchawpaq churananpaq."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    # =========================================================================
    # 2. HORARIOS (2 FAQs)
    # =========================================================================
    {
        "codigo": "HOR_01",
        "categoria": "horarios",
        "titulo_es": "Horario general de atención de Admisión y Consultorios",
        "titulo_qvw": "Admisiónwan Consultoriokuna kicharay uran (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "cual es el horario de atencion",
            "a que hora abren el centro de salud",
            "hasta que hora atienden los consultorios",
            "atienden los sabados o domingos",
            "horario de admision en la mañana y en la tarde",
            "a que hora cierran la posta de chilca",
        ],
        "frases_ejemplo_qvw": [
            "ayka uramantataq kicharayan",
            "ayka urakama hampikuqkuna yanapakun",
            "ima urataq chilca hampina wasi kichakun",
            "sabado punchaw kicharayanchu",
            "ima urataq wichqakun consultorio",
            "tutamanta tardepas horario",
            "ima horariopitaq atiendinku postapi",
            "imay horataq kichanku centro de saludta",
            "hayka horakaman atiendinku consultoriopi",
        ],
        "respuesta_es": (
            "El horario de atención de Admisión y Consultorios Externos del Centro de Salud de Chilca es de lunes a sábado "
            "en dos turnos: turno mañana de 07:00 a. m. a 01:00 p. m. y turno tarde de 01:00 p. m. a 07:00 p. m."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Chilca hampina wasichaw Admisiónwan Consultoriokunaqa lunesmanta sabadokama "
            "ishkay turnochaw kicharayan: tutamanta 07:00 a. m. uramanta 01:00 p. m. urakama, "
            "tardepaqñataq 01:00 p. m. uramanta 07:00 p. m. urakama."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "HOR_02",
        "categoria": "horarios",
        "titulo_es": "Horarios de Laboratorio, Farmacia y Vacunación",
        "titulo_qvw": "Laboratorio, Farmacia hinaspa Vacunación urankuna (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "a que hora sacan muestras en laboratorio",
            "horario de laboratorio para analisis",
            "hasta que hora atiende farmacia",
            "horario de vacunas y control de ninos cred",
            "a que hora entregan medicamentos en farmacia",
            "recepcion de muestras de sangre u orina horario",
        ],
        "frases_ejemplo_qvw": [
            "ayka urataq laboratoriochaw muestrata chaskinkuna",
            "farmacia ima urakama kicharayan",
            "wamrakunapaq vacuna ima urataq kan",
            "ayka urataq hampi rantina kichakun",
            "laboratorio uran tutamanta",
            "ima urataq hampita qunman farmaciachaw",
            "imay horataq laboratorioman rina analisispaq",
            "farmacia horario medicinakuna chaskinapaq",
            "wawakunapaq vacunacion horario",
        ],
        "respuesta_es": (
            "En el Centro de Salud de Chilca: "
            "1) Toma de muestras en Laboratorio: lunes a sábado de 07:00 a. m. a 09:30 a. m. (con orden médica). "
            "2) Vacunación y CRED: lunes a sábado de 07:30 a. m. a 12:30 p. m. y de 01:30 p. m. a 06:30 p. m. "
            "3) Farmacia atiende durante todo el horario de consultorios presentando su receta sellada."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Chilca hampina wasichawqa: "
            "1) Laboratorio muestrakuna chaskiy: lunesmanta sabadokama 07:00 a. m. uramanta 09:30 a. m. urakama. "
            "2) Wamrakuna Vacunaciónwan CRED: 07:30 a. m. – 12:30 p. m. hinaspa 01:30 p. m. – 06:30 p. m. "
            "3) Farmaciaqa consultorio urankunachaw kicharayan sellashqa recetaykiwan."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    # =========================================================================
    # 3. UBICACIONES (2 FAQs)
    # =========================================================================
    {
        "codigo": "UBI_01",
        "categoria": "ubicaciones",
        "titulo_es": "Ubicación de Admisión, Caja y Oficina del SIS",
        "titulo_qvw": "Maychawtaq Admisión, Caja hinaspa SIS oficina kayan (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "donde queda admision",
            "en que parte esta caja para pagar",
            "donde esta la oficina del sis unidad de seguros",
            "por donde entro a admision",
            "ubicacion de ventanilla de seguros sis",
            "donde me registro al entrar",
        ],
        "frases_ejemplo_qvw": [
            "maychawtaq admision kayan",
            "maychawtaq caja paganapaq",
            "maytataq rii sis oficinaman",
            "sis ventanilla maychawtaq",
            "maylawchawtaq qillqachikuna ventanilla",
            "admision maypitaq kayan",
            "maypitaq admision kashan postapi",
            "maypitaq sis oficina tarikun",
            "caja paganapaq maypitaq kashan",
        ],
        "respuesta_es": (
            "Al ingresar por la puerta principal del Centro de Salud de Chilca (primer piso): "
            "las ventanillas de Admisión y Archivo están frente al hall principal de ingreso; "
            "Caja se ubica al costado de Admisión, y la Unidad de Seguros (SIS) está señalizada en el primer nivel junto al área administrativa."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Chilca hampina wasipa hatun punkunmanta yaykushpayki (ñawpaq pisochaw): "
            "Admisión ventanillakunaqa yaykuna chawpichawmi kayan; "
            "Cajaqa Admisión waqtanchawmi kayan, SIS Seguro oficinañataq ñawpaq pisochaw señalashqa kayan."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "UBI_02",
        "categoria": "ubicaciones",
        "titulo_es": "Ubicación de Triaje, Consultorios, Farmacia y Laboratorio",
        "titulo_qvw": "Maychawtaq Triaje, Consultoriokuna, Farmacia hinaspa Laboratorio kayan (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "donde queda triaje",
            "donde esta farmacia para recoger medicinas",
            "en que piso esta laboratorio",
            "donde quedan los consultorios de medicina odontologia obstetricia",
            "ubicacion de servicios higienicos banos",
            "por donde voy a vacunacion",
        ],
        "frases_ejemplo_qvw": [
            "maychawtaq triaje kayan",
            "maychawtaq farmacia hampita chaskinapaq",
            "maylawchawtaq laboratorio kayan",
            "consultoriokuna maychawtaq kayan",
            "maytataq rii vacunacionman",
            "baño maychawtaq kayan",
            "maypitaq farmacia kashan",
            "maypitaq laboratorio tarikun",
            "triaje consultoriokuna maypitaq kashan",
        ],
        "respuesta_es": (
            "Dentro del establecimiento: "
            "1) Triaje y Farmacia se encuentran en el primer piso, pasando el hall de Admisión. "
            "2) Los consultorios externos están numerados y señalizados por especialidad en los pasadizos de atención; "
            "verifique el número de consultorio en su ticket o consulte al personal orientador en puerta."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Hampina wasi ukuchawqa: "
            "1) Triajewan Farmaciaqa ñawpaq pisochawmi kayan, Admisiónta pasaykur. "
            "2) Consultoriokunaqa pasadizokunachaw yupayniyuq señalashqam kayan; "
            "ticketniykichaw yupayta qaway icha punkuchaw yanapaqta tapukuy."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    # =========================================================================
    # 4. DOCUMENTOS Y REQUISITOS (2 FAQs)
    # =========================================================================
    {
        "codigo": "DOC_01",
        "categoria": "documentos",
        "titulo_es": "Documentos obligatorios para atenderse en consulta",
        "titulo_qvw": "Ima qillqakunatataq apamuna hampichikunapaq (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "que documentos necesito para atenderme",
            "que debo traer para sacar cita",
            "puedo atenderme solo con mi dni",
            "requisitos para consulta de ninos o gestantes",
            "necesito traer copia de dni o carnet",
            "que papeles piden en admision",
        ],
        "frases_ejemplo_qvw": [
            "ima qillqakunatataq apamuna",
            "imaatataq mañakun admisionchaw",
            "dniyllawan hampichikuyta atinichu",
            "wamrapaq ima qillqatataq apamuna",
            "ima papeltataq munankuna citapaq",
            "requisitos hampichikunapaq",
            "ima documentokunatataq necesitasaq cita mañakunaypaq",
            "ima documentokunatan necesitasaq clinica de salud nisqapi cita ruwanaypaq",
            "ima documentokunata apamunay postapi citata hurqunaypaq",
            "ima requisitokunatataq mañanku citapaq",
            "dni documentokuna citapaq",
        ],
        "respuesta_es": (
            "Para atenderse en el Centro de Salud de Chilca debe presentar obligatoriamente su DNI físico vigente "
            "(o Carné de Extranjería). Si la atención es para un niño o niña, traiga el DNI del menor, el DNI del padre/madre o apoderado "
            "y su tarjeta de control CRED/vacunas. Si viene referido de otro puesto de salud, traiga su hoja de referencia."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Chilca hampina wasichaw rikachikunapaqqa DNI qillqaykitam apamunayki. "
            "Wamrapaq kaptinqa, wamrapa DNInta, tayta/mamapa DNInta hinaspa CRED/vacuna carnetninta apamuy. "
            "Huk postamanta kachamushuptikiqa hoja de referencia qillqata apamuy."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_02",
        "categoria": "documentos",
        "titulo_es": "Requisitos para abrir Historia Clínica por primera vez",
        "titulo_qvw": "Mushuq Historia Clínicata kichanapaq mañakuykuna (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "soy paciente nuevo que necesito para abrir historia clinica",
            "primera vez que me atiendo en chilca requisitos",
            "como abro mi historia clinica en el centro de salud",
            "documentos para inscribirme en la posta de chilca",
            "que piden para crear carpeta o historia nueva",
            "vivo en chilca quiero registrarme por primera vez",
        ],
        "frases_ejemplo_qvw": [
            "mushuqmi kaa imanuytaq historia clinicata kichaa",
            "ñawpaq kutim hamuu ima qillqatataq apamuu",
            "chilcachaw tiyaa qillqachikuyta munaa",
            "historia clinica mushuq requisitos",
            "imanuytaq carpeta mushuqta rurachikuna",
            "primera vez rikachikunapaq qillqakuna",
            "musuq pacientem kani imaynatan historia clinicata kichasaq",
            "ima documentokunatan necesitasaq historia clinica ruwanaypaq",
        ],
        "respuesta_es": (
            "Si se atiende por primera vez en el Centro de Salud de Chilca, acérquese a Admisión con: "
            "1) DNI original vigente (y copia simple si dispone de ella). "
            "2) Un recibo reciente de agua o luz que acredite domicilio en la jurisdicción de Chilca. "
            "3) Formato de vinculación al SIS si ya cuenta con seguro activo."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Ñawpaq kutita Chilca hampina wasiman hamushpaqa Admisiónman apamuy: "
            "1) DNI originalniykita. "
            "2) Yaku icha luz recibota Chilca distritochaw tiyashqaykita rikuchinapaq. "
            "3) SIS seguroyki kaptinqa chayta willakuy."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_03",
        "categoria": "documentos",
        "titulo_es": "Certificado de Salud (requisitos, costo y plazo)",
        "titulo_qvw": "Certificado de Salud mañakuy (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como saco un certificado de salud",
            "requisitos para certificado de salud",
            "cuanto cuesta el certificado de salud",
            "necesito certificado medico de buena salud para trabajo o estudio",
            "en cuantos dias entregan el certificado de salud",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq certificado de saludta urquu",
            "certificado de salud mañakuykuna",
            "ayka qullqitaq certificado de saludpaq",
            "allin kayniymanta certificado munaa",
        ],
        "respuesta_es": (
            "Para tramitar el Certificado de Salud (TUPA N.° 49): "
            "1) Presente una solicitud según modelo del titular o representante legal en Trámite Documentario. "
            "2) Adjunte la boleta de depósito o pago por derecho de trámite de S/. 25.97. "
            "3) El plazo de entrega es de hasta 05 días hábiles."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Certificado de Saludta urqunapaqqa (TUPA 49): "
            "1) Trámite Documentariochaw solicitudta churay. "
            "2) S/. 25.97 qullqi pagashqayki boletata churay. "
            "3) Pichqa (05) punchaw ukuchawmi qushunki."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_04",
        "categoria": "documentos",
        "titulo_es": "Constancia de Atención (requisitos, costo y plazo)",
        "titulo_qvw": "Constancia de Atención mañakuy (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como pido una constancia de atencion",
            "constancia de haberme atendido en el centro de salud",
            "cuanto cuesta la constancia de atencion",
            "justificante o constancia de atencion medica",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq constancia de atencionta urquu",
            "hampichikushqaymanta constanciata munaa",
            "ayka qullqitaq constancia de atencionpaq",
        ],
        "respuesta_es": (
            "Para solicitar una Constancia de Atención (TUPA N.° 50): "
            "1) Presente una solicitud según modelo del titular o representante legal en Trámite Documentario. "
            "2) Adjunte la boleta de pago por derecho de trámite de S/. 16.53. "
            "3) Se resuelve en un plazo de 02 días hábiles."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Constancia de Atenciónta mañakunapaqqa (TUPA 50): "
            "1) Trámite Documentariochaw solicitudta churay. "
            "2) S/. 16.53 qullqi pagashqayki boletata apamuy. "
            "3) Ishkay (02) punchaw ukuchawmi lluqsin."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_05",
        "categoria": "documentos",
        "titulo_es": "Copia de Historia Clínica o Epicrisis",
        "titulo_qvw": "Historia Clínica copia icha Epicrisis mañakuy (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como pido copia de mi historia clinica",
            "necesito una copia de mi epicrisis",
            "cuanto cuesta pedir copia de historia clinica",
            "requisitos para copia de historia clinica",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq historia clinicaypa copiantam urquu",
            "epicrisis copiatam munaa",
            "historia clinica copia ayka qullqitaq",
        ],
        "respuesta_es": (
            "Para solicitar Copia de Historia Clínica o Epicrisis (TUPA N.° 51): "
            "1) Presente una solicitud según modelo del titular o representante legal en Trámite Documentario. "
            "2) Adjunte la boleta de pago por derecho de trámite de S/. 10.98. "
            "3) El plazo máximo de atención es de 03 días hábiles."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Historia Clínica copiaman icha Epicrisisman mañakunapaqqa (TUPA 51): "
            "1) Trámite Documentariochaw solicitudta churay. "
            "2) S/. 10.98 qullqi pagashqayki boletata apamuy. "
            "3) Kimsa (03) punchaw ukuchawmi qushunki."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_06",
        "categoria": "documentos",
        "titulo_es": "Certificado de Discapacidad (trámite gratuito)",
        "titulo_qvw": "Certificado de Discapacidad mana qullqillapaq (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como tramito el certificado de discapacidad",
            "cuanto cuesta el certificado de discapacidad",
            "requisitos para certificado de discapacidad",
            "donde pido certificado de discapacidad",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq certificado de discapacidadta urquu",
            "certificado de discapacidad qullqiyuqchu",
            "discapacidad certificadopaq requisitos",
        ],
        "respuesta_es": (
            "Para tramitar el Certificado de Discapacidad (TUPA N.° 53): "
            "1) El trámite es totalmente gratuito. "
            "2) Presente su solicitud según modelo del titular o representante legal en Trámite Documentario. "
            "3) El plazo de resolución es de 15 días hábiles."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Certificado de Discapacidadta mañakunapaqqa (TUPA 53): "
            "1) Kay trámiteqa mana qullqillapaqmi (gratuito). "
            "2) Trámite Documentariochaw solicitudta churay. "
            "3) Chunka pichqayuq (15) punchaw ukuchawmi qushunki."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_07",
        "categoria": "documentos",
        "titulo_es": "Certificado de Salud Mental o Informe Psicológico",
        "titulo_qvw": "Salud Mental certificado icha Informe Psicológico (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como saco un certificado de salud mental",
            "requisitos para informe psicologico",
            "cuanto cuesta el certificado de salud mental o informe psicologico",
            "necesito certificado psicologico",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq certificado de salud mentalta urquu",
            "informe psicologico mañakuy",
            "salud mental certificado ayka qullqitaq",
        ],
        "respuesta_es": (
            "Para tramitar Certificado de Salud Mental (TUPA N.° 54) o Informe Psicológico (TUPA N.° 55): "
            "1) Presente solicitud según modelo del titular o representante legal en Trámite Documentario. "
            "2) Adjunte boleta de pago: S/. 26.04 para Certificado de Salud Mental (05 días hábiles) o S/. 26.08 para Informe Psicológico (02 días hábiles)."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Salud Mental certificadopaq (TUPA 54) icha Informe Psicológicopaq (TUPA 55): "
            "1) Trámite Documentariochaw solicitudta churay. "
            "2) Boleta de pagota apamuy: S/. 26.04 Salud Mentalpaq (05 punchaw) icha S/. 26.08 Informe Psicológicopaq (02 punchaw)."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "DOC_08",
        "categoria": "documentos",
        "titulo_es": "Informe Médico, Psicosomático u Odontológico",
        "titulo_qvw": "Informe Médico, Psicosomático icha Odontológico (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como solicito un informe medico",
            "requisitos para informe psicosomatico u odontologico",
            "cuanto cuesta el informe medico",
            "donde pido informe odontologico",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq informe medicota urquu",
            "informe odontologico mañakuy",
            "informe psicosomatico ayka qullqitaq",
        ],
        "respuesta_es": (
            "Para solicitar un Informe Médico, Psicosomático, Psicológico u Odontológico (TUPA N.° 52): "
            "1) Presente su solicitud según modelo del titular o representante legal en Trámite Documentario. "
            "2) Adjunte boleta de pago por derecho de trámite de S/. 25.05. "
            "3) Se atiende en un plazo de 03 días hábiles."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Informe Médico, Psicosomático icha Odontológicota mañakunapaqqa (TUPA 52): "
            "1) Trámite Documentariochaw solicitudta churay. "
            "2) S/. 25.05 qullqi pagashqayki boletata apamuy. "
            "3) Kimsa (03) punchaw ukuchawmi qushunki."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    # =========================================================================
    # 5. SIS — SEGURO INTEGRAL DE SALUD (2 FAQs)
    # =========================================================================
    {
        "codigo": "SIS_01",
        "categoria": "sis",
        "titulo_es": "Requisitos e información general para afiliarse al SIS",
        "titulo_qvw": "SIS seguroman qillqachikunapaq willakuy (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "como me afilio al sis",
            "quiero inscribirme en el seguro integral de salud sis",
            "requisitos para tener sis gratuito",
            "no tengo seguro como saco el sis",
            "donde afilian al sis en chilca",
            "quienes pueden tener sis para todos",
        ],
        "frases_ejemplo_qvw": [
            "imanuytaq sisman qillqachikuu",
            "sis segurota munaa",
            "mana seguroyuqmi kaa imanuytaq sista urquu",
            "sis gratuito mañakuykuna",
            "maychawtaq sisman yaykuchinkuna",
            "sis afiliacion chilcachaw",
            "imaynatan seguro sisman afiliakusaq",
            "ima requisitokunatan necesitasaq sis segurota hurqunaypaq",
        ],
        "respuesta_es": (
            "Para afiliarse al Seguro Integral de Salud (SIS Gratuito o SIS Para Todos) se requiere: "
            "1) Contar con DNI o Carné de Extranjería vigente. "
            "2) No tener otro seguro de salud activo (como EsSalud). "
            "Este kiosco brinda solo información orientativa: acérquese con su DNI a la Unidad de Seguros (SIS) "
            "en el primer piso del Centro de Salud de Chilca o use la app oficial 'SIS: Asegúrate e Infórmate'."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] SIS seguroman (SIS Gratuito icha SIS Para Todos) qillqachikunapaqqa: "
            "1) DNIyki allin kananmi. "
            "2) Mana huk seguroyki (EsSalud hina) kananmi. "
            "Kay kioscoqa willakuyllatam qushunki: DNIykiwan ñawpaq pisochaw SIS Unidad de Seguros oficinaman asuykuy."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
    {
        "codigo": "SIS_02",
        "categoria": "sis",
        "titulo_es": "Cambio de domicilio o SIS observado / inactivo",
        "titulo_qvw": "SIS tikray icha SIS mana puriq kaptin (Pendiente de validación nativa)",
        "frases_ejemplo_es": [
            "mi sis sale en otro distrito como lo paso a chilca",
            "cambiar establecimiento de mi sis a chilca",
            "mi sis figura cancelado suspendido u observado",
            "como saber si mi sis esta activo",
            "actualizacion de domicilio en el sis",
            "me mude a chilca y mi sis esta en otro lugar",
        ],
        "frases_ejemplo_qvw": [
            "sisniy huk llaqtachawmi kayan imanuytaq chilcaman tikraa",
            "sisniy allinchu manachu imanuytaq yachaa",
            "sisniy wichqashqa kayan",
            "chilcamanmi hamurquu sisniyta tikrayta munaa",
            "sis domicilio tikray",
            "maychawtaq qawachikuu sisniy puriyashqanta",
            "sis seguroy huk distritopim kashan imaynatan chilcaman tikrasaq",
            "imaynatan yachasaq sisniy activo kashan icha manachu",
        ],
        "respuesta_es": (
            "Si usted vive ahora en Chilca pero su SIS figura en otro establecimiento, o aparece suspendido/observado, "
            "acérquese a la Unidad de Seguros (SIS) en el primer piso con su DNI vigente y un recibo de agua o luz de su domicilio actual "
            "para gestionar la actualización de adscripción."
        ),
        "respuesta_qvw": (
            "[PENDIENTE DE VALIDACIÓN NATIVA] Kanan Chilcachaw tiyaptiki SISniyki huk llaqtachaw kaptinqa, icha harkashqa kaptinqa, "
            "ñawpaq pisochaw SIS Unidad de Seguros oficinaman DNIykiwan hinaspa yaku/luz reciboykiwan asuykuy "
            "Chilca hampina wasiman tikrachinapaq."
        ),
        "estado_validacion_qvw": "pendiente_validacion_nativa",
    },
]


VISTA_REPORTE_MYSQL = """
CREATE OR REPLACE VIEW vw_reporte_atenciones AS
SELECT
    s.codigo_sesion,
    i.idioma AS idioma_escogido,
    i.modo_entrada,
    i.pregunta_usuario,
    i.respuesta_dada,
    i.categoria_detectada,
    f.codigo AS codigo_faq,
    i.confianza_nlu,
    i.resultado,
    i.requirio_facilitador,
    s.fecha_inicio AS fecha_inicio_conversacion,
    i.fecha_hora AS fecha_hora_consulta,
    s.fecha_fin AS fecha_fin_conversacion,
    s.tiempo_atencion_segundos,
    s.fue_util
FROM interacciones i
INNER JOIN sesiones_kiosco s ON s.id = i.sesion_id
LEFT JOIN conocimiento_faqs f ON f.id = i.faq_id;
"""


def run_seed() -> None:
    print("=================================================================")
    print(" RIMAY — Inicializando tablas y cargando 10 FAQs del C.S. Chilca")
    print("=================================================================")

    Base.metadata.create_all(bind=engine)
    print("[OK] Tablas verificadas/creadas (conocimiento_faqs, sesiones_kiosco, consentimientos_log, interacciones).")

    db = SessionLocal()
    try:
        insertadas = 0
        actualizadas = 0

        for item in FAQS_INICIALES:
            existente = (
                db.query(ConocimientoFaq)
                .filter(ConocimientoFaq.codigo == item["codigo"])
                .first()
            )
            if existente:
                existente.categoria = item["categoria"]
                existente.titulo_es = item["titulo_es"]
                existente.titulo_qvw = item["titulo_qvw"]
                existente.frases_ejemplo_es = item["frases_ejemplo_es"]
                existente.frases_ejemplo_qvw = item["frases_ejemplo_qvw"]
                existente.respuesta_es = item["respuesta_es"]
                existente.respuesta_qvw = item["respuesta_qvw"]
                existente.estado_validacion_qvw = item["estado_validacion_qvw"]
                existente.vigente = True
                existente.fecha_actualizacion = datetime.now()
                actualizadas += 1
            else:
                nueva_faq = ConocimientoFaq(
                    codigo=item["codigo"],
                    categoria=item["categoria"],
                    titulo_es=item["titulo_es"],
                    titulo_qvw=item["titulo_qvw"],
                    frases_ejemplo_es=item["frases_ejemplo_es"],
                    frases_ejemplo_qvw=item["frases_ejemplo_qvw"],
                    respuesta_es=item["respuesta_es"],
                    respuesta_qvw=item["respuesta_qvw"],
                    estado_validacion_qvw=item["estado_validacion_qvw"],
                    version=1,
                    vigente=True,
                )
                db.add(nueva_faq)
                insertadas += 1

        db.commit()
        print(f"[OK] Semilla completada: {insertadas} FAQs nuevas, {actualizadas} FAQs actualizadas.")

        # Crear vista analítica en MySQL para Power BI / reportes directos
        if not engine.url.drivername.startswith("sqlite"):
            db.execute(text(VISTA_REPORTE_MYSQL))
            db.commit()
            print("[OK] Vista analítica 'vw_reporte_atenciones' creada para consultas y Power BI.")

    except Exception as exc:
        db.rollback()
        print(f"[ERROR] Falló la carga de datos semilla: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
