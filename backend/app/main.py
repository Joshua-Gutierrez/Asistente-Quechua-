from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes import router as kiosk_router
from app.api.routes_voice import router_voice
from app.core.config import PROJECT_ROOT, settings
from app.db.database import SessionLocal, get_db
from app.db.models import ConocimientoFaq
from app.services.asr_service import asr_manager, obtener_consumo_ram_mb
from app.services.audio_utils import resolver_ejecutable_ffmpeg
from app.services.gemini_service import gemini_manager
from app.services.nlu_service import nlu_engine
from app.services.tts_service import tts_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Al iniciar FastAPI:
    - NO carga modelos pesados de ASR/TTS en RAM (Lazy Loading estricto reservado a Fase 2).
    - Si la base de datos ya tiene las FAQs cargadas, preentrena el índice ligero TF-IDF (< 20 MB).
    """
    db = SessionLocal()
    try:
        cantidad = nlu_engine.entrenar_desde_bd(db)
        print(f"[RIMAY] Motor NLU TF-IDF char_wb listo con {cantidad} FAQs activas.")
    except Exception as exc:
        print(
            f"[RIMAY] Aviso de arranque: BD aún no inicializada o sin semilla ({exc}). "
            "Ejecute 'python backend/scripts/seed_faqs.py' tras levantar MySQL."
        )
    finally:
        db.close()

    yield


app = FastAPI(
    title="RIMAY — API Asistente Interactivo Bilingüe (Quechua Wanka / Español)",
    description=(
        "Backend local (offline-first) de orientación administrativa para el Centro de Salud de Chilca "
        "(Huancayo, Junín). Cumple Ley N.° 29733 (cero retención de audios y anonimización) y Ley N.° 29735."
    ),
    version="0.3.0-kiosco",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def disable_static_cache_in_dev(request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/kiosco"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response

app.include_router(kiosk_router)
app.include_router(router_voice)

FRONTEND_DIR = PROJECT_ROOT / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount(
        "/kiosco-static",
        StaticFiles(directory=str(FRONTEND_DIR)),
        name="kiosco-static",
    )


@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/kiosco")


@app.get(
    "/kiosco",
    include_in_schema=False,
)
def servir_interfaz_kiosco():
    return FileResponse(
        str(FRONTEND_DIR / "index.html"),
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/sw.js", include_in_schema=False)
def limpiar_service_worker_antiguo():
    """Desregistra cualquier Service Worker residual de otros proyectos en 127.0.0.1:8000."""
    script = (
        "self.addEventListener('install', () => self.skipWaiting());\n"
        "self.addEventListener('activate', () => {\n"
        "  self.registration.unregister();\n"
        "});\n"
    )
    return Response(
        content=script,
        media_type="application/javascript",
        headers={"Cache-Control": "no-store"},
    )


@app.get(
    "/health",
    tags=["Sistema"],
    summary="Verificar estado del servidor, conexión a MySQL y motor NLU",
)
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        total_faqs = (
            db.query(ConocimientoFaq).filter(ConocimientoFaq.vigente.is_(True)).count()
        )
        if total_faqs > 0 and not nlu_engine.esta_cargado:
            nlu_engine.entrenar_desde_bd(db)

        return {
            "status": "healthy",
            "sistema": "Rimay Backend - Fase 2 (ASR + NLU + TTS Local)",
            "timestamp": datetime.now().isoformat(),
            "ram_proceso_mb": obtener_consumo_ram_mb(),
            "database": {
                "conectado": True,
                "motor": db.bind.dialect.name if db.bind else "unknown",
                "faqs_vigentes": total_faqs,
            },
            "nlu_determinista": {
                "cargado": nlu_engine.esta_cargado,
                "algoritmo": "TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5)) + cosine_similarity",
                "faqs_indexadas": nlu_engine.total_faqs,
                "gemini_hibrido_activo": gemini_manager.esta_disponible,
                "gemini_modelo": settings.GEMINI_MODEL if gemini_manager.esta_disponible else None,
            },
            "audio_voz": {
                "ffmpeg_listo": resolver_ejecutable_ffmpeg() is not None,
                "asr_en_ram": asr_manager.idioma_cargado_en_ram,
                "tts_qvw_en_ram": tts_manager.mms_qvw_cargado,
            },
            "privacidad": {
                "retencion_audio_disco": False,
                "consentimiento_previo_obligatorio": True,
            },
        }
    except Exception as exc:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "database": {"conectado": False, "error": str(exc)},
                "sugerencia": "Verifique que el contenedor Docker 'rimay_mysql' esté corriendo.",
            },
        )
