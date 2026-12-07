from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


# Apunta a la raíz del proyecto (d:\Rimay\.env)
PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE_PATH = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Configuración centralizada de Rimay cargada desde variables de entorno."""

    APP_ENV: str = "development"
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173,http://127.0.0.1:5173"

    # Conexión SQLAlchemy (MySQL 8 en Fase 1/2; intercambiable a SQLite/SQLCipher luego)
    DATABASE_URL: str = (
        "mysql+pymysql://rimay_user:rimay_pass_2026@127.0.0.1:3307/rimay_db?charset=utf8mb4"
    )

    # Parámetros del motor NLU determinista y reglas de negocio
    NLU_CONFIDENCE_THRESHOLD_ES: float = 0.32
    NLU_CONFIDENCE_THRESHOLD_QVW: float = 0.28
    MAX_VOICE_FAILED_ATTEMPTS: int = 2
    SESSION_TIMEOUT_SECONDS: int = 180

    # Carpeta para audios institucionales pregrabados de FAQs y caché local de modelos (en disco D:)
    AUDIO_FAQ_DIR: str = "data/audios_faq"
    MODELS_CACHE_DIR: str = "models_cache"

    # Modelos IA Fase 2 (100% CPU con Lazy Loading)
    ASR_WHISPER_MODEL_SIZE: str = "base"
    ASR_MMS_MODEL_ID: str = "facebook/mms-1b-all"
    TTS_MMS_QVW_MODEL_ID: str = "facebook/mms-tts-qvw"
    AI_CPU_THREADS: int = 4
    AI_LOCAL_FILES_ONLY: bool = False
    MAX_AUDIO_UPLOAD_MB: int = 10
    FFMPEG_BINARY: str = ""

    # Motor Conversacional Híbrido con Gemini API (fallback automático a TF-IDF local si no hay red)
    GEMINI_API_KEY: str = ""
    GEMINI_ENABLED: bool = True
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_TIMEOUT_SECONDS: float = 10.0

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def models_cache_path(self) -> Path:
        ruta = Path(self.MODELS_CACHE_DIR)
        if not ruta.is_absolute():
            ruta = PROJECT_ROOT / ruta
        ruta.mkdir(parents=True, exist_ok=True)
        return ruta

    @property
    def audio_faq_path(self) -> Path:
        ruta = Path(self.AUDIO_FAQ_DIR)
        if not ruta.is_absolute():
            ruta = PROJECT_ROOT / ruta
        ruta.mkdir(parents=True, exist_ok=True)
        return ruta


settings = Settings()
