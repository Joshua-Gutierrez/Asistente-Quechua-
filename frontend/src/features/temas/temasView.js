import { TOPIC_COLORS, TOPIC_ICONS, ic } from "../../shared/icons.js";

/**
 * Vista de preguntas frecuentes paginadas (máximo 3 por pantalla).
 */
export function renderTemasView(t, topic, faqs, page) {
  const color = TOPIC_COLORS[topic] || "#1366b3";
  const icono = TOPIC_ICONS[topic] || "doc";
  const porPagina = 3;
  const inicio = page * porPagina;
  const visibles = faqs.slice(inicio, inicio + porPagina);
  const hayMas = faqs.length > inicio + porPagina;

  return `
    <div>
      <h1>${t.t[topic]}</h1>
      <p class="lead">${t.qT}</p>
    </div>
    <div class="list">
      ${visibles
        .map(
          (f) => `
        <button type="button" class="big-btn" data-faq-code="${f.codigo}" style="--c:${color}">
          ${ic(icono, color)}
          <span>${f.titulo.replace("(Pendiente de validación nativa)", "").trim()}</span>
        </button>`
        )
        .join("")}
      ${
        hayMas
          ? `<button type="button" class="cta ghost" data-topic-page="${page + 1}">${t.moreTopics}</button>`
          : page > 0
          ? `<button type="button" class="cta ghost" data-topic-page="${page - 1}">${t.prevTopics}</button>`
          : ""
      }
    </div>
  `;
}
