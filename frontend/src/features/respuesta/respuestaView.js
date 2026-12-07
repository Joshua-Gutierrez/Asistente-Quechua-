import { detectarDocumentoParaPaso } from "../../data/documentVisuals.js";
import { TOPIC_COLORS, sv } from "../../shared/icons.js";

/**
 * Vista de respuesta paso a paso o ficha TUPA con apoyo visual y micrófono continuo.
 */
export function renderRespuestaView({
  t,
  idioma,
  topic,
  steps,
  stepIdx,
  origenRespuesta,
  ultimoTextoRespuesta,
  velocidadAudio,
  isRecording,
}) {
  const color = TOPIC_COLORS[topic] || "#1366b3";

  if (origenRespuesta === "documento_tupa") {
    return `
      <div class="tupa-box">
        <span class="doc-visual-kicker">${t.tupaBadge}</span>
        <div class="tupa-text">${ultimoTextoRespuesta}</div>
      </div>
      <div class="row-3">
        <button type="button" class="cta ghost" data-act="listen">${sv("sound")}<span>${t.listen}</span></button>
        <button type="button" class="cta ghost" data-act="slow" aria-pressed="${velocidadAudio === "lenta"}">
          <span>${velocidadAudio === "lenta" ? t.normalSpeed : t.slow}</span>
        </button>
        <button type="button" class="cta ${isRecording ? "is-listening" : ""}" data-act="mic-inline">
          ${sv("mic")}<span>${isRecording ? t.micInlineStop : t.micInline}</span>
        </button>
      </div>
      <button type="button" class="cta" data-act="finish">${sv("ok")}<span>${t.done}</span></button>
    `;
  }

  const n = steps.length;
  const pasoActual = steps[stepIdx] || { titulo: "", detalle: "" };
  const docVisual = detectarDocumentoParaPaso(pasoActual);
  const isLast = stepIdx >= n - 1;

  return `
    <div class="dots" style="--c:${color}">
      ${steps.map((_, i) => `<i class="${i === stepIdx ? "on" : ""}"></i>`).join("")}
      <span class="lead" style="margin-left:.45rem">${t.step(stepIdx + 1, n)}</span>
    </div>

    <div class="answer-split ${docVisual ? "has-doc" : ""}">
      <article class="step" style="--c:${color}">
        <div class="kick"><span class="num">${stepIdx + 1}</span>${t.t[topic] || "Rimay"}</div>
        <h2>${pasoActual.titulo}</h2>
        <p>${pasoActual.detalle}</p>
      </article>
      ${
        docVisual
          ? `<aside class="doc-visual-card">
              <span class="doc-visual-kicker">${t.docKicker}</span>
              <div class="doc-visual-svg">${docVisual.svg}</div>
              <span class="doc-visual-caption">${idioma === "qvw" ? docVisual.etiquetaQvw : docVisual.etiquetaEs}</span>
            </aside>`
          : ""
      }
    </div>

    <div class="row-3">
      <button type="button" class="cta ghost" data-act="listen">${sv("sound")}<span>${t.listen}</span></button>
      <button type="button" class="cta ghost" data-act="slow" aria-pressed="${velocidadAudio === "lenta"}">
        <span>${velocidadAudio === "lenta" ? t.normalSpeed : t.slow}</span>
      </button>
      <button type="button" class="cta ${isRecording ? "is-listening" : ""}" data-act="mic-inline">
        ${sv("mic")}<span>${isRecording ? t.micInlineStop : t.micInline}</span>
      </button>
    </div>

    <div class="row">
      <button type="button" class="cta ghost" data-act="prev" ${stepIdx === 0 ? "disabled" : ""}>
        ${sv("back")}<span>${t.prev}</span>
      </button>
      ${
        isLast
          ? `<button type="button" class="cta" data-act="finish">${sv("ok")}<span>${t.done}</span></button>`
          : `<button type="button" class="cta" data-act="next"><span>${t.next}</span>${sv("next")}</button>`
      }
    </div>
  `;
}
