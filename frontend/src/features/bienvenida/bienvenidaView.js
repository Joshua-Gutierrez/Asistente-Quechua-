import { ic } from "../../shared/icons.js";

/**
 * Pantalla de bienvenida bilingüe (Español / Quechua Wanka).
 */
export function renderBienvenidaView() {
  return `
    <div class="hero">
      <svg viewBox="0 0 360 150" aria-hidden="true">
        <ellipse cx="180" cy="136" rx="160" ry="10" fill="#1366b3" opacity=".12"/>
        <rect x="95" y="38" width="170" height="96" rx="10" fill="#fff" stroke="#1366b3" stroke-width="3"/>
        <rect x="95" y="38" width="170" height="22" rx="10" fill="#1366b3"/>
        <rect x="159" y="86" width="42" height="48" rx="5" fill="#0a3d6b"/>
        <rect x="113" y="74" width="30" height="26" rx="4" fill="#dcecfb" stroke="#1366b3" stroke-width="2"/>
        <rect x="217" y="74" width="30" height="26" rx="4" fill="#dcecfb" stroke="#1366b3" stroke-width="2"/>
        <circle cx="180" cy="22" r="20" fill="#fff" stroke="#1366b3" stroke-width="3"/>
        <path d="M177 11h6v8h8v6h-8v8h-6v-8h-8v-6h8z" fill="#d12f2f"/>
        <path d="M40 134c0-18 12-26 22-26s22 8 22 26M296 134c0-18 12-26 22-26s22 8 22 26" fill="#0f8f80" opacity=".85"/>
        <circle cx="62" cy="96" r="11" fill="#0f8f80"/>
        <circle cx="318" cy="96" r="11" fill="#a32a22"/>
      </svg>
    </div>
    <div class="center">
      <h1>¡Bienvenido! / ¡Allinllachu!</h1>
      <p class="lead" style="margin-top:.35rem">Toca tu idioma · Rimayniykita akllay</p>
    </div>
    <div class="grid2 keep">
      <button type="button" class="big-btn lang" style="--c:#1366b3" data-start-lang="es">
        ${ic("chat", "#1366b3")}
        <span>Español<small>Atención en castellano</small></span>
      </button>
      <button type="button" class="big-btn lang" style="--c:#a32a22" data-start-lang="qvw">
        ${ic("weave", "#a32a22")}
        <span>Quechua Wanka<small>Wanka simichaw yanapay</small></span>
      </button>
    </div>
  `;
}
