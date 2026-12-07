const modalEl = document.getElementById("modal");
const modalBoxEl = document.getElementById("modalBox");

export function abrirModal(html) {
  modalBoxEl.innerHTML = html;
  modalEl.classList.remove("hidden");
}

export function cerrarModal() {
  modalEl.classList.add("hidden");
}

export function estaModalAbierto() {
  return !modalEl.classList.contains("hidden");
}

export function mostrarCargando(titulo) {
  abrirModal(`<div class="busy-spinner"></div><h2>${titulo}</h2>`);
}
