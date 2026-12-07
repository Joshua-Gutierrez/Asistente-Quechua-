import { sintetizarAudioApi } from "../core/api.js";
import { state } from "../core/state.js";
import { UI_COPY } from "../data/i18n.js";

export function b64ABlobUrl(b64) {
  const bin = window.atob(b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return URL.createObjectURL(new Blob([arr], { type: "audio/wav" }));
}

export function limpiarBlobsAudio(audioEl) {
  audioEl.pause();
  audioEl.currentTime = 0;
  ["normal", "lenta"].forEach((k) => {
    if (state.blobAudioCache[k]) {
      URL.revokeObjectURL(state.blobAudioCache[k]);
      state.blobAudioCache[k] = null;
    }
  });
}

export function tocarUrlEnReproductor(audioEl, url, totalPasos = 0, onStepChange = null) {
  audioEl.pause();
  audioEl.src = url;
  audioEl.currentTime = 0;

  let ultimoIdx = -1;
  audioEl.ontimeupdate = () => {
    if (!onStepChange || totalPasos <= 0 || !audioEl.duration) return;
    const progreso = Math.min(0.999, Math.max(0, audioEl.currentTime / audioEl.duration));
    const idxActual = Math.min(totalPasos - 1, Math.floor(progreso * totalPasos));
    if (idxActual !== ultimoIdx) {
      ultimoIdx = idxActual;
      onStepChange(idxActual);
    }
  };

  audioEl.onended = () => {
    if (onStepChange) onStepChange(-1);
  };

  if (onStepChange && totalPasos > 0) {
    onStepChange(0);
  }

  audioEl.play().catch(() => {});
}

export function actualizarEstadoBotonLento(btnHablarLento, lblHablarLento) {
  const esLento = state.velocidadAudio === "lenta";
  btnHablarLento.setAttribute("aria-pressed", String(esLento));
  lblHablarLento.textContent = esLento
    ? UI_COPY[state.idioma].hablarNormal
    : UI_COPY[state.idioma].hablarLento;
}

export async function reproducirAudioRespuesta(
  audioEl,
  btnHablarLento,
  lblHablarLento,
  velocidad,
  totalPasos = 0,
  onStepChange = null
) {
  state.velocidadAudio = velocidad;
  actualizarEstadoBotonLento(btnHablarLento, lblHablarLento);

  if (state.blobAudioCache[velocidad]) {
    tocarUrlEnReproductor(audioEl, state.blobAudioCache[velocidad], totalPasos, onStepChange);
    return;
  }

  try {
    const wavBlob = await sintetizarAudioApi({
      idioma: state.idioma,
      velocidad,
      faqCodigo: state.ultimoFaqCodigo,
      interaccionId: state.ultimoInteraccionId,
      textoLibre: state.ultimoTextoRespuesta,
    });
    if (!wavBlob) return;
    state.blobAudioCache[velocidad] = URL.createObjectURL(wavBlob);
    tocarUrlEnReproductor(audioEl, state.blobAudioCache[velocidad], totalPasos, onStepChange);
  } catch (_) {}
}
