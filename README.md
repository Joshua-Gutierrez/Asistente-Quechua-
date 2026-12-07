# RIMAY — Asistente Interactivo Bilingüe (Quechua Huaylla Wanka `qvw` / Español `es`)

Sistema de orientación administrativa multimodal (voz + pantalla táctil en **modo kiosco bloqueado a pantalla completa**), 100 % local (*offline-first*), diseñado para el **Centro de Salud de Chilca** (Huancayo, Junín, Perú).

---

## 1. Alcance y Cumplimiento Normativo
- **5 únicas categorías válidas:** `citas`, `horarios`, `ubicaciones`, `documentos`, `sis`.
- **Exclusiones estrictas:** Sin diagnóstico médico, triaje clínico, recetas ni afiliaciones automáticas al SIS. Si detecta vocabulario clínico/urgencias, bloquea la respuesta y deriva de inmediato.
- **Ley N.° 29733 y D.S. N.° 016-2024-JUS:**
  - Bloqueo estricto de micrófono hasta registrar consentimiento previo informado (`POST /api/consentimiento`), manteniendo ruta alternativa 100 % táctil.
  - **Cero retención de voz en disco:** procesamiento exclusivo en memoria RAM.
  - **Anonimización automática:** enmascara en memoria posibles números de DNI, celulares o nombres explícitos antes de guardar `pregunta_usuario`.
- **Ley N.° 29735:** Textos preliminares en Quechua Huaylla Wanka (`qvw`) etiquetados explícitamente como `pendiente_validacion_nativa`.

---

## 2. Estructura Modular del Proyecto

```text
Rimay/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py            # Endpoints: sesiones, consentimiento, consultar-texto, finalizar, faqs
│   │   ├── core/
│   │   │   ├── config.py            # Variables .env (umbrales NLU, BD, CORS)
│   │   │   └── privacy.py           # Anonimizador PII (Ley 29733) y detector de alertas clínicas
│   │   ├── db/
│   │   │   ├── database.py          # Motor SQLAlchemy (MySQL 8 hoy -> SQLite/SQLCipher mañana)
│   │   │   └── models.py            # 4 tablas relacionales normalizadas
│   │   ├── schemas/
│   │   │   └── kiosk.py             # Contratos Pydantic v2 con validación BIT (1/0)
│   │   ├── services/
│   │   │   └── nlu_service.py       # TF-IDF char_wb (3..5) + similitud coseno (< 20 MB RAM)
│   │   └── main.py                  # Servidor FastAPI + /health
│   ├── scripts/
│   │   └── seed_faqs.py             # Crea tablas, vista analítica y carga 10 FAQs del C.S. Chilca
│   ├── requirements.txt             # Fase 1: API + BD + NLU ligero (Python 3.11)
│   └── requirements-ai-fase2.txt    # Fase 2: ASR (MMS qvw / Faster-Whisper int8) + TTS en CPU
├── data/
│   ├── audios_faq/                  # Audios institucionales .wav pregrabados
│   └── tupa_diresa_junin.txt        # Catálogo completo TUPA (55 procedimientos DIRESA Junín)
├── frontend/                        # Arquitectura Modular por Features ES Nativa (sin npm/bundler, 100 % offline)
│   ├── index.html                   # Shell accesible (cabecera, vistas lineales, salidas seguras)
│   ├── assets/                      # Imágenes reales de documentos (CRED.png, dni_rimay.jpg, recibio_luz.png)
│   ├── styles/
│   │   ├── tokens.css               # Variables WCAG AAA (>= 7:1) y escalado accesible
│   │   ├── layout.css               # Estructura 100dvh sin recortes ni desbordamiento
│   │   └── components.css           # Botones táctiles 64-80px, tarjetas <ol>, caja TUPA
│   └── src/
│       ├── main.js                  # Orquestador liviano de vistas y eventos del kiosco
│       ├── core/                    # state.js, api.js, kioskLock.js
│       ├── data/                    # i18n.js (es/qvw), faqsSteps.js, documentVisuals.js
│       ├── shared/                  # icons.js, modal.js, audioPlayer.js, stepRenderer.js
│       └── features/                # Módulos separados por funcionalidad
│           ├── bienvenida/          # bienvenidaView.js
│           ├── menu/                # menuView.js
│           ├── consentimiento/      # consentimientoView.js
│           ├── temas/               # temasView.js
│           ├── voz/                 # vozView.js, voiceRecorder.js
│           ├── respuesta/           # respuestaView.js
│           └── encuesta/            # encuestaView.js (encuesta + despedida)
├── scripts/
│   └── iniciar_kiosco_pantalla_completa.ps1  # Lanzador MS Edge --kiosk bloqueado en Windows 10/11
├── docker-compose.yml               # Solo MySQL 8.0 con volumen persistente y mem_limit: 512m
├── .env.example                     # Plantilla de configuración
└── README.md
```

---

## 3. Diseño de Base de Datos (`rimay_db`)

Para reflejar fielmente el flujo real del kiosco (*clic en "Iniciar conversación" -> elección de idioma + privacidad -> 1 o más preguntas -> tiempo total de atención -> encuesta final Sí=1 / No=0*), el esquema separa **cabecera de sesión** y **turnos de consulta**, más una vista plana lista para Power BI:

1. **`sesiones_kiosco`** *(Ciclo de vida de la conversación)*:
   - `codigo_sesion`, `idioma_escogido` (`es`|`qvw`), `consentimiento_voz`, `fecha_inicio` (al tocar *Iniciar conversación*), `fecha_fin`, **`tiempo_atencion_segundos`** (calculado desde `fecha_inicio`), `total_consultas`, `requirio_facilitador`, **`fue_util`** (`1` = Sí, `0` = No, `NULL` = no respondió).
2. **`interacciones`** *(Cada pregunta y respuesta dada)*:
   - `sesion_id` (FK), `codigo_sesion`, **`pregunta_usuario`** (anonimizada), **`idioma`**, **`respuesta_dada`**, **`fecha_hora`**, **`tiempo_atencion_segundos`** (acumulado desde el inicio de sesión), `categoria_detectada`, `faq_id` (FK), `confianza_nlu`, `intentos`, `resultado`.
3. **`conocimiento_faqs`** *(Procesos de atención del C.S. Chilca)*:
   - 10 FAQs iniciales (2 por cada una de las 5 categorías), con `frases_ejemplo_es`, `frases_ejemplo_qvw`, `respuesta_es`, `respuesta_qvw` y `estado_validacion_qvw`.
4. **`consentimientos_log`** *(Auditoría legal Ley N.° 29733)*.
5. **`vw_reporte_atenciones`** *(Vista SQL lista para Power BI / SQL Server)*.

---

## 4. Ejecución Rápida — Fase 1 (PowerShell en Windows 10/11)

```powershell
# 1. Levantar únicamente MySQL 8 en Docker (límite estricto 512 MB RAM)
docker compose up -d

# 2. Crear y activar entorno virtual (compatible con Python 3.11 o 3.12 de 64 bits)
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Instalar dependencias ligeras de Fase 1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt

# 4. Crear tablas, vista analítica y sembrar las 10 FAQs del C.S. Chilca
python backend/scripts/seed_faqs.py

# 5. Iniciar el servidor FastAPI
uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Documentación interactiva Swagger UI: **http://127.0.0.1:8000/docs**
