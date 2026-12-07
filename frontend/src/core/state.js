export const state = {
  codigoSesion: null,
  idioma: "es",
  consentimientoRegistrado: false,
  consentimientoVoz: false,
  letraGrande: false,
  bloqueoKiosco: true,

  isRecording: false,
  mediaRecorder: null,
  mediaStream: null,
  audioChunks: [],
  recordTimer: null,
  recordSec: 0,

  ultimoFaqCodigo: null,
  ultimoInteraccionId: null,
  ultimoTextoRespuesta: "",
  velocidadAudio: "normal",
  blobAudioCache: { normal: null, lenta: null },
};

export function resetearEstadoSesion() {
  state.codigoSesion = null;
  state.consentimientoRegistrado = false;
  state.consentimientoVoz = false;
  state.ultimoFaqCodigo = null;
  state.ultimoInteraccionId = null;
  state.ultimoTextoRespuesta = "";
}
