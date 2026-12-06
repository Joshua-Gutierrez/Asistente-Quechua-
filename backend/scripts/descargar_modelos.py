"""
Script de pre-descarga rápida de modelos locales de voz en D:\\Rimay\\models_cache.
Permite dejar listos los modelos ASR/TTS con barra de progreso visible en consola
antes de abrir el kiosco al público (luego el sistema opera 100 % offline).
"""

import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings

hf_cache = settings.models_cache_path / "huggingface"
whisper_cache = settings.models_cache_path / "faster_whisper"
os.environ["HF_HOME"] = str(hf_cache)
os.environ["HUGGINGFACE_HUB_CACHE"] = str(hf_cache / "hub")
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"


def main() -> None:
    print("=================================================================")
    print(" RIMAY — Preparando modelos locales en:", settings.models_cache_path)
    print("=================================================================")

    print("\n[1/3] Verificando ASR Español (faster-whisper 'base' int8 - ~145 MB)...")
    from faster_whisper import WhisperModel

    m_es = WhisperModel(
        settings.ASR_WHISPER_MODEL_SIZE,
        device="cpu",
        compute_type="int8",
        download_root=str(whisper_cache),
    )
    del m_es
    print("[OK] ASR Español listo en disco.")

    print("\n[2/3] Verificando TTS Quechua Wanka (facebook/mms-tts-qvw - ~140 MB)...")
    from transformers import AutoTokenizer, VitsModel

    AutoTokenizer.from_pretrained(settings.TTS_MMS_QVW_MODEL_ID, cache_dir=str(hf_cache))
    m_tts = VitsModel.from_pretrained(settings.TTS_MMS_QVW_MODEL_ID, cache_dir=str(hf_cache))
    del m_tts
    print("[OK] TTS Quechua Wanka listo en disco.")

    print("\n[3/3] Descargando ASR Quechua Wanka (facebook/mms-1b-all + adaptador 'qvw' - ~3.86 GB)...")
    from transformers import AutoProcessor, Wav2Vec2ForCTC

    proc = AutoProcessor.from_pretrained(settings.ASR_MMS_MODEL_ID, cache_dir=str(hf_cache))
    proc.tokenizer.set_target_lang("qvw")
    m_qvw = Wav2Vec2ForCTC.from_pretrained(
        settings.ASR_MMS_MODEL_ID,
        cache_dir=str(hf_cache),
        low_cpu_mem_usage=True,
    )
    m_qvw.load_adapter("qvw")
    del m_qvw, proc
    print("\n=================================================================")
    print(" ¡TODOS LOS MODELOS ESTÁN GUARDADOS 100 % LOCALMENTE EN D:\\Rimay!")
    print(" Ya puedes levantar uvicorn y el kiosco responderá sin esperas de red.")
    print("=================================================================")


if __name__ == "__main__":
    main()
