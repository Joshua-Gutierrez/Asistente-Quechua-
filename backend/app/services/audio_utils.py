"""
Utilidades de conversión y manipulación de audio 100 % en memoria RAM.
Cumple estrictamente la Ley N.° 29733: ningún audio de usuario toca el disco duro.
"""

import io
import shutil
import subprocess
import wave
from typing import Optional

import numpy as np

from app.core.config import settings

TARGET_SAMPLE_RATE = 16000


def resolver_ejecutable_ffmpeg() -> Optional[str]:
    """
    Localiza el ejecutable de ffmpeg en este orden:
    1) Ruta explícita en FFMPEG_BINARY (.env)
    2) Ejecutable 'ffmpeg' en el PATH de Windows
    3) Binario estático provisto por 'imageio-ffmpeg' dentro de .venv
    """
    if settings.FFMPEG_BINARY:
        return settings.FFMPEG_BINARY

    en_path = shutil.which("ffmpeg")
    if en_path:
        return en_path

    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def convertir_bytes_a_pcm16k_mono(audio_bytes: bytes) -> np.ndarray:
    """
    Convierte bytes de audio (.webm, .ogg, .wav, .mp3, .m4a) a un arreglo NumPy float32
    mono a 16 kHz usando tuberías en memoria (pipe:0 -> pipe:1) con ffmpeg.
    Cero escritura en disco.
    """
    if not audio_bytes:
        raise ValueError("El archivo de audio recibido está vacío.")

    ffmpeg_exe = resolver_ejecutable_ffmpeg()
    if not ffmpeg_exe:
        raise RuntimeError(
            "No se encontró 'ffmpeg'. Instale 'imageio-ffmpeg' en .venv o agregue ffmpeg al PATH de Windows."
        )

    # Filtro acústico en RAM: limpia zumbido grave de micrófono (<90Hz), ruido agudo (>7600Hz)
    # y normaliza el volumen de voz para reducir errores fonéticos en MMS-1B y Whisper.
    comando = [
        ffmpeg_exe,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-af",
        "highpass=f=90,lowpass=f=7600,dynaudnorm=p=0.9:s=5",
        "-f",
        "f32le",
        "-acodec",
        "pcm_f32le",
        "-ac",
        "1",
        "-ar",
        str(TARGET_SAMPLE_RATE),
        "pipe:1",
    ]

    proceso = subprocess.run(
        comando,
        input=audio_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    if proceso.returncode != 0:
        detalle = proceso.stderr.decode("utf-8", errors="ignore").strip()
        raise ValueError(f"Error al decodificar el audio en memoria con ffmpeg: {detalle}")

    pcm_array = np.frombuffer(proceso.stdout, dtype=np.float32).copy()
    if pcm_array.size == 0:
        raise ValueError("El audio decodificado no contiene muestras válidas.")

    return pcm_array


def float32_a_wav_bytes(waveform: np.ndarray, sample_rate: int) -> bytes:
    """Empaqueta un arreglo NumPy float32 (-1.0 a 1.0) en bytes WAV PCM de 16 bits en memoria."""
    datos = np.squeeze(waveform)
    datos = np.clip(datos, -1.0, 1.0)
    pcm16 = (datos * 32767.0).astype(np.int16)

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16 bits = 2 bytes
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())

    return buffer.getvalue()


def ajustar_velocidad_wav_en_ram(wav_bytes: bytes, factor_atempo: float = 0.78) -> bytes:
    """
    Ajusta la velocidad de reproducción de un audio WAV en memoria usando el filtro 'atempo'
    de ffmpeg (preserva el tono natural de la voz sin deformarla).
    Ej.: factor_atempo=0.78 produce 'velocidad lenta' clara y natural.
    """
    ffmpeg_exe = resolver_ejecutable_ffmpeg()
    if not ffmpeg_exe or abs(factor_atempo - 1.0) < 0.02:
        return wav_bytes

    factor_seguro = max(0.5, min(2.0, factor_atempo))
    comando = [
        ffmpeg_exe,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-filter:a",
        f"atempo={factor_seguro:.2f}",
        "-f",
        "wav",
        "pipe:1",
    ]

    proceso = subprocess.run(
        comando,
        input=wav_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proceso.returncode != 0 or not proceso.stdout:
        return wav_bytes

    return proceso.stdout
