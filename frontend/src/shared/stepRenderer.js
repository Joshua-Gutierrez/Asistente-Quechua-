export function escaparHtml(str) {
  return (str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

export function resaltarDatosClaveEnDetalle(textoSeguro) {
  const claves = [
    "Admisión",
    "Trámite Documentario",
    "Caja",
    "Triaje",
    "Farmacia",
    "Laboratorio",
    "DNI físico",
    "DNI",
    "SIS",
    "CRED",
    "primer piso",
    "07:00 a. m.",
    "01:00 p. m.",
  ];
  let salida = escaparHtml(textoSeguro);
  claves.forEach((termino) => {
    const reg = new RegExp(`\\b(${termino.replace(/\./g, "\\.")})\\b`, "gi");
    salida = salida.replace(reg, "<span class='data-chip'>$1</span>");
  });
  return salida;
}

export function convertirTextoBackendAPasos(textoCrudo, idioma) {
  const limpio = (textoCrudo || "")
    .replace(/^\[PENDIENTE DE VALIDACIÓN NATIVA\]\s*/i, "")
    .trim();

  if (!limpio) return [];

  let bloques = limpio.split(/\s*\d+\)\s*/).filter((b) => b.trim().length > 3);
  if (bloques.length > 1 && limpio.indexOf("1)") > 8) {
    bloques = bloques.slice(1);
  }
  if (bloques.length <= 1) {
    bloques = limpio
      .split(/(?<=[.;])\s+/)
      .map((s) => s.trim())
      .filter((s) => s.length > 3);
  }

  return bloques.slice(0, 4).map((oracion, idx) => ({
    titulo: idioma === "qvw" ? `Pacha ${idx + 1}` : `Paso ${idx + 1}`,
    detalle: resaltarDatosClaveEnDetalle(oracion),
  }));
}

export function pintarTarjetasDePasos(contenedorOl, listaPasos) {
  contenedorOl.innerHTML = "";
  listaPasos.slice(0, 4).forEach((paso, index) => {
    const li = document.createElement("li");
    li.className = "step-card-item";
    li.innerHTML = `
      <span class="step-number-badge" aria-hidden="true">${index + 1}</span>
      <div class="step-card-body">
        <h3 class="step-card-title">${paso.titulo}</h3>
        <p class="step-card-detail">${paso.detalle}</p>
      </div>
    `;
    contenedorOl.appendChild(li);
  });
}
