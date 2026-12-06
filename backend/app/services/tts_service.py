"""
Servicio de Síntesis de Voz (TTS) Bilingüe Híbrido y 100 % Local (Offline):
- Quechua Huaylla Wanka ('qvw'):
    1) Si la FAQ cuenta con un archivo institucional '.wav' pregrabado en data/audios_faq/, lo entrega directamente.
    2) Si no existe grabación previa, sintetiza en CPU con 'facebook/mms-tts-qvw' (VitsModel) en memoria RAM.
- Español ('es'):
    Voces nativas Windows SAPI5 (motor subyacente de pyttsx3, 0 MB extra de modelos) generadas en un
    stream de memoria RAM para evitar bloqueos de hilos en FastAPI y evitar escritura en disco.
- Soporta velocidad 'normal' y 'lenta' (preservando el tono natural) y repetición inmediata.
"""

import gc
import io
import json
import os
import re
import subprocess
import threading
import time
import wave
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Literal, Optional

from app.core.config import settings
from app.services.asr_service import obtener_consumo_ram_mb
from app.services.audio_utils import ajustar_velocidad_wav_en_ram, float32_a_wav_bytes

_HF_CACHE_DIR = settings.models_cache_path / "huggingface"
_PIPER_CACHE_DIR = settings.models_cache_path / "piper"
os.environ.setdefault("HF_HOME", str(_HF_CACHE_DIR))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(_HF_CACHE_DIR / "hub"))

# Binario oficial ligero para Windows x64 + Voz neuronal latinoamericana de alta naturalidad
PIPER_WIN64_URL = (
    "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_windows_amd64.zip"
)
PIPER_ES_MODEL_NAME = "es_MX-claude-high"
PIPER_ES_ONNX_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high/es_MX-claude-high.onnx"
)
PIPER_ES_JSON_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high/es_MX-claude-high.onnx.json"
)

VelocidadType = Literal["normal", "lenta"]


@dataclass
class ResultadoTTS:
    wav_bytes: bytes
    idioma: str
    velocidad: str
    fuente: str  # 'pregrabado_wav' | 'mms-tts-qvw' | 'windows_sapi5_pyttsx3'
    latencia_tts_ms: int


_RE_ETIQUETA_VALIDACION = re.compile(r"\[PENDIENTE DE VALIDACIÓN NATIVA\]", re.IGNORECASE)


def limpiar_texto_para_voz(texto: str, idioma: str) -> str:
    """
    Prepara el texto administrativo antes de locutarlo para que suene claro y natural,
    removiendo etiquetas técnicas y expandiendo abreviaturas frecuentes.
    """
    if not texto:
        return ""

    limpio = _RE_ETIQUETA_VALIDACION.sub("", texto).strip()

    if idioma == "es":
        reemplazos_es = [
            ("C.S.", "Centro de Salud"),
            ("N.°", "número"),
            ("07:00 a. m.", "7 de la mañana"),
            ("07:30 a. m.", "7 y 30 de la mañana"),
            ("09:30 a. m.", "9 y 30 de la mañana"),
            ("12:30 p. m.", "12 y 30 de la tarde"),
            ("01:00 p. m.", "1 de la tarde"),
            ("01:30 p. m.", "1 y 30 de la tarde"),
            ("06:30 p. m.", "6 y 30 de la tarde"),
            ("07:00 p. m.", "7 de la noche"),
            ("a. m.", "de la mañana"),
            ("p. m.", "de la tarde"),
            ("1)", "Primero:"),
            ("2)", "Segundo:"),
            ("3)", "Tercero:"),
        ]
        for orig, dest in reemplazos_es:
            limpio = limpio.replace(orig, dest)
    else:
        # En facebook/mms-tts-qvw el vocabulario fonético no pronuncia dígitos arábigos;
        # convertimos horas y numerales frecuentes a palabras en quechua Wanka.
        reemplazos_qvw = [
            ("07:00 a. m.", "qanchis ura tutamanta"),
            ("07:30 a. m.", "qanchis ura chawpi tutamanta"),
            ("09:30 a. m.", "isqun ura chawpi tutamanta"),
            ("12:30 p. m.", "chunka ishkayniyuq ura chawpi"),
            ("01:00 p. m.", "huk ura"),
            ("01:30 p. m.", "huk ura chawpi"),
            ("06:30 p. m.", "suqta ura chawpi"),
            ("07:00 p. m.", "qanchis ura tuta"),
            ("29733", ""),
            ("1)", ""),
            ("2)", ""),
            ("3)", ""),
            ("/", " "),
            ("–", " "),
        ]
        for orig, dest in reemplazos_qvw:
            limpio = limpio.replace(orig, dest)

    limpio = re.sub(r"\s+", " ", limpio).strip()
    return limpio


class GestorTTSHibrido:
    """Motor TTS híbrido con Lazy Loading para 'qvw' y SAPI5/pyttsx3 nativo en RAM para 'es'."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._qvw_model: Any = None
        self._qvw_tokenizer: Any = None

    @property
    def mms_qvw_cargado(self) -> bool:
        return self._qvw_model is not None

    def estado_memoria(self) -> Dict[str, Any]:
        piper_onnx = _PIPER_CACHE_DIR / f"{PIPER_ES_MODEL_NAME}.onnx"
        return {
            "tts_qvw_en_ram": self.mms_qvw_cargado,
            "tts_qvw_modelo": settings.TTS_MMS_QVW_MODEL_ID if self.mms_qvw_cargado else None,
            "tts_es_motor": (
                f"Piper Neural Offline ({PIPER_ES_MODEL_NAME})"
                if piper_onnx.is_file()
                else "Piper Neural Offline (descarga automática en 1.ª llamada a D:\\Rimay\\models_cache)"
            ),
        }

    def liberar_ram(self) -> None:
        with self._lock:
            if self._qvw_model is not None:
                del self._qvw_model
                self._qvw_model = None
            if self._qvw_tokenizer is not None:
                del self._qvw_tokenizer
                self._qvw_tokenizer = None
            gc.collect()

    def _resolver_wav_pregrabado(self, ruta_relativa: Optional[str]) -> Optional[Path]:
        if not ruta_relativa:
            return None
        candidato = Path(ruta_relativa)
        if not candidato.is_absolute():
            candidato = settings.audio_faq_path / candidato
        if candidato.is_file() and candidato.suffix.lower() == ".wav":
            return candidato
        return None

    def _cargar_mms_qvw_unsafe(self) -> None:
        if self._qvw_model is not None and self._qvw_tokenizer is not None:
            return

        try:
            import torch
            from transformers import AutoTokenizer, VitsModel
        except ImportError as exc:
            raise RuntimeError(
                "Paquetes 'torch' / 'transformers' no instalados. Ejecute la instalación de Fase 2."
            ) from exc

        torch.set_num_threads(settings.AI_CPU_THREADS)
        _HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)

        print(f"[RIMAY-TTS] Cargando '{settings.TTS_MMS_QVW_MODEL_ID}' en CPU...")
        self._qvw_tokenizer = AutoTokenizer.from_pretrained(
            settings.TTS_MMS_QVW_MODEL_ID,
            cache_dir=str(_HF_CACHE_DIR),
            local_files_only=settings.AI_LOCAL_FILES_ONLY,
        )
        self._qvw_model = VitsModel.from_pretrained(
            settings.TTS_MMS_QVW_MODEL_ID,
            cache_dir=str(_HF_CACHE_DIR),
            local_files_only=settings.AI_LOCAL_FILES_ONLY,
        )
        self._qvw_model.eval()
        print(
            f"[RIMAY-TTS] Modelo TTS Quechua Wanka listo en RAM ({obtener_consumo_ram_mb()} MB)."
        )

    @staticmethod
    def _descargar_archivo_https(url: str, destino: Path) -> None:
        import requests

        with requests.get(url, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            with open(destino, "wb") as f:
                for bloque in resp.iter_content(chunk_size=1024 * 256):
                    if bloque:
                        f.write(bloque)

    def _asegurar_piper_es_local(self) -> tuple[Path, Path, int]:
        """
        Descarga una única vez el motor ligero Piper Windows x64 (~20 MB) y la voz neuronal
        latinoamericana 'es_MX-claude-high' (~63 MB) dentro de D:\\Rimay\\models_cache\\piper.
        Luego funciona 100 % offline sin ocupar RAM permanente.
        """
        _PIPER_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        piper_exe = _PIPER_CACHE_DIR / "piper" / "piper.exe"
        modelo_onnx = _PIPER_CACHE_DIR / f"{PIPER_ES_MODEL_NAME}.onnx"
        modelo_json = _PIPER_CACHE_DIR / f"{PIPER_ES_MODEL_NAME}.onnx.json"

        with self._lock:
            if not piper_exe.is_file():
                if settings.AI_LOCAL_FILES_ONLY:
                    raise FileNotFoundError("Binario Piper no encontrado en modo offline estricto.")
                zip_destino = _PIPER_CACHE_DIR / "piper_windows_amd64.zip"
                print("[RIMAY-TTS] Descargando motor ligero Piper Windows x64 en D:\\Rimay\\models_cache\\piper...")
                self._descargar_archivo_https(PIPER_WIN64_URL, zip_destino)
                with zipfile.ZipFile(zip_destino, "r") as zf:
                    zf.extractall(_PIPER_CACHE_DIR)
                zip_destino.unlink(missing_ok=True)

            if not modelo_onnx.is_file() or modelo_onnx.stat().st_size < 1024 or not modelo_json.is_file():
                if settings.AI_LOCAL_FILES_ONLY:
                    raise FileNotFoundError("Voz Piper español no encontrada en modo offline estricto.")
                import shutil
                from huggingface_hub import hf_hub_download

                print(
                    f"[RIMAY-TTS] Descargando voz neuronal latinoamericana '{PIPER_ES_MODEL_NAME}' vía HuggingFace Hub en D:\\Rimay\\models_cache\\piper..."
                )
                ruta_onnx_hf = hf_hub_download(
                    repo_id="rhasspy/piper-voices",
                    filename="es/es_MX/claude/high/es_MX-claude-high.onnx",
                    cache_dir=str(_HF_CACHE_DIR),
                )
                ruta_json_hf = hf_hub_download(
                    repo_id="rhasspy/piper-voices",
                    filename="es/es_MX/claude/high/es_MX-claude-high.onnx.json",
                    cache_dir=str(_HF_CACHE_DIR),
                )
                shutil.copy2(ruta_onnx_hf, modelo_onnx)
                shutil.copy2(ruta_json_hf, modelo_json)

        sample_rate = 22050
        try:
            cfg = json.loads(modelo_json.read_text(encoding="utf-8"))
            sample_rate = int(cfg.get("audio", {}).get("sample_rate", 22050))
        except Exception:
            pass

        return piper_exe, modelo_onnx, sample_rate

    def _sintetizar_es_piper_ram(self, texto: str, velocidad: VelocidadType) -> bytes:
        """
        Sintetiza todo el párrafo completo con voz neuronal latinoamericana natural usando
        '--output-raw' por tuberías en memoria RAM (garantiza que nunca corte frases largas).
        """
        piper_exe, modelo_onnx, sample_rate = self._asegurar_piper_es_local()

        # Una sola línea continua para que Piper locute todas las oraciones de principio a fin
        texto_continuo = " ".join(texto.splitlines()).strip()
        length_scale = "1.30" if velocidad == "lenta" else "1.02"

        comando = [
            str(piper_exe),
            "--model",
            str(modelo_onnx),
            "--output-raw",
            "--length_scale",
            length_scale,
            "--sentence_silence",
            "0.28",
        ]

        proceso = subprocess.run(
            comando,
            input=texto_continuo.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(piper_exe.parent),
            check=False,
        )

        if proceso.returncode != 0 or not proceso.stdout:
            detalle = proceso.stderr.decode("utf-8", errors="ignore").strip()
            raise RuntimeError(f"Error en Piper TTS: {detalle}")

        buffer_wav = io.BytesIO()
        with wave.open(buffer_wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # PCM 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(proceso.stdout)

        return buffer_wav.getvalue()

    def _sintetizar_es_sapi5_ram(self, texto: str, velocidad: VelocidadType) -> bytes:
        """
        Sintetiza voz en Español usando el motor nativo Windows SAPI5 (usado por pyttsx3)
        volcando el PCM directamente a memoria RAM (SpMemoryStream) para máxima estabilidad
        concurrente en FastAPI y 0 escritura en disco.
        """
        try:
            import pyttsx3  # noqa: F401 - Verifica presencia del paquete requerido en el stack
            import pythoncom
            import win32com.client
        except ImportError as exc:
            raise RuntimeError(
                "Paquetes 'pyttsx3' / 'pywin32' no instalados. Ejecute la instalación de Fase 2."
            ) from exc

        pythoncom.CoInitialize()
        try:
            voz = win32com.client.Dispatch("SAPI.SpVoice")

            # Selecciona automáticamente una voz en Español instalada en Windows (Sabina, Helena, Laura, etc.)
            voces_disponibles = voz.GetVoices()
            for idx in range(voces_disponibles.Count):
                candidata = voces_disponibles.Item(idx)
                desc = candidata.GetDescription().lower()
                idioma_attr = str(candidata.GetAttribute("Language")).lower()
                if (
                    "spanish" in desc
                    or "español" in desc
                    or "sabina" in desc
                    or "helena" in desc
                    or "laura" in desc
                    or idioma_attr in ("c0a", "80a", "280a", "40a")  # Códigos LCID Español (ES/MX/PE)
                ):
                    voz.Voice = candidata
                    break

            # SAPI5 Rate: 0 = normal, -3 = velocidad lenta clara
            voz.Rate = -3 if velocidad == "lenta" else 0
            voz.Volume = 100

            stream = win32com.client.Dispatch("SAPI.SpMemoryStream")
            # SAFT22kHz16BitMono = 22 (22050 Hz, 16-bit PCM mono)
            stream.Format.Type = 22
            voz.AudioOutputStream = stream
            voz.Speak(texto)

            raw_pcm = bytes(stream.GetData())
            buffer_wav = io.BytesIO()
            with wave.open(buffer_wav, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(22050)
                wf.writeframes(raw_pcm)

            return buffer_wav.getvalue()
        finally:
            pythoncom.CoUninitialize()

    def _sintetizar_qvw_mms_ram(self, texto: str, velocidad: VelocidadType) -> bytes:
        import torch

        with self._lock:
            self._cargar_mms_qvw_unsafe()

            # En HuggingFace VitsModel, speaking_rate es un atributo directo de la instancia del modelo
            usa_speaking_rate_nativo = False
            tasa_objetivo = 0.78 if velocidad == "lenta" else 1.0
            if hasattr(self._qvw_model, "speaking_rate"):
                self._qvw_model.speaking_rate = tasa_objetivo
                usa_speaking_rate_nativo = True
            if hasattr(self._qvw_model.config, "speaking_rate"):
                self._qvw_model.config.speaking_rate = tasa_objetivo

            inputs = self._qvw_tokenizer(texto, return_tensors="pt")
            if inputs["input_ids"].shape[1] == 0:
                raise ValueError("El texto en Quechua Wanka no contiene caracteres sintetizables.")

            with torch.inference_mode():
                salida = self._qvw_model(**inputs).waveform

            waveform_np = salida.squeeze().cpu().numpy()
            sample_rate = int(self._qvw_model.config.sampling_rate)
            wav_bytes = float32_a_wav_bytes(waveform_np, sample_rate)

        # Respaldo adicional con filtro atempo en RAM si la versión de VitsModel no expuso speaking_rate
        if velocidad == "lenta" and not usa_speaking_rate_nativo:
            wav_bytes = ajustar_velocidad_wav_en_ram(wav_bytes, factor_atempo=0.78)

        return wav_bytes

    def sintetizar(
        self,
        texto: str,
        idioma: Literal["es", "qvw"],
        velocidad: VelocidadType = "normal",
        ruta_audio_pregrabado: Optional[str] = None,
    ) -> ResultadoTTS:
        inicio = time.perf_counter()

        # 1. Prioridad Híbrida: Si existe audio institucional .wav pregrabado en disco, devolverlo
        archivo_wav = self._resolver_wav_pregrabado(ruta_audio_pregrabado)
        if archivo_wav is not None:
            wav_bytes = archivo_wav.read_bytes()
            if velocidad == "lenta":
                wav_bytes = ajustar_velocidad_wav_en_ram(wav_bytes, factor_atempo=0.78)
            latencia_ms = max(1, int((time.perf_counter() - inicio) * 1000))
            return ResultadoTTS(
                wav_bytes=wav_bytes,
                idioma=idioma,
                velocidad=velocidad,
                fuente="pregrabado_wav",
                latencia_tts_ms=latencia_ms,
            )

        # 2. Síntesis local en memoria RAM
        texto_limpio = limpiar_texto_para_voz(texto, idioma)
        if not texto_limpio:
            raise ValueError("No hay texto válido para sintetizar en audio.")

        if idioma == "es":
            try:
                wav_bytes = self._sintetizar_es_piper_ram(texto_limpio, velocidad)
                fuente = f"piper_neural_{PIPER_ES_MODEL_NAME}"
            except Exception as exc_piper:
                print(f"[RIMAY-TTS] Aviso: usando respaldo Windows SAPI5 ({exc_piper})")
                wav_bytes = self._sintetizar_es_sapi5_ram(texto_limpio, velocidad)
                fuente = "windows_sapi5_pyttsx3"
        else:
            wav_bytes = self._sintetizar_qvw_mms_ram(texto_limpio, velocidad)
            fuente = "mms-tts-qvw"

        latencia_ms = max(1, int((time.perf_counter() - inicio) * 1000))
        return ResultadoTTS(
            wav_bytes=wav_bytes,
            idioma=idioma,
            velocidad=velocidad,
            fuente=fuente,
            latencia_tts_ms=latencia_ms,
        )


tts_manager = GestorTTSHibrido()
