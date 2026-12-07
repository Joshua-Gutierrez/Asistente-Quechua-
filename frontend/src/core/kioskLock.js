import { state } from "./state.js";

const INACTIVITY_LIMIT_MS = 180000;
let inactivityTimer = null;
let adminTouches = 0;
let adminTimer = null;

export function activarPantallaCompleta() {
  if (!state.bloqueoKiosco) return;
  const root = document.documentElement;
  if (!document.fullscreenElement && root.requestFullscreen) {
    root.requestFullscreen().catch(() => {});
  }
}

export function limpiarInactividad() {
  clearTimeout(inactivityTimer);
  inactivityTimer = null;
}

export function reiniciarInactividad(onTimeout, isBusyFn, audioEl) {
  if (!state.codigoSesion) return;
  clearTimeout(inactivityTimer);
  inactivityTimer = setTimeout(() => {
    if (isBusyFn() || (audioEl && !audioEl.paused)) {
      reiniciarInactividad(onTimeout, isBusyFn, audioEl);
      return;
    }
    onTimeout();
  }, INACTIVITY_LIMIT_MS);
}

export function configurarModoKiosco(btnAdminUnlock, onTimeout, isBusyFn, audioEl) {
  document.addEventListener("contextmenu", (e) => e.preventDefault());

  document.addEventListener("keydown", (e) => {
    if (!state.bloqueoKiosco) return;
    const k = e.key.toLowerCase();
    if (
      e.key === "F12" ||
      (e.ctrlKey && !e.shiftKey && ["u", "s", "p", "r", "w", "n", "t"].includes(k)) ||
      (e.altKey && (e.key === "ArrowLeft" || e.key === "ArrowRight"))
    ) {
      e.preventDefault();
    }
  });

  window.history.pushState(null, "", window.location.href);
  window.addEventListener("popstate", () => {
    window.history.pushState(null, "", window.location.href);
  });

  document.addEventListener("click", () => reiniciarInactividad(onTimeout, isBusyFn, audioEl));

  btnAdminUnlock.addEventListener("click", () => {
    adminTouches += 1;
    clearTimeout(adminTimer);
    adminTimer = setTimeout(() => {
      adminTouches = 0;
    }, 2200);

    if (adminTouches >= 5) {
      adminTouches = 0;
      const pin = window.prompt("PIN Administrador C.S. Chilca (2026):");
      if (pin === "2026") {
        state.bloqueoKiosco = !state.bloqueoKiosco;
        if (!state.bloqueoKiosco && document.fullscreenElement) {
          document.exitFullscreen().catch(() => {});
        }
      }
    }
  });
}
