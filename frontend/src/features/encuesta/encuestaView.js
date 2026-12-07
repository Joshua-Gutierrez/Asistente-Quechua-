import { ICONS, ic } from "../../shared/icons.js";

/**
 * Vista de encuesta de utilidad (Sí / No).
 */
export function renderEncuestaView(t) {
  return `
    <h1 class="center">${t.rate}</h1>
    <div class="grid2 keep">
      <button type="button" class="big-btn tile" data-rate="1" style="min-height:210px;--c:#1c8a4f">
        ${ic("smile", "#1c8a4f")}<span>${t.yes}</span>
      </button>
      <button type="button" class="big-btn tile" data-rate="0" style="min-height:210px;--c:#a32a22">
        ${ic("sad", "#a32a22")}<span>${t.no}</span>
      </button>
    </div>
  `;
}

/**
 * Vista de despedida automática tras finalizar la atención.
 */
export function renderDespedidaView(t) {
  return `
    <div class="center" style="display:flex;flex-direction:column;gap:1rem;align-items:center">
      <span class="ico" style="--c:#1c8a4f;width:110px;height:110px">
        <svg viewBox="0 0 24 24" style="width:62px;height:62px;stroke:#1c8a4f">${ICONS.ok}</svg>
      </span>
      <h1>${t.thanks}</h1>
      <p class="lead">${t.bye}</p>
    </div>
  `;
}
