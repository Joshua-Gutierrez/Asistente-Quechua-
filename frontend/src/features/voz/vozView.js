import { sv } from "../../shared/icons.js";

/**
 * Vista de consulta por voz con micrófono central.
 */
export function renderVozView(t, isRecording, idioma, voiceHint) {
  const recClass = isRecording ? "is-listening" : "";
  const msgGuia = voiceHint || t.vP;
  return `
    <button type="button" class="ring ${recClass}" id="btnMicRing" aria-label="${t.vT}">
      ${sv("mic")}
    </button>
    <div class="center">
      <h1>${isRecording ? (idioma === "qvw" ? "Uyariykushayki..." : "Escuchando...") : t.vT}</h1>
      <p class="lead" style="margin-top:.4rem">${msgGuia}</p>
    </div>
    <button type="button" class="cta ghost" data-go-home>${t.cancel}</button>
  `;
}
