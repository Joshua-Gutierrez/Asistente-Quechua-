import {
  consultarTactilApi,
  finalizarSesionApi,
  iniciarSesionApi,
  obtenerFaqsCategoriaApi,
  registrarConsentimientoApi,
  sintetizarAudioApi,
} from "./core/api.js";
import { activarPantallaCompleta, configurarModoKiosco } from "./core/kioskLock.js";
import { resetearEstadoSesion, state } from "./core/state.js";
import { PASOS_ESTRUCTURADOS_FAQ } from "./data/faqsSteps.js";
import { UI_COPY } from "./data/i18n.js";
import { renderBienvenidaView } from "./features/bienvenida/bienvenidaView.js";
import { renderConsentimientoView } from "./features/consentimiento/consentimientoView.js";
import { renderDespedidaView, renderEncuestaView } from "./features/encuesta/encuestaView.js";
import { renderMenuView } from "./features/menu/menuView.js";
import { renderRespuestaView } from "./features/respuesta/respuestaView.js";
import { renderTemasView } from "./features/temas/temasView.js";
import { alternarMicrofono, detenerGrabacionSiActiva } from "./features/voz/voiceRecorder.js";
import { renderVozView } from "./features/voz/vozView.js";
import { b64ABlobUrl, limpiarBlobsAudio, tocarUrlEnReproductor } from "./shared/audioPlayer.js";
import { sv } from "./shared/icons.js";
import { abrirModal, cerrarModal, estaModalAbierto, mostrarCargando } from "./shared/modal.js";
import { convertirTextoBackendAPasos, resaltarDatosClaveEnDetalle } from "./shared/stepRenderer.js";

const dom = {
  views: {
    start: document.getElementById("viewStart"),
    home: document.getElementById("viewHome"),
    consent: document.getElementById("viewConsent"),
    voice: document.getElementById("viewVoice"),
    topic: document.getElementById("viewTopic"),
    answer: document.getElementById("viewAnswer"),
    rate: document.getElementById("viewRate"),
    thanks: document.getElementById("viewThanks"),
  },
  stage: document.getElementById("stage"),
  nav: document.getElementById("nav"),
  nBack: document.getElementById("nBack"),
  nHome: document.getElementById("nHome"),
  nHelp: document.getElementById("nHelp"),
  bLang: document.getElementById("bLang"),
  bBig: document.getElementById("bBig"),
  btnAdminUnlock: document.getElementById("btnAdminUnlock"),
  audioEl: document.getElementById("kioskAudioEl"),
};

const navState = {
  screen: "start",
  history: [],
  topic: "citas",
  topicFaqs: [],
  topicPage: 0,
  steps: [],
  stepIdx: 0,
  origenRespuesta: "faq_oficial",
  voiceHint: null,
  idleTimer: null,
  countdownTimer: null,
};

const L = () => UI_COPY[state.idioma] || UI_COPY.es;

function reiniciarInactividadLocal() {
  clearTimeout(navState.idleTimer);
  clearInterval(navState.countdownTimer);
  if (navState.screen === "start" || navState.screen === "thanks") return;

  navState.idleTimer = setTimeout(() => {
    if (estaModalAbierto() || !dom.audioEl.paused) {
      reiniciarInactividadLocal();
      return;
    }
    let segs = 15;
    const t = L();
    const pintar = () =>
      abrirModal(`<h1>${t.idle}</h1><p class="lead">${segs} s</p><button type="button" class="cta" data-idle-stay>${t.idleB}</button>`);
    pintar();
    navState.countdownTimer = setInterval(() => {
      segs -= 1;
      if (segs <= 0) {
        clearInterval(navState.countdownTimer);
        cerrarModal();
        finalizarYReiniciar(null, true);
      } else {
        pintar();
      }
    }, 1000);
  }, 45000);
}

function render() {
  const t = L();
  Object.entries(dom.views).forEach(([key, el]) => {
    el.classList.toggle("active", key === navState.screen);
  });

  if (navState.screen === "start") {
    dom.views.start.innerHTML = renderBienvenidaView();
  } else if (navState.screen === "home") {
    dom.views.home.innerHTML = renderMenuView(t);
  } else if (navState.screen === "consent") {
    dom.views.consent.innerHTML = renderConsentimientoView(t);
  } else if (navState.screen === "voice") {
    dom.views.voice.innerHTML = renderVozView(t, state.isRecording, state.idioma, navState.voiceHint);
  } else if (navState.screen === "topic") {
    dom.views.topic.innerHTML = renderTemasView(t, navState.topic, navState.topicFaqs, navState.topicPage);
  } else if (navState.screen === "answer") {
    dom.views.answer.innerHTML = renderRespuestaView({
      t,
      idioma: state.idioma,
      topic: navState.topic,
      steps: navState.steps,
      stepIdx: navState.stepIdx,
      origenRespuesta: navState.origenRespuesta,
      ultimoTextoRespuesta: state.ultimoTextoRespuesta,
      velocidadAudio: state.velocidadAudio,
      isRecording: state.isRecording,
    });
  } else if (navState.screen === "rate") {
    dom.views.rate.innerHTML = renderEncuestaView(t);
  } else if (navState.screen === "thanks") {
    dom.views.thanks.innerHTML = renderDespedidaView(t);
  }

  const showNav = navState.screen !== "start" && navState.screen !== "thanks";
  dom.nav.classList.toggle("hidden", !showNav);
  dom.nBack.innerHTML = `${sv("back")}<span>${t.back}</span>`;
  dom.nHome.innerHTML = `${sv("home")}<span>${t.home}</span>`;
  dom.nHelp.innerHTML = `${sv("user")}<span>${t.help}</span>`;
  dom.nBack.disabled = navState.screen === "home";
  dom.bLang.textContent = state.idioma === "es" ? "ES · QV" : "QV · ES";
  dom.stage.scrollTop = 0;

  reiniciarInactividadLocal();
}

function go(screen, push = true) {
  if (push && navState.screen !== screen) {
    navState.history.push(navState.screen);
  }
  navState.screen = screen;
  render();
}

function back() {
  detenerGrabacionSiActiva();
  dom.audioEl.pause();
  const prev = navState.history.pop();
  if (prev) go(prev, false);
}

// ==================== FLUJO DE CONSULTAS Y AUDIO ====================
async function iniciarSesionConIdioma(idioma) {
  activarPantallaCompleta();
  state.idioma = idioma;
  mostrarCargando(L().loadingData);
  try {
    const data = await iniciarSesionApi(idioma);
    state.codigoSesion = data.codigo_sesion;
    state.consentimientoRegistrado = false;
    state.consentimientoVoz = false;
    cerrarModal();
    navState.history = [];
    go("home", false);
  } catch (err) {
    abrirModal(`<h2>Error de conexión</h2><p class="lead">${err.message}</p><button type="button" class="cta" data-close-modal>OK</button>`);
  }
}

async function abrirCategoria(categoria) {
  mostrarCargando(L().loadingData);
  try {
    navState.topic = categoria;
    navState.topicPage = 0;
    navState.topicFaqs = await obtenerFaqsCategoriaApi(state.idioma, categoria);
    cerrarModal();
    go("topic");
  } catch (_) {
    cerrarModal();
    abrirModal(`<h1>${L().helpT}</h1><p class="lead">${L().helpP}</p><button type="button" class="cta" data-close-modal>${L().ok}</button>`);
  }
}

async function seleccionarFaq(codigo, titulo) {
  mostrarCargando(L().loadingData);
  try {
    const data = await consultarTactilApi(state.codigoSesion, state.idioma, titulo, codigo);
    cerrarModal();
    mostrarRespuestaEnPantalla(data);
  } catch (_) {
    cerrarModal();
    abrirModal(`<h1>${L().helpT}</h1><p class="lead">${L().helpP}</p><button type="button" class="cta" data-close-modal>${L().ok}</button>`);
  }
}

async function hablarPasoActual() {
  const texto =
    navState.origenRespuesta === "documento_tupa"
      ? state.ultimoTextoRespuesta
      : (() => {
          const p = navState.steps[navState.stepIdx];
          if (!p) return state.ultimoTextoRespuesta;
          return `${p.titulo}. ${p.detalle.replace(/<[^>]+>/g, "")}`;
        })();

  if (!texto) return;
  try {
    const blob = await sintetizarAudioApi({
      idioma: state.idioma,
      velocidad: state.velocidadAudio,
      faqCodigo: null,
      interaccionId: null,
      textoLibre: texto,
    });
    if (!blob) return;
    limpiarBlobsAudio(dom.audioEl);
    const url = URL.createObjectURL(blob);
    state.blobAudioCache[state.velocidadAudio] = url;
    tocarUrlEnReproductor(dom.audioEl, url);
  } catch (_) {}
}

function mostrarRespuestaEnPantalla(data) {
  limpiarBlobsAudio(dom.audioEl);

  if (data.resultado === "derivada" || data.requirio_facilitador) {
    const t = L();
    const esClinica = data.categoria_detectada === "fuera_alcance_clinico";
    abrirModal(`
      <h1>${esClinica ? t.clinicT : t.helpT}</h1>
      <p class="lead">${esClinica ? t.clinicP : t.helpP}</p>
      <button type="button" class="cta" data-close-modal>${t.ok}</button>
    `);
    return;
  }

  if (data.resultado === "baja_confianza") {
    navState.voiceHint = L().vRetry;
    go("voice");
    return;
  }

  state.ultimoFaqCodigo = data.faq_codigo || null;
  state.ultimoInteraccionId = data.interaccion_id || null;
  state.ultimoTextoRespuesta = data.respuesta || "";
  state.velocidadAudio = document.documentElement.classList.contains("big") ? "lenta" : "normal";
  navState.topic = data.categoria_detectada || navState.topic || "citas";
  navState.origenRespuesta = data.origen_respuesta || "faq_oficial";
  navState.stepIdx = 0;

  if (navState.origenRespuesta !== "documento_tupa") {
    const pasosBackend =
      Array.isArray(data.pasos_estructurados) && data.pasos_estructurados.length > 0
        ? data.pasos_estructurados.slice(0, 4).map((p) => ({
            titulo: p.titulo,
            detalle: resaltarDatosClaveEnDetalle(p.detalle),
          }))
        : null;
    const pasosCurados = state.ultimoFaqCodigo
      ? PASOS_ESTRUCTURADOS_FAQ[state.ultimoFaqCodigo]?.[state.idioma]
      : null;

    navState.steps =
      pasosBackend ||
      pasosCurados ||
      convertirTextoBackendAPasos(state.ultimoTextoRespuesta, state.idioma);
  } else {
    navState.steps = [];
  }

  go("answer");
  if (data.audio_wav_base64 && navState.origenRespuesta === "documento_tupa") {
    state.blobAudioCache[state.velocidadAudio] = b64ABlobUrl(data.audio_wav_base64);
    tocarUrlEnReproductor(dom.audioEl, state.blobAudioCache[state.velocidadAudio]);
  } else {
    hablarPasoActual();
  }
}

async function dispararMicrofono() {
  await alternarMicrofono({
    audioEl: dom.audioEl,
    onNeedConsent: () => go("consent"),
    onRender: render,
    onLoading: () => mostrarCargando(L().loadingVoz),
    onSuccess: (data) => {
      cerrarModal();
      mostrarRespuestaEnPantalla(data);
    },
    onError: () => {
      cerrarModal();
      navState.voiceHint = L().vRetry;
      go("voice");
    },
    onFallbackHome: () => go("home"),
  });
}

async function finalizarYReiniciar(bitUtilidad, silencioso = false) {
  clearTimeout(navState.idleTimer);
  clearInterval(navState.countdownTimer);
  detenerGrabacionSiActiva();
  limpiarBlobsAudio(dom.audioEl);

  const cod = state.codigoSesion;
  resetearEstadoSesion();
  if (cod) {
    finalizarSesionApi(cod, bitUtilidad).catch(() => {});
  }

  navState.history = [];
  navState.voiceHint = null;
  if (silencioso) {
    go("start", false);
    return;
  }
  go("thanks", false);
  setTimeout(() => {
    if (navState.screen === "thanks") go("start", false);
  }, 3500);
}

// ==================== EVENTOS GLOBALES ====================
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  reiniciarInactividadLocal();

  if (b.dataset.startLang) {
    await iniciarSesionConIdioma(b.dataset.startLang);
  } else if (b.dataset.topic) {
    await abrirCategoria(b.dataset.topic);
  } else if (b.dataset.topicPage !== undefined) {
    navState.topicPage = Number(b.dataset.topicPage);
    render();
  } else if (b.dataset.faqCode) {
    const titulo = b.querySelector("span:not(.ico)")?.textContent?.trim() || b.dataset.faqCode;
    await seleccionarFaq(b.dataset.faqCode, titulo);
  } else if (b.hasAttribute("data-open-voice")) {
    navState.voiceHint = null;
    if (!state.consentimientoRegistrado) go("consent");
    else if (state.consentimientoVoz) go("voice");
    else go("consent");
  } else if (b.dataset.consent !== undefined) {
    const acepta = b.dataset.consent === "true";
    mostrarCargando(L().loadingData);
    try {
      await registrarConsentimientoApi(state.codigoSesion, state.idioma, acepta);
      state.consentimientoRegistrado = true;
      state.consentimientoVoz = acepta;
      cerrarModal();
      go(acepta ? "voice" : "home", false);
    } catch (_) {
      cerrarModal();
    }
  } else if (b.id === "btnMicRing") {
    await dispararMicrofono();
  } else if (b.hasAttribute("data-go-home")) {
    detenerGrabacionSiActiva();
    go("home");
  } else if (b.dataset.act) {
    const act = b.dataset.act;
    if (act === "next" && navState.stepIdx < navState.steps.length - 1) {
      navState.stepIdx += 1;
      render();
      hablarPasoActual();
    } else if (act === "prev" && navState.stepIdx > 0) {
      navState.stepIdx -= 1;
      render();
      hablarPasoActual();
    } else if (act === "listen") {
      hablarPasoActual();
    } else if (act === "slow") {
      state.velocidadAudio = state.velocidadAudio === "lenta" ? "normal" : "lenta";
      render();
      hablarPasoActual();
    } else if (act === "mic-inline") {
      await dispararMicrofono();
    } else if (act === "finish") {
      dom.audioEl.pause();
      go("rate");
    }
  } else if (b.dataset.rate !== undefined) {
    await finalizarYReiniciar(Number(b.dataset.rate), false);
  } else if (b.id === "nBack") {
    back();
  } else if (b.id === "nHome") {
    detenerGrabacionSiActiva();
    dom.audioEl.pause();
    navState.history = [];
    go("home", false);
  } else if (b.id === "nHelp") {
    abrirModal(`<h1>${L().helpT}</h1><p class="lead">${L().helpP}</p><button type="button" class="cta" data-close-modal>${L().ok}</button>`);
  } else if (b.id === "bLang") {
    state.idioma = state.idioma === "es" ? "qvw" : "es";
    if (navState.screen === "topic") {
      navState.topicFaqs = await obtenerFaqsCategoriaApi(state.idioma, navState.topic).catch(() => navState.topicFaqs);
    } else if (navState.screen === "answer" && state.ultimoFaqCodigo) {
      const nuevosPasos = PASOS_ESTRUCTURADOS_FAQ[state.ultimoFaqCodigo]?.[state.idioma];
      if (nuevosPasos) navState.steps = nuevosPasos;
    }
    render();
    if (navState.screen === "answer") hablarPasoActual();
  } else if (b.id === "bBig") {
    const on = document.documentElement.classList.toggle("big");
    b.setAttribute("aria-pressed", String(on));
  } else if (b.hasAttribute("data-close-modal") || b.hasAttribute("data-idle-stay")) {
    clearInterval(navState.countdownTimer);
    cerrarModal();
  }
});

configurarModoKiosco(
  dom.btnAdminUnlock,
  () => finalizarYReiniciar(null, true),
  estaModalAbierto,
  dom.audioEl
);
render();
