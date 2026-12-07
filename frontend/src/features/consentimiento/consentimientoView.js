import { sv } from "../../shared/icons.js";

/**
 * Vista de consentimiento informado para uso de voz (Ley N° 29733).
 */
export function renderConsentimientoView(t) {
  return `
    <div class="step" style="--c:#1366b3">
      <div class="kick"><span class="num">1</span>${t.consentT}</div>
      <p>${t.consentP}</p>
    </div>
    <div class="grid2 keep">
      <button type="button" class="cta" data-consent="true">${sv("mic")}<span>${t.consentYes}</span></button>
      <button type="button" class="cta ghost" data-consent="false">${sv("doc")}<span>${t.consentNo}</span></button>
    </div>
  `;
}
