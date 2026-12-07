/* ==========================================================================
   Rimay — Ilustraciones SVG vectoriales 100 % locales de documentos físicos
   Se muestran sincronizadas cuando la voz nombra cada requisito en las FAQs.
   ========================================================================== */

export const DOCUMENT_VISUALS = {
  dni: {
    id: "dni",
    etiquetaEs: "DNI físico vigente",
    etiquetaQvw: "DNI qillqa",
    svg: `<img src="/kiosco-static/assets/dni_rimay.jpg" alt="DNI físico vigente" class="doc-visual-img" />`,
  },
  recibo: {
    id: "recibo",
    etiquetaEs: "Recibo de agua o luz",
    etiquetaQvw: "Yaku icha luz recibo",
    svg: `<img src="/kiosco-static/assets/recibio_luz.png" alt="Recibo de agua o luz" class="doc-visual-img" />`,
  },
  cred: {
    id: "cred",
    etiquetaEs: "Carné CRED y vacunas",
    etiquetaQvw: "CRED / vacuna carnet",
    svg: `<img src="/kiosco-static/assets/CRED.png" alt="Carné CRED y vacunas" class="doc-visual-img" />`,
  },
  referencia: {
    id: "referencia",
    etiquetaEs: "Hoja de referencia",
    etiquetaQvw: "Hoja de referencia qillqa",
    svg: `
      <svg viewBox="0 0 180 116" width="160" height="104" aria-hidden="true">
        <rect x="28" y="6" width="124" height="104" rx="10" fill="#FFFFFF" stroke="#0F6B4A" stroke-width="3"/>
        <path d="M46 24h14M53 17v14" stroke="#0F6B4A" stroke-width="4" stroke-linecap="round"/>
        <text x="68" y="29" fill="#0F6B4A" font-size="11.5" font-weight="800" font-family="Segoe UI, sans-serif">REFERENCIA</text>
        <rect x="44" y="44" width="92" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="44" y="59" width="78" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <path d="M54 86h58m-10-9l12 9-12 9" fill="none" stroke="#0F6B4A" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    `,
  },
  receta: {
    id: "receta",
    etiquetaEs: "Receta médica sellada",
    etiquetaQvw: "Sellashqa receta",
    svg: `
      <svg viewBox="0 0 180 116" width="160" height="104" aria-hidden="true">
        <rect x="28" y="6" width="124" height="104" rx="10" fill="#FFFFFF" stroke="#0F6B4A" stroke-width="3"/>
        <text x="42" y="34" fill="#0F6B4A" font-size="20" font-weight="900" font-family="Segoe UI, sans-serif">Rx</text>
        <rect x="74" y="22" width="62" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="42" y="48" width="94" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="42" y="63" width="76" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <circle cx="122" cy="86" r="14" fill="#E6F4EE" stroke="#0F6B4A" stroke-width="2.5" stroke-dasharray="3 2"/>
        <path d="M116 86l4 4 8-8" fill="none" stroke="#0F6B4A" stroke-width="2.5" stroke-linecap="round"/>
      </svg>
    `,
  },
  orden: {
    id: "orden",
    etiquetaEs: "Orden médica de análisis",
    etiquetaQvw: "Orden médica",
    svg: `
      <svg viewBox="0 0 180 116" width="160" height="104" aria-hidden="true">
        <rect x="26" y="6" width="128" height="104" rx="10" fill="#FFFFFF" stroke="#0369A1" stroke-width="3"/>
        <text x="40" y="26" fill="#0369A1" font-size="11.5" font-weight="800" font-family="Segoe UI, sans-serif">ORDEN LABORATORIO</text>
        <rect x="44" y="42" width="64" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="44" y="58" width="54" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="44" y="74" width="60" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="122" y="42" width="16" height="46" rx="8" fill="#E0F2FE" stroke="#0369A1" stroke-width="2.5"/>
        <rect x="120" y="38" width="20" height="8" rx="3" fill="#0369A1"/>
      </svg>
    `,
  },
  solicitud: {
    id: "solicitud",
    etiquetaEs: "Solicitud según modelo",
    etiquetaQvw: "Solicitud qillqa",
    svg: `
      <svg viewBox="0 0 180 116" width="160" height="104" aria-hidden="true">
        <rect x="28" y="6" width="124" height="104" rx="10" fill="#FFFFFF" stroke="#0F6B4A" stroke-width="3"/>
        <rect x="28" y="6" width="124" height="22" rx="8" fill="#0F6B4A"/>
        <text x="48" y="21" fill="#FFFFFF" font-size="11.5" font-weight="800" font-family="Segoe UI, sans-serif">SOLICITUD</text>
        <rect x="44" y="40" width="92" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="44" y="55" width="92" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <rect x="44" y="70" width="66" height="8" rx="4" fill="#64748B" opacity="0.45"/>
        <path d="M96 92c8-8 14 2 22-4" fill="none" stroke="#0F172A" stroke-width="2.5" stroke-linecap="round"/>
      </svg>
    `,
  },
  boleta: {
    id: "boleta",
    etiquetaEs: "Boleta de pago / depósito",
    etiquetaQvw: "Boleta de pago",
    svg: `
      <svg viewBox="0 0 180 116" width="160" height="104" aria-hidden="true">
        <rect x="24" y="10" width="132" height="96" rx="10" fill="#FFFBEB" stroke="#B45309" stroke-width="3"/>
        <text x="38" y="34" fill="#B45309" font-size="12" font-weight="800" font-family="Segoe UI, sans-serif">BOLETA DE PAGO</text>
        <circle cx="56" cy="68" r="16" fill="#FDE68A" stroke="#B45309" stroke-width="2.5"/>
        <text x="46" y="73" fill="#78350F" font-size="13" font-weight="900" font-family="Segoe UI, sans-serif">S/.</text>
        <rect x="84" y="56" width="56" height="8" rx="4" fill="#B45309" opacity="0.55"/>
        <rect x="84" y="72" width="42" height="8" rx="4" fill="#B45309" opacity="0.4"/>
      </svg>
    `,
  },
  ticket: {
    id: "ticket",
    etiquetaEs: "Ticket de turno",
    etiquetaQvw: "Turno ticket",
    svg: `
      <svg viewBox="0 0 180 116" width="160" height="104" aria-hidden="true">
        <rect x="30" y="12" width="120" height="92" rx="10" fill="#ECFDF5" stroke="#0F6B4A" stroke-width="3"/>
        <text x="52" y="36" fill="#0F6B4A" font-size="12" font-weight="800" font-family="Segoe UI, sans-serif">TICKET TURNO</text>
        <text x="64" y="76" fill="#0F172A" font-size="28" font-weight="900" font-family="Segoe UI, sans-serif">A-12</text>
      </svg>
    `,
  },
};

/**
 * Detecta qué documento visual ilustra mejor un paso concreto según su texto.
 */
export function detectarDocumentoParaPaso(paso) {
  const txt = `${paso?.titulo || ""} ${paso?.detalle || ""}`.toLowerCase();
  if (txt.includes("cred") || txt.includes("vacuna")) return DOCUMENT_VISUALS.cred;
  if (txt.includes("referencia")) return DOCUMENT_VISUALS.referencia;
  if (txt.includes("recibo") || txt.includes("agua") || txt.includes("luz"))
    return DOCUMENT_VISUALS.recibo;
  if (txt.includes("receta")) return DOCUMENT_VISUALS.receta;
  if (txt.includes("orden médica") || txt.includes("orden medica")) return DOCUMENT_VISUALS.orden;
  if (txt.includes("boleta") || txt.includes("s/.") || txt.includes("pago"))
    return DOCUMENT_VISUALS.boleta;
  if (txt.includes("solicitud")) return DOCUMENT_VISUALS.solicitud;
  if (txt.includes("ticket")) return DOCUMENT_VISUALS.ticket;
  if (txt.includes("dni")) return DOCUMENT_VISUALS.dni;
  return null;
}

/**
 * Extrae el arreglo de documentos visuales asociados a cada índice de paso (0..N-1).
 */
export function mapearDocumentosPorPasos(pasos) {
  return (pasos || []).map((p) => detectarDocumentoParaPaso(p));
}
