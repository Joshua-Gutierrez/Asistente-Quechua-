"""
Gestor de Reconocimiento Automático de Voz (ASR) Bilingüe con Lazy Loading estricto en RAM.
- Español ('es'): faster-whisper modelo 'base' cuantizado en int8 sobre CPU.
- Quechua Huaylla Wanka ('qvw'): facebook/mms-1b-all con set_target_lang('qvw') y load_adapter('qvw').

Reglas de hardware y privacidad:
1. NO carga ningún modelo al iniciar FastAPI.
2. Mantiene como máximo UN motor ASR en RAM a la vez: al cambiar de idioma descarga el anterior
   mediante 'del' + 'gc.collect()' para cuidar los 16 GB de RAM de la PC.
3. Procesa buffers NumPy en memoria (cero archivos de audio de usuario en disco - Ley N.° 29733).
"""

import gc
import os
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, Literal, Optional

from app.core.config import settings
from app.services.audio_utils import TARGET_SAMPLE_RATE, convertir_bytes_a_pcm16k_mono

# Asegura desde el inicio que Hugging Face guarde todo en D:\Rimay\models_cache y no en C:\
_HF_CACHE_DIR = settings.models_cache_path / "huggingface"
_WHISPER_CACHE_DIR = settings.models_cache_path / "faster_whisper"
os.environ.setdefault("HF_HOME", str(_HF_CACHE_DIR))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(_HF_CACHE_DIR / "hub"))

MAX_AUDIO_DURATION_SECONDS = 45.0
MIN_AUDIO_DURATION_SECONDS = 0.25


@dataclass
class ResultadoASR:
    texto: str
    idioma: str
    motor_usado: str
    duracion_audio_seg: float
    latencia_asr_ms: int
    hubo_cambio_modelo_ram: bool


def obtener_consumo_ram_mb() -> float:
    """Devuelve la memoria RAM RSS actual (en MB) ocupada por el proceso Python del backend."""
    try:
        import psutil

        proceso = psutil.Process(os.getpid())
        return round(proceso.memory_info().rss / (1024 * 1024), 1)
    except Exception:
        return 0.0


class GestorASRLazy:
    """Controlador thread-safe de modelos ASR con exclusión mutua en RAM."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._idioma_activo: Optional[Literal["es", "qvw"]] = None
        self._whisper_model: Any = None
        self._mms_model: Any = None
        self._mms_processor: Any = None

    @property
    def idioma_cargado_en_ram(self) -> Optional[str]:
        return self._idioma_activo

    def estado_memoria(self) -> Dict[str, Any]:
        return {
            "asr_idioma_en_ram": self._idioma_activo,
            "asr_modelo_activo": (
                f"faster-whisper ({settings.ASR_WHISPER_MODEL_SIZE}, int8)"
                if self._idioma_activo == "es"
                else (
                    f"{settings.ASR_MMS_MODEL_ID} (adapter='qvw')"
                    if self._idioma_activo == "qvw"
                    else None
                )
            ),
            "ram_proceso_mb": obtener_consumo_ram_mb(),
            "ruta_cache_modelos": str(settings.models_cache_path),
        }

    def liberar_ram(self) -> Dict[str, Any]:
        """Descarga explícitamente cualquier modelo ASR activo y fuerza recolección de basura."""
        with self._lock:
            antes_mb = obtener_consumo_ram_mb()
            previo = self._idioma_activo
            self._descargar_unsafe()
            despues_mb = obtener_consumo_ram_mb()
            return {
                "modelo_descargado": previo,
                "ram_antes_mb": antes_mb,
                "ram_despues_mb": despues_mb,
            }

    def _descargar_unsafe(self) -> None:
        if self._whisper_model is not None:
            del self._whisper_model
            self._whisper_model = None
        if self._mms_model is not None:
            del self._mms_model
            self._mms_model = None
        if self._mms_processor is not None:
            del self._mms_processor
            self._mms_processor = None
        self._idioma_activo = None
        gc.collect()
        gc.collect()

    def _cargar_es_unsafe(self) -> bool:
        """Carga faster-whisper base int8 en CPU, descargando MMS antes si estaba activo."""
        if self._idioma_activo == "es" and self._whisper_model is not None:
            return False

        cambio = self._idioma_activo is not None
        if cambio:
            print("[RIMAY-ASR] Descargando modelo ASR anterior ('qvw') para liberar RAM...")
            self._descargar_unsafe()

        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Paquete 'faster-whisper' no instalado. Ejecute las instrucciones de instalación de Fase 2."
            ) from exc

        _WHISPER_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        print(
            f"[RIMAY-ASR] Cargando faster-whisper '{settings.ASR_WHISPER_MODEL_SIZE}' (int8, CPU)..."
        )
        self._whisper_model = WhisperModel(
            settings.ASR_WHISPER_MODEL_SIZE,
            device="cpu",
            compute_type="int8",
            cpu_threads=settings.AI_CPU_THREADS,
            download_root=str(_WHISPER_CACHE_DIR),
            local_files_only=settings.AI_LOCAL_FILES_ONLY,
        )
        self._idioma_activo = "es"
        print(f"[RIMAY-ASR] Modelo Español listo en RAM ({obtener_consumo_ram_mb()} MB).")
        return True

    def _cargar_qvw_unsafe(self) -> bool:
        """Carga facebook/mms-1b-all con adaptador 'qvw' en CPU, descargando Whisper antes si estaba activo."""
        if (
            self._idioma_activo == "qvw"
            and self._mms_model is not None
            and self._mms_processor is not None
        ):
            return False

        cambio = self._idioma_activo is not None
        if cambio:
            print("[RIMAY-ASR] Descargando modelo ASR anterior ('es') para liberar RAM...")
            self._descargar_unsafe()

        try:
            import torch
            from transformers import AutoProcessor, Wav2Vec2ForCTC
        except ImportError as exc:
            raise RuntimeError(
                "Paquetes 'torch' / 'transformers' no instalados. Ejecute la instalación de Fase 2."
            ) from exc

        torch.set_num_threads(settings.AI_CPU_THREADS)
        _HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)

        print(
            f"[RIMAY-ASR] Cargando '{settings.ASR_MMS_MODEL_ID}' con adaptador 'qvw' en CPU..."
        )
        processor = AutoProcessor.from_pretrained(
            settings.ASR_MMS_MODEL_ID,
            cache_dir=str(_HF_CACHE_DIR),
            local_files_only=settings.AI_LOCAL_FILES_ONLY,
        )
        model = Wav2Vec2ForCTC.from_pretrained(
            settings.ASR_MMS_MODEL_ID,
            cache_dir=str(_HF_CACHE_DIR),
            low_cpu_mem_usage=True,
            local_files_only=settings.AI_LOCAL_FILES_ONLY,
        )

        # Configuración explícita obligatoria para Quechua Huaylla Wanka (qvw)
        processor.tokenizer.set_target_lang("qvw")
        model.load_adapter("qvw")
        model.eval()

        self._mms_processor = processor
        self._mms_model = model
        self._idioma_activo = "qvw"
        print(f"[RIMAY-ASR] Modelo Quechua Wanka ('qvw') listo en RAM ({obtener_consumo_ram_mb()} MB).")
        return True

    def transcribir_en_memoria(
        self, audio_bytes: bytes, idioma: Literal["es", "qvw"]
    ) -> ResultadoASR:
        """
        Convierte bytes de audio a PCM 16 kHz mono en RAM, transcribe con el motor correspondiente
        y destruye inmediatamente el arreglo de audio temporal.
        """
        inicio = time.perf_counter()
        audio_np = convertir_bytes_a_pcm16k_mono(audio_bytes)

        try:
            duracion_seg = round(float(audio_np.shape[0]) / TARGET_SAMPLE_RATE, 2)
            if duracion_seg < MIN_AUDIO_DURATION_SECONDS:
                raise ValueError(
                    "El audio capturado es demasiado corto (< 0.25 s). Intente hablar un poco más claro."
                )
            if duracion_seg > MAX_AUDIO_DURATION_SECONDS:
                raise ValueError(
                    f"El audio supera el máximo permitido de {int(MAX_AUDIO_DURATION_SECONDS)} segundos."
                )

            with self._lock:
                if idioma == "es":
                    hubo_cambio = self._cargar_es_unsafe()
                    prompt_chilca = (
                        "Centro de Salud de Chilca: sacar cita, cupos del día, horario de atención, "
                        "Admisión, Caja, Triaje, Laboratorio, Farmacia, Vacunación, SIS, DNI, historia clínica."
                    )
                    segmentos, _ = self._whisper_model.transcribe(
                        audio_np,
                        language="es",
                        beam_size=4,
                        vad_filter=True,
                        condition_on_previous_text=False,
                        initial_prompt=prompt_chilca,
                    )
                    texto = " ".join(seg.text.strip() for seg in segmentos).strip()
                    motor = f"faster-whisper-{settings.ASR_WHISPER_MODEL_SIZE}-int8"
                else:
                    import torch

                    hubo_cambio = self._cargar_qvw_unsafe()
                    inputs = self._mms_processor(
                        audio_np,
                        sampling_rate=TARGET_SAMPLE_RATE,
                        return_tensors="pt",
                    )
                    with torch.inference_mode():
                        logits = self._mms_model(**inputs).logits
                    ids = torch.argmax(logits, dim=-1)[0]
                    texto = self._mms_processor.decode(ids).strip()
                    del inputs, logits, ids
                    motor = f"{settings.ASR_MMS_MODEL_ID}:qvw"

            latencia_ms = max(1, int((time.perf_counter() - inicio) * 1000))
            return ResultadoASR(
                texto=texto,
                idioma=idioma,
                motor_usado=motor,
                duracion_audio_seg=duracion_seg,
                latencia_asr_ms=latencia_ms,
                hubo_cambio_modelo_ram=hubo_cambio,
            )
        finally:
            # Destrucción explícita del buffer PCM de voz del usuario en RAM (Ley N.° 29733)
            del audio_np


asr_manager = GestorASRLazy()
