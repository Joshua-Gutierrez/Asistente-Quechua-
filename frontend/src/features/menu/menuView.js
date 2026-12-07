import { TOPICS, TOPIC_COLORS, TOPIC_ICONS, ic } from "../../shared/icons.js";

/**
 * Menú principal con las 5 categorías de orientación y botón de voz.
 */
export function renderMenuView(t) {
  return `
    <div>
      <h1>${t.homeT}</h1>
      <p class="lead">${t.homeL}</p>
    </div>
    <div class="grid2">
      ${TOPICS.map(
        (k) => `
        <button type="button" class="big-btn tile" style="--c:${TOPIC_COLORS[k]}" data-topic="${k}">
          ${ic(TOPIC_ICONS[k], TOPIC_COLORS[k])}
          <span>${t.t[k]}</span>
        </button>`
      ).join("")}
      <button type="button" class="big-btn tile voice" data-open-voice>
        ${ic("mic")}
        <span>${t.voice}<small>${t.voiceSub}</small></span>
      </button>
    </div>
  `;
}
