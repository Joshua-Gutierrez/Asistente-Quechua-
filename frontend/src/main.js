import {
  consultarTactilApi,
  consultarVozApi,
  finalizarSesionApi,
  iniciarSesionApi,
  obtenerFaqsCategoriaApi,
  registrarConsentimientoApi,
  sintetizarAudioApi,
} from "./core/api.js";
import { activarPantallaCompleta, configurarModoKiosco } from "./core/kioskLock.js";
import { resetearEstadoSesion, state } from "./core/state.js";
import { detectarDocumentoParaPaso } from "./data/documentVisuals.js";
import { PASOS_ESTRUCTURADOS_FAQ } from "./data/faqsSteps.js";
import { UI_COPY } from "./data/i18n.js";
import { b64ABlobUrl, limpiarBlobsAudio, tocarUrlEnReproductor } from "./modules/audioPlayer.js";
import { convertirTextoBackendAPasos, resaltarDatosClaveEnDetalle } from "./modules/stepRenderer.js";

const ICONS = {
  cal: '<path d="M4 7h16v13H4zM4 11h16M8 4v4M16 4v4M9 16l2 2 4-4"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  pin: '<path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  doc: '<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h4"/>',
  shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
  home: '<path d="M4 11l8-7 8 7M6 10v10h12V10"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
  sound: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M17 9a4 4 0 0 1 0 6"/>',
  next: '<path d="M9 5l7 7-7 7"/>',
  ok: '<path d="M5 12l5 5 9-10"/>',
  chat: '<path d="M4 6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-7l-5 4v-4H6a2 2 0 0 1-2-2z"/><path d="M8 9h8M8 13h5"/>',
  weave: '<path d="M12 3l4 4-4 4-4-4zM12 13l4 4-4 4-4-4zM3 12l4-4 4 4-4 4zM13 12l4-4 4 4-4 4z"/>',
  smile: '<circle cx="12" cy="12" r="9"/><path d="M8 14.5c1 1.5 2.3 2.2 4 2.2s3-.7 4-2.2M9 9.5v.5M15 9.5v.5"/>',
  sad: '<circle cx="12" cy="12" r="9"/><path d="M8 16.5c1-1.5 2.3-2.2 4-2.2s3 .7 4 2.2M9 9.5v.5M15 9.5v.5"/>',
};

const TOPIC_COLORS = {
  citas: "#1366b3",
  horarios: "#0f8f80",
  ubicaciones: "#d1631a",
  documentos: "#6a4fc7",
  sis: "#1c8a4f",
  tupa_general: "#1366b3",
};

const TOPIC_ICONS = {
  citas: "cal",
  horarios: "clock",
  ubicaciones: "pin",
  documentos: "doc",
  sis: "shield",
};

const TOPICS = ["citas", "horarios", "ubicaciones", "documentos", "sis"];

const sv = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
const ic = (name, color = "") =>
  `<span class="ico"${color ? ` style="--c:${color}"` : ""}>${sv(name)}</span>`;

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
  modal: document.getElementById("modal"),
  modalBox: document.getElementById("modalBox"),
};

// Estado local de navegación y pasos de la vista actual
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

function abrirModal(html) {
  dom.modalBox.innerHTML = html;
  dom.modal.classList.remove("hidden");
}

function cerrarModal() {
  clearInterval(navState.countdownTimer);
  dom.modal.classList.add("hidden");
}

function mostrarCargando(titulo) {
  abrirModal(`<div class="busy-spinner"></div><h2>${titulo}</h2>`);
}

function reiniciarInactividadLocal() {
  clearTimeout(navState.idleTimer);
  clearInterval(navState.countdownTimer);
  if (navState.screen === "start" || navState.screen === "thanks") return;

  navState.idleTimer = setTimeout(() => {
    if (!dom.modal.classList.contains("hidden") || !dom.audioEl.paused) {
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
        cerrarModal();
        finalizarYReiniciar(null, true);
      } else {
        pintar();
      }
    }, 1000);
  }, 45000);
}

// ==================== RENDERIZADO DE PANTALLAS ====================
function render() {
  const t = L();
  Object.entries(dom.views).forEach(([key, el]) => {
    el.classList.toggle("active", key === navState.screen);
  });

  if (navState.screen === "start") {
    dom.views.start.innerHTML = `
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
  } else if (navState.screen === "home") {
    dom.views.home.innerHTML = `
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
  } else if (navState.screen === "consent") {
    dom.views.consent.innerHTML = `
      <div class="step" style="--c:#1366b3">
        <div class="kick"><span class="num">1</span>${t.consentT}</div>
        <p>${t.consentP}</p>
      </div>
      <div class="grid2 keep">
        <button type="button" class="cta" data-consent="true">${sv("mic")}<span>${t.consentYes}</span></button>
        <button type="button" class="cta ghost" data-consent="false">${sv("doc")}<span>${t.consentNo}</span></button>
      </div>
    `;
  } else if (navState.screen === "voice") {
    const recClass = state.isRecording ? "is-listening" : "";
    const msgGuia = navState.voiceHint || t.vP;
    dom.views.voice.innerHTML = `
      <button type="button" class="ring ${recClass}" id="btnMicRing" aria-label="${t.vT}">
        ${sv("mic")}
      </button>
      <div class="center">
        <h1>${state.isRecording ? (state.idioma === "qvw" ? "Uyariykushayki..." : "Escuchando...") : t.vT}</h1>
        <p class="lead" style="margin-top:.4rem">${msgGuia}</p>
      </div>
      <button type="button" class="cta ghost" data-go-home>${t.cancel}</button>
    `;
  } else if (navState.screen === "topic") {
    const color = TOPIC_COLORS[navState.topic] || "#1366b3";
    const icono = TOPIC_ICONS[navState.topic] || "doc";
    const porPagina = 3;
    const inicio = navState.topicPage * porPagina;
    const visibles = navState.topicFaqs.slice(inicio, inicio + porPagina);
    const hayMas = navState.topicFaqs.length > inicio + porPagina;

    dom.views.topic.innerHTML = `
      <div>
        <h1>${t.t[navState.topic]}</h1>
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
            ? `<button type="button" class="cta ghost" data-topic-page="${navState.topicPage + 1}">${t.moreTopics}</button>`
            : navState.topicPage > 0
            ? `<button type="button" class="cta ghost" data-topic-page="${navState.topicPage - 1}">${t.prevTopics}</button>`
            : ""
        }
      </div>
    `;
  } else if (navState.screen === "answer") {
    const color = TOPIC_COLORS[navState.topic] || "#1366b3";
    if (navState.origenRespuesta === "documento_tupa") {
      dom.views.answer.innerHTML = `
        <div class="tupa-box">
          <span class="doc-visual-kicker">${t.tupaBadge}</span>
          <div class="tupa-text">${state.ultimoTextoRespuesta}</div>
        </div>
        <div class="row-3">
          <button type="button" class="cta ghost" data-act="listen">${sv("sound")}<span>${t.listen}</span></button>
          <button type="button" class="cta ghost" data-act="slow" aria-pressed="${state.velocidadAudio === "lenta"}">
            <span>${state.velocidadAudio === "lenta" ? t.normalSpeed : t.slow}</span>
          </button>
          <button type="button" class="cta ${state.isRecording ? "is-listening" : ""}" data-act="mic-inline">
            ${sv("mic")}<span>${state.isRecording ? t.micInlineStop : t.micInline}</span>
          </button>
        </div>
        <button type="button" class="cta" data-act="finish">${sv("ok")}<span>${t.done}</span></button>
      `;
    } else {
      const n = navState.steps.length;
      const pasoActual = navState.steps[navState.stepIdx] || { titulo: "", detalle: "" };
      const docVisual = detectarDocumentoParaPaso(pasoActual);
      const isLast = navState.stepIdx >= n - 1;

      dom.views.answer.innerHTML = `
        <div class="dots" style="--c:${color}">
          ${navState.steps.map((_, i) => `<i class="${i === navState.stepIdx ? "on" : ""}"></i>`).join("")}
          <span class="lead" style="margin-left:.45rem">${t.step(navState.stepIdx + 1, n)}</span>
        </div>

        <div class="answer-split ${docVisual ? "has-doc" : ""}">
          <article class="step" style="--c:${color}">
            <div class="kick"><span class="num">${navState.stepIdx + 1}</span>${t.t[navState.topic] || "Rimay"}</div>
            <h2>${pasoActual.titulo}</h2>
            <p>${pasoActual.detalle}</p>
          </article>
          ${
            docVisual
              ? `<aside class="doc-visual-card">
                  <span class="doc-visual-kicker">${t.docKicker}</span>
                  <div class="doc-visual-svg">${docVisual.svg}</div>
                  <span class="doc-visual-caption">${state.idioma === "qvw" ? docVisual.etiquetaQvw : docVisual.etiquetaEs}</span>
                </aside>`
              : ""
          }
        </div>

        <div class="row-3">
          <button type="button" class="cta ghost" data-act="listen">${sv("sound")}<span>${t.listen}</span></button>
          <button type="button" class="cta ghost" data-act="slow" aria-pressed="${state.velocidadAudio === "lenta"}">
            <span>${state.velocidadAudio === "lenta" ? t.normalSpeed : t.slow}</span>
          </button>
          <button type="button" class="cta ${state.isRecording ? "is-listening" : ""}" data-act="mic-inline">
            ${sv("mic")}<span>${state.isRecording ? t.micInlineStop : t.micInline}</span>
          </button>
        </div>

        <div class="row">
          <button type="button" class="cta ghost" data-act="prev" ${navState.stepIdx === 0 ? "disabled" : ""}>
            ${sv("back")}<span>${t.prev}</span>
          </button>
          ${
            isLast
              ? `<button type="button" class="cta" data-act="finish">${sv("ok")}<span>${t.done}</span></button>`
              : `<button type="button" class="cta" data-act="next"><span>${t.next}</span>${sv("next")}</button>`
          }
        </div>
      `;
    }
  } else if (navState.screen === "rate") {
    dom.views.rate.innerHTML = `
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
  } else if (navState.screen === "thanks") {
    dom.views.thanks.innerHTML = `
      <div class="center" style="display:flex;flex-direction:column;gap:1rem;align-items:center">
        <span class="ico" style="--c:#1c8a4f;width:110px;height:110px">
          <svg viewBox="0 0 24 24" style="width:62px;height:62px;stroke:#1c8a4f">${ICONS.ok}</svg>
        </span>
        <h1>${t.thanks}</h1>
        <p class="lead">${t.bye}</p>
      </div>
    `;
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

// ==================== CONEXIÓN CON API REAL (BD + TTS + ASR + GEMINI) ====================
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
  const t = L();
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

// ==================== GRABACIÓN DE MICRÓFONO EN RAM ====================
function detenerGrabacionSiActiva() {
  if (!state.isRecording) return;
  state.isRecording = false;
  if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
    state.mediaRecorder.stop();
  }
  if (state.mediaStream) {
    state.mediaStream.getTracks().forEach((tr) => tr.stop());
    state.mediaStream = null;
  }
}

async function alternarMicrofono() {
  if (!state.consentimientoVoz) {
    go("consent");
    return;
  }
  if (state.isRecording) {
    detenerGrabacionSiActiva();
    render();
    return;
  }

  dom.audioEl.pause();
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
    });
    state.mediaStream = stream;
    state.audioChunks = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "";
    const rec = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);

    rec.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) state.audioChunks.push(e.data);
    };
    rec.onstop = async () => {
      const blob = new Blob(state.audioChunks, { type: rec.mimeType || "audio/webm" });
      state.audioChunks = [];
      if (blob.size < 400) return;

      mostrarCargando(L().loadingVoz);
      try {
        const data = await consultarVozApi(state.codigoSesion, state.idioma, blob, state.velocidadAudio);
        cerrarModal();
        mostrarRespuestaEnPantalla(data);
      } catch (_) {
        cerrarModal();
        navState.voiceHint = L().vRetry;
        go("voice");
      }
    };

    state.mediaRecorder = rec;
    state.isRecording = true;
    rec.start();
    render();
  } catch (_) {
    go("home");
  }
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
    await alternarMicrofono();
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
      await alternarMicrofono();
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
    cerrarModal();
  }
});

configurarModoKiosco(
  dom.btnAdminUnlock,
  () => finalizarYReiniciar(null, true),
  () => !dom.modal.classList.contains("hidden"),
  dom.audioEl
);
render();
