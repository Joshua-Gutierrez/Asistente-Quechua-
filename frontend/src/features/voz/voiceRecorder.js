import { consultarVozApi } from "../../core/api.js";
import { state } from "../../core/state.js";

/**
 * Detiene la grabación activa y libera las pistas de audio en RAM.
 */
export function detenerGrabacionSiActiva() {
  if (!state.isRecording) return;
  state.isRecording = false;
  if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
    state.mediaRecorder.stop();
  }
  if (state.mediaStream) {
    state.mediaStream.getTracks().forEach((tr) => tr.stop());
    state.mediaStream = null;
  }
}

/**
 * Alterna el estado del micrófono (inicia o detiene grabación en RAM).
 */
export async function alternarMicrofono({
  audioEl,
  onNeedConsent,
  onRender,
  onLoading,
  onSuccess,
  onError,
  onFallbackHome,
}) {
  if (!state.consentimientoVoz) {
    onNeedConsent();
    return;
  }
  if (state.isRecording) {
    detenerGrabacionSiActiva();
    onRender();
    return;
  }

  audioEl.pause();
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
    });
    state.mediaStream = stream;
    state.audioChunks = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : "";
    const rec = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);

    rec.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) state.audioChunks.push(e.data);
    };
    rec.onstop = async () => {
      const blob = new Blob(state.audioChunks, { type: rec.mimeType || "audio/webm" });
      state.audioChunks = [];
      if (blob.size < 400) return;

      onLoading();
      try {
        const data = await consultarVozApi(state.codigoSesion, state.idioma, blob, state.velocidadAudio);
        onSuccess(data);
      } catch (_) {
        onError();
      }
    };

    state.mediaRecorder = rec;
    state.isRecording = true;
    rec.start();
    onRender();
  } catch (_) {
    onFallbackHome();
  }
}
