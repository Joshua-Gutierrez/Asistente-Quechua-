import { consultarVozApi } from "../core/api.js";
import { state } from "../core/state.js";
import { UI_COPY } from "../data/i18n.js";

const MAX_VOICE_SECONDS = 15;

export function detenerGrabacionVoz(uiRefs) {
  clearInterval(state.recordTimer);
  state.recordTimer = null;
  state.isRecording = false;

  if (uiRefs.btnCapturarVoz) uiRefs.btnCapturarVoz.classList.remove("is-listening");
  if (uiRefs.btnMicEnRespuesta) uiRefs.btnMicEnRespuesta.classList.remove("is-listening");
  if (uiRefs.lblEstadoBotonMic) {
    uiRefs.lblEstadoBotonMic.textContent = UI_COPY[state.idioma].micReposo;
  }
  if (uiRefs.lblMicEnRespuesta) {
    uiRefs.lblMicEnRespuesta.textContent = UI_COPY[state.idioma].micInlineReposo;
  }
  if (uiRefs.lblEstadoGrabacion) {
    uiRefs.lblEstadoGrabacion.classList.remove("listening-active");
  }

  if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
    state.mediaRecorder.stop();
  }
  if (state.mediaStream) {
    state.mediaStream.getTracks().forEach((t) => t.stop());
    state.mediaStream = null;
  }
}

export async function alternarEscuchaVoz({
  uiRefs,
  audioEl,
  mostrarOcupado,
  onResultado,
  onSinPermiso,
  onSinConsentimiento,
}) {
  if (state.isRecording) {
    detenerGrabacionVoz(uiRefs);
    return;
  }

  if (!state.consentimientoVoz) {
    onSinConsentimiento();
    return;
  }

  // Pausar locución previa si el usuario decide hablar encima
  if (audioEl && !audioEl.paused) {
    audioEl.pause();
  }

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

      const vel = state.letraGrande ? "lenta" : "normal";
      mostrarOcupado(true, UI_COPY[state.idioma].cargandoVoz);
      try {
        const data = await consultarVozApi(state.codigoSesion, state.idioma, blob, vel);
        onResultado(data, vel);
      } catch (_) {
        onSinPermiso();
      } finally {
        mostrarOcupado(false);
      }
    };

    state.mediaRecorder = rec;
    state.isRecording = true;
    state.recordSec = 0;

    if (uiRefs.btnCapturarVoz) uiRefs.btnCapturarVoz.classList.add("is-listening");
    if (uiRefs.btnMicEnRespuesta) uiRefs.btnMicEnRespuesta.classList.add("is-listening");
    if (uiRefs.lblEstadoBotonMic) {
      uiRefs.lblEstadoBotonMic.textContent = UI_COPY[state.idioma].micEscuchando;
    }
    if (uiRefs.lblMicEnRespuesta) {
      uiRefs.lblMicEnRespuesta.textContent = UI_COPY[state.idioma].micInlineEscuchando;
    }
    if (uiRefs.lblEstadoGrabacion) {
      uiRefs.lblEstadoGrabacion.classList.add("listening-active");
      uiRefs.lblEstadoGrabacion.textContent =
        state.idioma === "qvw" ? "Uyariykushayki... (0 s)" : "Escuchando... (0 s)";
    }

    rec.start();
    state.recordTimer = setInterval(() => {
      state.recordSec += 1;
      if (uiRefs.lblEstadoGrabacion) {
        uiRefs.lblEstadoGrabacion.textContent =
          state.idioma === "qvw"
            ? `Uyariykushayki... (${state.recordSec} s)`
            : `Escuchando... (${state.recordSec} s)`;
      }
      if (state.recordSec >= MAX_VOICE_SECONDS) detenerGrabacionVoz(uiRefs);
    }, 1000);
  } catch (_) {
    onSinPermiso();
  }
}
