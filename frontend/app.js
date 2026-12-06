/* ==========================================================================
   Rimay — Controlador Accesible Paso a Paso (Quechua Wanka / Español)
   Aplica estrictamente diseno-accesible-rimay:
   - Flujo lineal: 1 sola tarea por pantalla, sin modales ni scroll largo
   - Prohibido texto plano: toda instrucción se presenta en <ol> numerado (1..4)
   - Cambio de idioma vivo en cabecera + salidas permanentes abajo
   - Tras 2 intentos de voz sin éxito, deriva sin mostrar errores técnicos
   ========================================================================== */

(() => {
  "use strict";

  const MAX_VOICE_SECONDS = 15;
  const INACTIVITY_LIMIT_MS = 180000;

  // Textos breves (2 a 5 palabras en botones) bilingües
  const UI_COPY = {
    es: {
      textoGrande: "Letra más grande",
      headingConsent: "¿Cómo prefieres hacer tu consulta?",
      consentPasos: [
        {
          titulo: "Tu voz no se graba",
          detalle: "Solo escuchamos tu consulta en <span class='data-chip'>memoria temporal</span>.",
        },
        {
          titulo: "Sin datos personales",
          detalle: "Nunca te pediremos <span class='data-chip'>DNI</span> ni tu nombre.",
        },
      ],
      btnHablar: "Hablar con micrófono",
      btnTocar: "Tocar opciones en pantalla",
      headingVoz: "Toca el círculo verde y di tu consulta",
      micReposo: "Toca para hablar",
      micEscuchando: "Toca para enviar",
      guiaVozInicial: "Pregunta por citas, horarios, ubicaciones, documentos o SIS",
      guiaVozReintento: "No se escuchó con claridad. Intenta una vez más o toca los 5 temas abajo.",
      verTemasDesdeVoz: "Ver los 5 temas en pantalla",
      headingCategorias: "Toca el tema de tu consulta",
      temas: {
        citas: "Sacar citas",
        horarios: "Ver horarios",
        ubicaciones: "Ubicaciones",
        documentos: "Documentos",
        sis: "Seguro SIS",
      },
      irAVoz: "Preguntar con micrófono",
      headingSubtemas: "Toca la pregunta que buscas",
      atrasTemas: "Atrás a los 5 temas",
      headingRespuesta: "Sigue estos pasos",
      repetirAudio: "Repetir audio",
      hablarLento: "Hablar más lento",
      hablarNormal: "Velocidad normal",
      otraConsulta: "Hacer otra consulta",
      terminarAtencion: "Terminar atención",
      headingFacilitador: "Un orientador te ayudará en persona",
      pasosFacilitador: [
        {
          titulo: "Acércate a Admisión",
          detalle: "Ve a la ventanilla de <span class='data-chip'>Admisión</span> en el <span class='data-chip'>primer piso</span>.",
        },
        {
          titulo: "Pide apoyo bilingüe",
          detalle: "Solicita al <span class='data-chip'>facilitador intercultural</span> del establecimiento.",
        },
      ],
      pasosUrgenciaClinica: [
        {
          titulo: "Este módulo no da diagnóstico",
          detalle: "Rimay orienta únicamente sobre trámites administrativos.",
        },
        {
          titulo: "Acude de inmediato a Triaje",
          detalle: "Si tienes dolor o urgencia, pasa ahora a <span class='data-chip'>Triaje / Emergencia</span>.",
        },
      ],
      headingEncuesta: "¿Te ayudó la orientación de Rimay?",
      subEncuesta: "Toca una opción para finalizar",
      votoSi: "Sí me ayudó",
      votoNo: "No me ayudó",
      volverInicio: "Volver al inicio",
      pedirAyuda: "Pedir ayuda a una persona",
      cargandoVoz: "Escuchando y buscando tus pasos...",
      cargandoDatos: "Preparando tus pasos...",
    },
    qvw: {
      textoGrande: "Hatun qillqa",
      headingConsent: "¿Imanuytaq tapukuyta munanki?",
      consentPasos: [
        {
          titulo: "Kunkaykita manam waqaychanchikchu",
          detalle: "Rimashqaykita <span class='data-chip'>ratullam</span> uyarinchik yanapanapaq.",
        },
        {
          titulo: "Mana sutiykita mañakunchikchu",
          detalle: "Manam <span class='data-chip'>DNI</span> qillqaykita nitaq sutiykita mañakunchikchu.",
        },
      ],
      btnHablar: "Micrófonowan rimay",
      btnTocar: "Pantallachaw akllay",
      headingVoz: "Qomer botonta ñitiy hinaspa tapukuy",
      micReposo: "Rimanapaq ñitiy",
      micEscuchando: "Apachinapaq ñitiy",
      guiaVozInicial: "Citas, horarios, ubicaciones, documentos icha SISmanta tapukuy",
      guiaVozReintento: "Mana allintachu uyarikurqan. Yapamanta rimay icha 5 temata ñitiy.",
      verTemasDesdeVoz: "5 temakunata pantallachaw qaway",
      headingCategorias: "Tapukuyniykita pantallachaw ñitiy",
      temas: {
        citas: "Cita mañakuy",
        horarios: "Atención urakuna",
        ubicaciones: "Maychaw kayan",
        documentos: "Ima apamuna",
        sis: "SIS seguro",
      },
      irAVoz: "Micrófonowan tapukuy",
      headingSubtemas: "Tapukuyniykita akllay",
      atrasTemas: "5 temakunaman kutiy",
      headingRespuesta: "Kay pachakunata qatiy",
      repetirAudio: "Yapamanta uyariy",
      hablarLento: "Allillamanta rimay",
      hablarNormal: "Kuska kallpalla",
      otraConsulta: "Hukta tapukuy",
      terminarAtencion: "Tukuy",
      headingFacilitador: "Huk yanapaqmi kikillan yanapashunki",
      pasosFacilitador: [
        {
          titulo: "Admisión ventanillaman asuykuy",
          detalle: "<span class='data-chip'>Ñawpaq pisochaw</span> <span class='data-chip'>Admisión</span> punkuman riy.",
        },
        {
          titulo: "Yanapaqta qayay",
          detalle: "Chilca hampina wasipa <span class='data-chip'>facilitador</span> yanapaqninta tapukuy.",
        },
      ],
      pasosUrgenciaClinica: [
        {
          titulo: "Manam hampikuqchu",
          detalle: "Rimayqa tramitekunallamantam willakuyta qushunki.",
        },
        {
          titulo: "Kananlla Triajeman riy",
          detalle: "Nanaywan icha urgenciawan kashpaqa <span class='data-chip'>Triaje / Emergencia</span> ukuman yaykuy.",
        },
      ],
      headingEncuesta: "¿Rimaypa yanapaynin allinchu karqan?",
      subEncuesta: "Hukta ñitiy tukunapaq",
      votoSi: "Arí, yanapamarqanmi",
      votoNo: "Manam",
      volverInicio: "Qallariyman kutiy",
      pedirAyuda: "Runawan yanapachikuy",
      cargandoVoz: "Rimashqaykita tantiyaykushanchik...",
      cargandoDatos: "Yanapayta kamariykushanchik...",
    },
  };

  // Pasos visuales cortos y escaneables (10 a 14 palabras por ítem) para las 10 FAQs del C.S. Chilca
  const PASOS_ESTRUCTURADOS_FAQ = {
    CITA_01: {
      es: [
        {
          titulo: "Presenta tu DNI en Admisión",
          detalle: "Acércate a la ventanilla de <span class='data-chip'>Admisión</span> con tu <span class='data-chip'>DNI físico</span>.",
        },
        {
          titulo: "Valida tu SIS o pasa por Caja",
          detalle: "Indica si tienes <span class='data-chip'>SIS activo</span>; si no tienes seguro, paga tu consulta en <span class='data-chip'>Caja</span>.",
        },
        {
          titulo: "Recibe tu ticket y pasa a Triaje",
          detalle: "Con tu ticket de turno, dirígete primero a <span class='data-chip'>Triaje</span> antes del consultorio.",
        },
      ],
      qvw: [
        {
          titulo: "DNIykita Admisiónman apay",
          detalle: "<span class='data-chip'>DNI</span> qillqaykiwan <span class='data-chip'>Admisión</span> ventanillaman asuykuy.",
        },
        {
          titulo: "SIS seguroykita willakuy",
          detalle: "<span class='data-chip'>SIS</span> kaptinqa mana qullqillapaqmi; mana kaptinqa <span class='data-chip'>Caja</span>man riy.",
        },
        {
          titulo: "Ticketniykiwan Triajeman yaykuy",
          detalle: "Turnoykita chaskikur ñawpaqta <span class='data-chip'>Triaje</span> ukuman riy.",
        },
      ],
    },
    CITA_02: {
      es: [
        {
          titulo: "Cupos del turno mañana",
          detalle: "Se entregan por orden de llegada en <span class='data-chip'>Admisión</span> desde las <span class='data-chip'>07:00 a. m.</span>",
        },
        {
          titulo: "Cupos del turno tarde",
          detalle: "Para atención en la tarde, acércate desde la <span class='data-chip'>01:00 p. m.</span>",
        },
        {
          titulo: "Reprogramar una cita perdida",
          detalle: "Lleva tu <span class='data-chip'>DNI</span> a <span class='data-chip'>Admisión</span> para asignar una nueva fecha disponible.",
        },
      ],
      qvw: [
        {
          titulo: "Tutamanta cupokuna",
          detalle: "<span class='data-chip'>Admisión</span>chaw chayamushqaykiman hina <span class='data-chip'>07:00 a. m.</span> uramanta qunman.",
        },
        {
          titulo: "Tarde cupokuna",
          detalle: "Tarde turnopaqqa <span class='data-chip'>01:00 p. m.</span> uramanta asuykuy.",
        },
        {
          titulo: "Cita qunqashqata tikray",
          detalle: "<span class='data-chip'>DNI</span>ykiwan <span class='data-chip'>Admisión</span>man riy huk punchawpaq churananpaq.",
        },
      ],
    },
    HOR_01: {
      es: [
        {
          titulo: "Días de atención general",
          detalle: "Admisión y Consultorios atienden de <span class='data-chip'>lunes a sábado</span>.",
        },
        {
          titulo: "Horario del turno mañana",
          detalle: "Atención continua de <span class='data-chip'>07:00 a. m. a 01:00 p. m.</span>",
        },
        {
          titulo: "Horario del turno tarde",
          detalle: "Atención continua de <span class='data-chip'>01:00 p. m. a 07:00 p. m.</span>",
        },
      ],
      qvw: [
        {
          titulo: "Kicharay punchawkuna",
          detalle: "Admisiónwan Consultoriokunaqa <span class='data-chip'>lunesmanta sabadokama</span> kicharayan.",
        },
        {
          titulo: "Tutamanta turno",
          detalle: "Tutamantaqa <span class='data-chip'>07:00 a. m. – 01:00 p. m.</span> urakama yanapakun.",
        },
        {
          titulo: "Tarde turno",
          detalle: "Tardepaqqa <span class='data-chip'>01:00 p. m. – 07:00 p. m.</span> urakama yanapakun.",
        },
      ],
    },
    HOR_02: {
      es: [
        {
          titulo: "Muestras en Laboratorio",
          detalle: "Lunes a sábado de <span class='data-chip'>07:00 a. m. a 09:30 a. m.</span> con orden médica.",
        },
        {
          titulo: "Vacunación y control CRED",
          detalle: "De <span class='data-chip'>07:30 a. m. a 12:30 p. m.</span> y de <span class='data-chip'>01:30 p. m. a 06:30 p. m.</span>",
        },
        {
          titulo: "Entrega en Farmacia",
          detalle: "Atiende en todo el horario de consultorios presentando tu <span class='data-chip'>receta sellada</span>.",
        },
      ],
      qvw: [
        {
          titulo: "Laboratorio muestrakuna",
          detalle: "Lunesmanta sabadokama <span class='data-chip'>07:00 a. m. – 09:30 a. m.</span> orden médicawan.",
        },
        {
          titulo: "Wamrakuna Vacunación hinaspa CRED",
          detalle: "<span class='data-chip'>07:30 a. m. – 12:30 p. m.</span> hinaspa <span class='data-chip'>01:30 p. m. – 06:30 p. m.</span>",
        },
        {
          titulo: "Farmacia hampikuna",
          detalle: "Consultorio urankunachaw kicharayan <span class='data-chip'>sellashqa receta</span>ykiwan.",
        },
      ],
    },
    UBI_01: {
      es: [
        {
          titulo: "Ventanillas de Admisión",
          detalle: "En el <span class='data-chip'>primer piso</span>, frente a la puerta principal de ingreso.",
        },
        {
          titulo: "Ventanilla de Caja",
          detalle: "Ubicada justo al costado de <span class='data-chip'>Admisión</span> en el primer piso.",
        },
        {
          titulo: "Oficina de Seguros SIS",
          detalle: "En el <span class='data-chip'>primer piso</span>, junto al área administrativa señalizada.",
        },
      ],
      qvw: [
        {
          titulo: "Admisión ventanillakuna",
          detalle: "<span class='data-chip'>Ñawpaq pisochaw</span>, hatun punkumanta yaykuyllachaw kayan.",
        },
        {
          titulo: "Caja paganapaq",
          detalle: "<span class='data-chip'>Admisión</span> waqtanchawmi ñawpaq pisochaw kayan.",
        },
        {
          titulo: "SIS Seguro oficina",
          detalle: "<span class='data-chip'>Ñawpaq pisochaw</span> área administrativa waqtanchaw señalashqa kayan.",
        },
      ],
    },
    UBI_02: {
      es: [
        {
          titulo: "Triaje y Farmacia",
          detalle: "En el <span class='data-chip'>primer piso</span>, pasando el hall principal de Admisión.",
        },
        {
          titulo: "Consultorios externos",
          detalle: "Sigue los carteles por número de consultorio indicados en tu <span class='data-chip'>ticket</span>.",
        },
        {
          titulo: "Apoyo en puerta",
          detalle: "Si buscas Laboratorio o Vacunas, consulta al <span class='data-chip'>orientador de ingreso</span>.",
        },
      ],
      qvw: [
        {
          titulo: "Triaje hinaspa Farmacia",
          detalle: "<span class='data-chip'>Ñawpaq pisochaw</span> kayan, Admisiónta pasaykur.",
        },
        {
          titulo: "Consultoriokuna",
          detalle: "<span class='data-chip'>Ticket</span>niykichaw yupayta qaway pasadizochaw tarinaykipaq.",
        },
        {
          titulo: "Punkuchaw yanapaq",
          detalle: "Laboratorio icha Vacunapaqqa punkuchaw <span class='data-chip'>orientador</span>ta tapukuy.",
        },
      ],
    },
    DOC_01: {
      es: [
        {
          titulo: "Lleva tu DNI vigente",
          detalle: "Presenta obligatoriamente tu <span class='data-chip'>DNI físico</span> o Carné de Extranjería.",
        },
        {
          titulo: "Si es atención para niños",
          detalle: "Trae el <span class='data-chip'>DNI del menor</span>, DNI del padre o madre y <span class='data-chip'>carné CRED</span>.",
        },
        {
          titulo: "Pacientes referidos",
          detalle: "Si te envían de otro establecimiento, entrega tu <span class='data-chip'>hoja de referencia</span>.",
        },
      ],
      qvw: [
        {
          titulo: "DNI qillqaykita apamuy",
          detalle: "Rikachikunapaqqa <span class='data-chip'>DNI físico</span>ykita apamunaykim.",
        },
        {
          titulo: "Wamrakunapaq kaptinqa",
          detalle: "<span class='data-chip'>Wamrapa DNInta</span>, tayta/mamapa DNInta hinaspa <span class='data-chip'>CRED carnet</span>ta apamuy.",
        },
        {
          titulo: "Huk hampina wasimanta hamushpa",
          detalle: "Referido hamushpaqa <span class='data-chip'>hoja de referencia</span> qillqata qukuy.",
        },
      ],
    },
    DOC_02: {
      es: [
        {
          titulo: "DNI original en Admisión",
          detalle: "Acércate a <span class='data-chip'>Admisión</span> con tu <span class='data-chip'>DNI vigente</span>.",
        },
        {
          titulo: "Comprobante de domicilio en Chilca",
          detalle: "Lleva un <span class='data-chip'>recibo de agua o luz</span> reciente de tu vivienda en Chilca.",
        },
        {
          titulo: "Constancia de seguro SIS",
          detalle: "Si ya cuentas con <span class='data-chip'>SIS activo</span>, indícalo al abrir tu carpeta.",
        },
      ],
      qvw: [
        {
          titulo: "DNI originalniykita apay",
          detalle: "<span class='data-chip'>Admisión</span>man <span class='data-chip'>DNI</span>ykiwan asuykuy.",
        },
        {
          titulo: "Yaku icha luz recibo",
          detalle: "Chilcachaw tiyashqaykita rikuchinapaq <span class='data-chip'>recibo de agua/luz</span>ta apamuy.",
        },
        {
          titulo: "SIS seguroyki kaptinqa willakuy",
          detalle: "Historia mushuqta kichashpa <span class='data-chip'>SIS</span>niykita willakuy.",
        },
      ],
    },
    SIS_01: {
      es: [
        {
          titulo: "Tener DNI vigente",
          detalle: "Necesitas tu <span class='data-chip'>DNI</span> o Carné de Extranjería en buen estado.",
        },
        {
          titulo: "No contar con otro seguro",
          detalle: "No debes figurar activo en <span class='data-chip'>EsSalud</span> ni en otro seguro privado.",
        },
        {
          titulo: "Acude a la Oficina del SIS",
          detalle: "Realiza el trámite gratuito en la <span class='data-chip'>Unidad de Seguros (1.° piso)</span>.",
        },
      ],
      qvw: [
        {
          titulo: "DNIyki allin kananmi",
          detalle: "<span class='data-chip'>DNI</span> qillqayki vijente kananmi.",
        },
        {
          titulo: "Mana huk seguroyuq kay",
          detalle: "Manam <span class='data-chip'>EsSalud</span> nitaq huk seguroyki kananmi.",
        },
        {
          titulo: "SIS Oficinaman asuykuy",
          detalle: "<span class='data-chip'>Ñawpaq pisochaw SIS oficina</span>man riy qillqachikunaykipaq.",
        },
      ],
    },
    SIS_02: {
      es: [
        {
          titulo: "Lleva tu DNI vigente",
          detalle: "Presenta tu <span class='data-chip'>DNI físico</span> del titular o asegurado.",
        },
        {
          titulo: "Acredita que vives en Chilca",
          detalle: "Muestra un <span class='data-chip'>recibo de luz o agua</span> actual de tu domicilio.",
        },
        {
          titulo: "Actualiza en Unidad de Seguros",
          detalle: "Acércate a la <span class='data-chip'>Oficina del SIS (1.° piso)</span> para activar tu atención aquí.",
        },
      ],
      qvw: [
        {
          titulo: "DNIykita apamuy",
          detalle: "<span class='data-chip'>DNI físico</span>ykita aparikur hamuy.",
        },
        {
          titulo: "Chilcachaw tiyashqaykita rikuchiy",
          detalle: "Mushuq <span class='data-chip'>yaku icha luz recibo</span>ykita apamuy.",
        },
        {
          titulo: "SIS Oficinachaw tikrachiy",
          detalle: "<span class='data-chip'>Ñawpaq pisochaw SIS oficina</span>man riy Chilcaman tikrananpaq.",
        },
      ],
    },
  };

  const state = {
    codigoSesion: null,
    idioma: "es",
    consentimientoRegistrado: false,
    consentimientoVoz: false,
    letraGrande: false,
    bloqueoKiosco: true,
    adminTouches: 0,
    adminTimer: null,
    inactivityTimer: null,

    isRecording: false,
    mediaRecorder: null,
    mediaStream: null,
    audioChunks: [],
    recordTimer: null,
    recordSec: 0,

    // Datos de la última respuesta para cambio de idioma al vuelo y repetición/lento
    ultimoFaqCodigo: null,
    ultimoInteraccionId: null,
    ultimoTextoRespuesta: "",
    velocidadAudio: "normal",
    blobAudioCache: { normal: null, lenta: null },
  };

  const dom = {
    views: {
      inicio: document.getElementById("viewInicio"),
      consentimiento: document.getElementById("viewConsentimiento"),
      voz: document.getElementById("viewVoz"),
      categorias: document.getElementById("viewCategorias"),
      subtemas: document.getElementById("viewSubtemas"),
      respuesta: document.getElementById("viewRespuesta"),
      facilitador: document.getElementById("viewFacilitador"),
      encuesta: document.getElementById("viewEncuesta"),
      despedida: document.getElementById("viewDespedida"),
    },
    headerLangSwitch: document.getElementById("headerLangSwitch"),
    btnTopEs: document.getElementById("btnTopEs"),
    btnTopQvw: document.getElementById("btnTopQvw"),
    btnTextoGrande: document.getElementById("btnTextoGrande"),
    lblTextoGrande: document.getElementById("lblTextoGrande"),
    btnAdminUnlock: document.getElementById("btnAdminUnlock"),

    btnInicioEs: document.getElementById("btnInicioEs"),
    btnInicioQvw: document.getElementById("btnInicioQvw"),

    headingConsent: document.getElementById("headingConsent"),
    consentStepsList: document.getElementById("consentStepsList"),
    btnElegirVoz: document.getElementById("btnElegirVoz"),
    btnElegirTactil: document.getElementById("btnElegirTactil"),
    lblBtnHablar: document.getElementById("lblBtnHablar"),
    lblBtnTocar: document.getElementById("lblBtnTocar"),

    headingVoz: document.getElementById("headingVoz"),
    btnCapturarVoz: document.getElementById("btnCapturarVoz"),
    lblEstadoBotonMic: document.getElementById("lblEstadoBotonMic"),
    lblEstadoGrabacion: document.getElementById("lblEstadoGrabacion"),
    btnCambiarATemas: document.getElementById("btnCambiarATemas"),
    lblVerTemas: document.getElementById("lblVerTemas"),

    headingCategorias: document.getElementById("headingCategorias"),
    btnIrAVoz: document.getElementById("btnIrAVoz"),
    lblIrAVoz: document.getElementById("lblIrAVoz"),

    headingSubtemas: document.getElementById("headingSubtemas"),
    contenedorSubtemas: document.getElementById("contenedorSubtemas"),
    btnVolverATemas: document.getElementById("btnVolverATemas"),
    lblAtrasTemas: document.getElementById("lblAtrasTemas"),

    headingRespuesta: document.getElementById("headingRespuesta"),
    answerStepsList: document.getElementById("answerStepsList"),
    btnRepetirAudio: document.getElementById("btnRepetirAudio"),
    lblRepetirAudio: document.getElementById("lblRepetirAudio"),
    btnHablarLento: document.getElementById("btnHablarLento"),
    lblHablarLento: document.getElementById("lblHablarLento"),
    kioskAudioEl: document.getElementById("kioskAudioEl"),
    btnNuevaConsulta: document.getElementById("btnNuevaConsulta"),
    lblOtraConsulta: document.getElementById("lblOtraConsulta"),
    btnIrACalificar: document.getElementById("btnIrACalificar"),
    lblTerminarAtencion: document.getElementById("lblTerminarAtencion"),

    headingFacilitador: document.getElementById("headingFacilitador"),
    facilitatorStepsList: document.getElementById("facilitatorStepsList"),
    btnVerTemasDesdeFacilitador: document.getElementById("btnVerTemasDesdeFacilitador"),
    lblVerTemasFacilitador: document.getElementById("lblVerTemasFacilitador"),

    headingEncuesta: document.getElementById("headingEncuesta"),
    subEncuesta: document.getElementById("subEncuesta"),
    btnVotoSi: document.getElementById("btnVotoSi"),
    lblVotoSi: document.getElementById("lblVotoSi"),
    btnVotoNo: document.getElementById("btnVotoNo"),
    lblVotoNo: document.getElementById("lblVotoNo"),

    safetyFooter: document.getElementById("safetyFooter"),
    btnVolverInicio: document.getElementById("btnVolverInicio"),
    lblVolverInicio: document.getElementById("lblVolverInicio"),
    btnPedirAyudaPersona: document.getElementById("btnPedirAyudaPersona"),
    lblPedirAyuda: document.getElementById("lblPedirAyuda"),

    busyBackdrop: document.getElementById("busyBackdrop"),
    lblBusyTitulo: document.getElementById("lblBusyTitulo"),
  };

  // ==================== BLOQUEO PANTALLA COMPLETA ====================
  function activarPantallaCompleta() {
    if (!state.bloqueoKiosco) return;
    const root = document.documentElement;
    if (!document.fullscreenElement && root.requestFullscreen) {
      root.requestFullscreen().catch(() => {});
    }
  }

  function configurarModoKiosco() {
    document.addEventListener("contextmenu", (e) => e.preventDefault());
    document.addEventListener("keydown", (e) => {
      if (!state.bloqueoKiosco) return;
      const k = e.key.toLowerCase();
      if (
        e.key === "F12" ||
        e.key === "F5" ||
        (e.ctrlKey && ["u", "s", "p", "r", "w", "n", "t"].includes(k)) ||
        (e.altKey && (e.key === "ArrowLeft" || e.key === "ArrowRight"))
      ) {
        e.preventDefault();
      }
    });

    window.history.pushState(null, "", window.location.href);
    window.addEventListener("popstate", () => {
      window.history.pushState(null, "", window.location.href);
    });

    document.addEventListener("click", () => reiniciarInactividad());

    dom.btnAdminUnlock.addEventListener("click", () => {
      state.adminTouches += 1;
      clearTimeout(state.adminTimer);
      state.adminTimer = setTimeout(() => {
        state.adminTouches = 0;
      }, 2200);

      if (state.adminTouches >= 5) {
        state.adminTouches = 0;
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

  // ==================== RENDERIZADO DE LISTAS PASO A PASO (PROHIBIDO <p> PLANO) ====================
  function escaparHtml(str) {
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function resaltarDatosClaveEnDetalle(textoSeguro) {
    const claves = [
      "Admisión",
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

  function convertirTextoBackendAPasos(textoCrudo, idioma) {
    const limpio = (textoCrudo || "")
      .replace(/^\[PENDIENTE DE VALIDACIÓN NATIVA\]\s*/i, "")
      .trim();

    if (!limpio) return [];

    // Si el texto trae numerales 1) 2) 3), dividir por ellos; si no, por oraciones
    let bloques = limpio.split(/\s*\d+\)\s*/).filter((b) => b.trim().length > 3);
    if (bloques.length > 1 && limpio.indexOf("1)") > 8) {
      bloques = bloques.slice(1); // Descarta introducción redundante previa a "1)"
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

  function pintarTarjetasDePasos(contenedorOl, listaPasos) {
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

  // ==================== GESTIÓN DE PANTALLAS E IDIOMA ====================
  function irAVista(claveVista) {
    Object.entries(dom.views).forEach(([k, sec]) => {
      sec.classList.toggle("active", k === claveVista);
    });

    const enSesion = claveVista !== "inicio" && claveVista !== "despedida";
    dom.headerLangSwitch.classList.toggle("hidden", !enSesion);
    dom.safetyFooter.classList.toggle("hidden", !enSesion);
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  function mostrarOcupado(activo, mensaje) {
    if (mensaje) dom.lblBusyTitulo.textContent = mensaje;
    dom.busyBackdrop.classList.toggle("hidden", !activo);
  }

  function actualizarTextosBilingues() {
    const t = UI_COPY[state.idioma];

    dom.btnTopEs.classList.toggle("active-es", state.idioma === "es");
    dom.btnTopQvw.classList.toggle("active-qvw", state.idioma === "qvw");

    dom.lblTextoGrande.textContent = t.textoGrande;
    dom.headingConsent.textContent = t.headingConsent;
    pintarTarjetasDePasos(dom.consentStepsList, t.consentPasos);
    dom.lblBtnHablar.textContent = t.btnHablar;
    dom.lblBtnTocar.textContent = t.btnTocar;

    dom.headingVoz.textContent = t.headingVoz;
    if (!state.isRecording) {
      dom.lblEstadoBotonMic.textContent = t.micReposo;
      dom.lblEstadoGrabacion.textContent = t.guiaVozInicial;
    }
    dom.lblVerTemas.textContent = t.verTemasDesdeVoz;

    dom.headingCategorias.textContent = t.headingCategorias;
    document.querySelectorAll(".topic-label").forEach((span) => {
      const k = span.getAttribute("data-label-key");
      if (k && t.temas[k]) span.textContent = t.temas[k];
    });
    dom.lblIrAVoz.textContent = t.irAVoz;

    dom.headingSubtemas.textContent = t.headingSubtemas;
    dom.lblAtrasTemas.textContent = t.atrasTemas;

    dom.headingRespuesta.textContent = t.headingRespuesta;
    dom.lblRepetirAudio.textContent = t.repetirAudio;
    dom.lblHablarLento.textContent =
      state.velocidadAudio === "lenta" ? t.hablarNormal : t.hablarLento;
    dom.lblOtraConsulta.textContent = t.otraConsulta;
    dom.lblTerminarAtencion.textContent = t.terminarAtencion;

    dom.headingFacilitador.textContent = t.headingFacilitador;
    dom.lblVerTemasFacilitador.textContent = t.verTemasDesdeVoz;

    dom.headingEncuesta.textContent = t.headingEncuesta;
    dom.subEncuesta.textContent = t.subEncuesta;
    dom.lblVotoSi.textContent = t.votoSi;
    dom.lblVotoNo.textContent = t.votoNo;

    dom.lblVolverInicio.textContent = t.volverInicio;
    dom.lblPedirAyuda.textContent = t.pedirAyuda;
  }

  function reiniciarInactividad() {
    if (!state.codigoSesion) return;
    clearTimeout(state.inactivityTimer);
    state.inactivityTimer = setTimeout(() => {
      if (!dom.busyBackdrop.classList.contains("hidden") || !dom.kioskAudioEl.paused) {
        reiniciarInactividad();
        return;
      }
      cerrarSesionYReiniciar(null, true);
    }, INACTIVITY_LIMIT_MS);
  }

  function limpiarBlobsAudio() {
    dom.kioskAudioEl.pause();
    dom.kioskAudioEl.currentTime = 0;
    ["normal", "lenta"].forEach((k) => {
      if (state.blobAudioCache[k]) {
        URL.revokeObjectURL(state.blobAudioCache[k]);
        state.blobAudioCache[k] = null;
      }
    });
  }

  // ==================== PASO 1: ELEGIR IDIOMA E INICIAR SESIÓN ====================
  async function iniciarConIdioma(idiomaElegido) {
    activarPantallaCompleta();
    state.idioma = idiomaElegido;
    actualizarTextosBilingues();

    mostrarOcupado(true, UI_COPY[idiomaElegido].cargandoDatos);
    try {
      const resp = await fetch("/api/sesiones/iniciar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ idioma_inicial: idiomaElegido }),
      });
      if (!resp.ok) throw new Error("Servidor de base de datos no disponible.");
      const data = await resp.json();

      state.codigoSesion = data.codigo_sesion;
      state.consentimientoRegistrado = false;
      state.consentimientoVoz = false;
      reiniciarInactividad();
      irAVista("consentimiento");
    } catch (err) {
      window.alert("Verifique que el servidor y MySQL estén encendidos: " + err.message);
    } finally {
      mostrarOcupado(false);
    }
  }

  async function cambiarIdiomaDesdeCabecera(nuevoIdioma) {
    if (state.idioma === nuevoIdioma) return;
    state.idioma = nuevoIdioma;
    actualizarTextosBilingues();

    if (state.codigoSesion && state.consentimientoRegistrado) {
      fetch("/api/consentimiento", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          codigo_sesion: state.codigoSesion,
          idioma: nuevoIdioma,
          aceptado: state.consentimientoVoz,
        }),
      }).catch(() => {});
    }

    // Si está viendo una FAQ resuelta, actualiza las tarjetas de pasos al nuevo idioma al instante
    if (dom.views.respuesta.classList.contains("active") && state.ultimoFaqCodigo) {
      const pasosFaq = PASOS_ESTRUCTURADOS_FAQ[state.ultimoFaqCodigo]?.[nuevoIdioma];
      if (pasosFaq) {
        pintarTarjetasDePasos(dom.answerStepsList, pasosFaq);
        limpiarBlobsAudio();
        reproducirAudioRespuesta(state.velocidadAudio);
      }
    }
  }

  // ==================== PASO 2: CONSENTIMIENTO (VOZ O TÁCTIL) ====================
  async function confirmarModoConsulta(aceptaVoz) {
    activarPantallaCompleta();
    mostrarOcupado(true, UI_COPY[state.idioma].cargandoDatos);
    try {
      const resp = await fetch("/api/consentimiento", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          codigo_sesion: state.codigoSesion,
          idioma: state.idioma,
          aceptado: aceptaVoz,
        }),
      });
      if (!resp.ok) throw new Error("No se pudo guardar la preferencia.");

      state.consentimientoRegistrado = true;
      state.consentimientoVoz = aceptaVoz;
      irAVista(aceptaVoz ? "voz" : "categorias");
    } catch (err) {
      window.alert(err.message);
    } finally {
      mostrarOcupado(false);
    }
  }

  // ==================== PASO 3A: CAPTURA DE VOZ EN RAM ====================
  async function alternarEscuchaVoz() {
    activarPantallaCompleta();
    reiniciarInactividad();

    if (state.isRecording) {
      detenerGrabacionVoz();
      return;
    }

    if (!state.consentimientoVoz) {
      irAVista("consentimiento");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
      });
      state.mediaStream = stream;
      state.audioChunks = [];

      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
        ? "audio/webm;codecs=opus"
        : "";
      const rec = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);

      rec.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) state.audioChunks.push(e.data);
      };
      rec.onstop = () => enviarVozEnRam(rec.mimeType || "audio/webm");

      state.mediaRecorder = rec;
      state.isRecording = true;
      state.recordSec = 0;

      dom.btnCapturarVoz.classList.add("is-listening");
      dom.lblEstadoBotonMic.textContent = UI_COPY[state.idioma].micEscuchando;
      dom.lblEstadoGrabacion.classList.add("listening-active");
      dom.lblEstadoGrabacion.textContent =
        state.idioma === "qvw" ? "Uyariykushayki... (0 s)" : "Escuchando... (0 s)";

      rec.start();
      state.recordTimer = setInterval(() => {
        state.recordSec += 1;
        dom.lblEstadoGrabacion.textContent =
          state.idioma === "qvw"
            ? `Uyariykushayki... (${state.recordSec} s)`
            : `Escuchando... (${state.recordSec} s)`;
        if (state.recordSec >= MAX_VOICE_SECONDS) detenerGrabacionVoz();
      }, 1000);
    } catch (_) {
      // Si el micrófono falla o no hay permiso, lleva directo a las 5 tarjetas táctiles sin bloquear al usuario
      irAVista("categorias");
    }
  }

  function detenerGrabacionVoz() {
    clearInterval(state.recordTimer);
    state.recordTimer = null;
    state.isRecording = false;

    dom.btnCapturarVoz.classList.remove("is-listening");
    dom.lblEstadoBotonMic.textContent = UI_COPY[state.idioma].micReposo;
    dom.lblEstadoGrabacion.classList.remove("listening-active");

    if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
      state.mediaRecorder.stop();
    }
    if (state.mediaStream) {
      state.mediaStream.getTracks().forEach((t) => t.stop());
      state.mediaStream = null;
    }
  }

  async function enviarVozEnRam(mimeType) {
    const blob = new Blob(state.audioChunks, { type: mimeType });
    state.audioChunks = [];
    if (blob.size < 400) return;

    const vel = state.letraGrande ? "lenta" : "normal";
    mostrarOcupado(true, UI_COPY[state.idioma].cargandoVoz);

    try {
      const fd = new FormData();
      fd.append("codigo_sesion", state.codigoSesion);
      fd.append("idioma", state.idioma);
      fd.append("archivo_audio", blob, "voz_ram.webm");
      fd.append("velocidad_respuesta", vel);
      fd.append("incluir_audio_base64", "true");

      const resp = await fetch("/api/consultar-voz", { method: "POST", body: fd });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "No se pudo procesar el audio.");

      procesarResultadoConsulta(data, vel);
    } catch (_) {
      irAVista("categorias");
    } finally {
      mostrarOcupado(false);
    }
  }

  // ==================== PASO 3B / 3C: NAVEGACIÓN TÁCTIL POR TEMAS ====================
  async function seleccionarTemaTactil(categoria) {
    activarPantallaCompleta();
    mostrarOcupado(true, UI_COPY[state.idioma].cargandoDatos);
    try {
      const resp = await fetch(
        `/api/faqs?idioma=${encodeURIComponent(state.idioma)}&categoria=${encodeURIComponent(categoria)}`
      );
      const lista = await resp.json();

      dom.contenedorSubtemas.innerHTML = "";
      lista.slice(0, 4).forEach((faq) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "btn-subtopic-item";
        const limpio = faq.titulo.replace("(Pendiente de validación nativa)", "").trim();
        b.textContent = limpio;
        b.addEventListener("click", () => consultarFaqTactil(limpio, faq.codigo));
        dom.contenedorSubtemas.appendChild(b);
      });

      irAVista("subtemas");
    } catch (_) {
      mostrarDerivacionHumana(false);
    } finally {
      mostrarOcupado(false);
    }
  }

  async function consultarFaqTactil(tituloPregunta, faqCodigo) {
    mostrarOcupado(true, UI_COPY[state.idioma].cargandoDatos);
    const vel = state.letraGrande ? "lenta" : "normal";

    try {
      const resp = await fetch("/api/consultar-texto", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          codigo_sesion: state.codigoSesion,
          idioma: state.idioma,
          pregunta: tituloPregunta,
          modo_entrada: "tactil",
          faq_codigo_tactil: faqCodigo,
        }),
      });
      const data = await resp.json();
      mostrarOcupado(false);
      if (!resp.ok) {
        mostrarDerivacionHumana(false);
        return;
      }
      procesarResultadoConsulta(data, vel);
    } catch (_) {
      mostrarOcupado(false);
      mostrarDerivacionHumana(false);
    }
  }

  // ==================== PASO 4: MOSTRAR PASOS NUMERADOS O DERIVACIÓN ====================
  function b64ABlobUrl(b64) {
    const bin = window.atob(b64);
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return URL.createObjectURL(new Blob([arr], { type: "audio/wav" }));
  }

  function procesarResultadoConsulta(data, velocidadInicial) {
    limpiarBlobsAudio();

    // Regla 4 / Gotcha 4: Si es urgencia clínica o ya alcanzó 2 intentos fallidos por voz,
    // pasa de inmediato a las tarjetas claras de derivación humana sin mensajes de error técnicos.
    if (data.resultado === "derivada" || data.requirio_facilitador) {
      const esClinica = data.categoria_detectada === "fuera_alcance_clinico";
      mostrarDerivacionHumana(esClinica, data.interaccion_id, data.audio_wav_base64, velocidadInicial);
      return;
    }

    // 1.° intento por voz con baja confianza: invita amablemente a intentar de nuevo o tocar temas
    if (data.resultado === "baja_confianza") {
      dom.lblEstadoGrabacion.textContent = UI_COPY[state.idioma].guiaVozReintento;
      irAVista("voz");
      return;
    }

    // Respuesta resuelta: estructurar obligatoriamente en lista numerada de pasos
    state.ultimoFaqCodigo = data.faq_codigo || null;
    state.ultimoInteraccionId = data.interaccion_id || null;
    state.ultimoTextoRespuesta = data.respuesta || "";
    state.velocidadAudio = velocidadInicial;

    const pasosCurados = state.ultimoFaqCodigo
      ? PASOS_ESTRUCTURADOS_FAQ[state.ultimoFaqCodigo]?.[state.idioma]
      : null;

    const pasosFinales =
      pasosCurados && pasosCurados.length > 0
        ? pasosCurados
        : convertirTextoBackendAPasos(state.ultimoTextoRespuesta, state.idioma);

    pintarTarjetasDePasos(dom.answerStepsList, pasosFinales);
    actualizarEstadoBotonLento();
    irAVista("respuesta");

    if (data.audio_wav_base64) {
      state.blobAudioCache[velocidadInicial] = b64ABlobUrl(data.audio_wav_base64);
      tocarUrlEnReproductor(state.blobAudioCache[velocidadInicial]);
    } else {
      reproducirAudioRespuesta(velocidadInicial);
    }
  }

  function mostrarDerivacionHumana(esUrgenciaClinica, interaccionId = null, audioB64 = null, vel = "normal") {
    limpiarBlobsAudio();
    const t = UI_COPY[state.idioma];
    const pasos = esUrgenciaClinica ? t.pasosUrgenciaClinica : t.pasosFacilitador;
    pintarTarjetasDePasos(dom.facilitatorStepsList, pasos);
    irAVista("facilitador");

    if (audioB64) {
      state.blobAudioCache[vel] = b64ABlobUrl(audioB64);
      tocarUrlEnReproductor(state.blobAudioCache[vel]);
    } else if (interaccionId) {
      state.ultimoFaqCodigo = null;
      state.ultimoInteraccionId = interaccionId;
      reproducirAudioRespuesta(vel);
    }
  }

  // ==================== CONTROLES DE LOCUCIÓN (REPETIR Y MÁS LENTO) ====================
  function actualizarEstadoBotonLento() {
    const esLento = state.velocidadAudio === "lenta";
    dom.btnHablarLento.setAttribute("aria-pressed", String(esLento));
    dom.lblHablarLento.textContent = esLento
      ? UI_COPY[state.idioma].hablarNormal
      : UI_COPY[state.idioma].hablarLento;
  }

  async function reproducirAudioRespuesta(velocidad) {
    reiniciarInactividad();
    state.velocidadAudio = velocidad;
    actualizarEstadoBotonLento();

    if (state.blobAudioCache[velocidad]) {
      tocarUrlEnReproductor(state.blobAudioCache[velocidad]);
      return;
    }

    try {
      const resp = await fetch("/api/tts/sintetizar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          idioma: state.idioma,
          velocidad: velocidad,
          faq_codigo: state.ultimoFaqCodigo,
          interaccion_id: state.ultimoInteraccionId,
          texto_libre:
            !state.ultimoFaqCodigo && !state.ultimoInteraccionId
              ? state.ultimoTextoRespuesta
              : null,
        }),
      });
      if (!resp.ok) return;
      const wavBlob = await resp.blob();
      state.blobAudioCache[velocidad] = URL.createObjectURL(wavBlob);
      tocarUrlEnReproductor(state.blobAudioCache[velocidad]);
    } catch (_) {
      // Continúa mostrando las tarjetas paso a paso aunque falle el audio
    }
  }

  function tocarUrlEnReproductor(url) {
    dom.kioskAudioEl.pause();
    dom.kioskAudioEl.src = url;
    dom.kioskAudioEl.currentTime = 0;
    dom.kioskAudioEl.play().catch(() => {});
  }

  // ==================== CIERRE DE ATENCIÓN Y ENCUESTA BIT (1 / 0) ====================
  async function cerrarSesionYReiniciar(fueUtilBit, silencioso = false) {
    clearTimeout(state.inactivityTimer);
    if (state.isRecording) detenerGrabacionVoz();
    limpiarBlobsAudio();

    const sesionCierre = state.codigoSesion;
    state.codigoSesion = null;
    state.ultimoFaqCodigo = null;
    state.ultimoInteraccionId = null;

    if (sesionCierre) {
      try {
        await fetch("/api/sesiones/finalizar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            codigo_sesion: sesionCierre,
            fue_util: fueUtilBit,
          }),
        });
      } catch (_) {}
    }

    if (silencioso) {
      irAVista("inicio");
      return;
    }

    irAVista("despedida");
    setTimeout(() => {
      irAVista("inicio");
    }, 2800);
  }

  // ==================== CONEXIÓN DE EVENTOS ====================
  function enlazarControles() {
    // Pantalla 1: Idioma inicial
    dom.btnInicioEs.addEventListener("click", () => iniciarConIdioma("es"));
    dom.btnInicioQvw.addEventListener("click", () => iniciarConIdioma("qvw"));

    // Cabecera: Cambio de idioma y tamaño de letra
    dom.btnTopEs.addEventListener("click", () => cambiarIdiomaDesdeCabecera("es"));
    dom.btnTopQvw.addEventListener("click", () => cambiarIdiomaDesdeCabecera("qvw"));

    dom.btnTextoGrande.addEventListener("click", () => {
      state.letraGrande = !state.letraGrande;
      document.body.classList.toggle("large-text-mode", state.letraGrande);
      dom.btnTextoGrande.setAttribute("aria-pressed", String(state.letraGrande));
    });

    // Pantalla 2: Consentimiento
    dom.btnElegirVoz.addEventListener("click", () => confirmarModoConsulta(true));
    dom.btnElegirTactil.addEventListener("click", () => confirmarModoConsulta(false));

    // Pantalla 3A: Voz
    dom.btnCapturarVoz.addEventListener("click", alternarEscuchaVoz);
    dom.btnCambiarATemas.addEventListener("click", () => {
      if (state.isRecording) detenerGrabacionVoz();
      irAVista("categorias");
    });

    // Pantalla 3B: Las 5 categorías
    document.querySelectorAll(".btn-topic-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = btn.getAttribute("data-category");
        if (cat) seleccionarTemaTactil(cat);
      });
    });

    dom.btnIrAVoz.addEventListener("click", () => {
      if (state.consentimientoVoz) {
        irAVista("voz");
      } else {
        irAVista("consentimiento");
      }
    });

    // Pantalla 3C: Subtemas
    dom.btnVolverATemas.addEventListener("click", () => irAVista("categorias"));

    // Pantalla 4: Respuesta y controles de audio
    dom.btnRepetirAudio.addEventListener("click", () => {
      reproducirAudioRespuesta(state.velocidadAudio);
    });

    dom.btnHablarLento.addEventListener("click", () => {
      const siguienteVel = state.velocidadAudio === "lenta" ? "normal" : "lenta";
      reproducirAudioRespuesta(siguienteVel);
    });

    dom.btnNuevaConsulta.addEventListener("click", () => {
      dom.kioskAudioEl.pause();
      irAVista(state.consentimientoVoz ? "voz" : "categorias");
    });

    dom.btnIrACalificar.addEventListener("click", () => {
      dom.kioskAudioEl.pause();
      irAVista("encuesta");
    });

    // Pantalla 5: Facilitador
    dom.btnVerTemasDesdeFacilitador.addEventListener("click", () => {
      dom.kioskAudioEl.pause();
      irAVista("categorias");
    });

    // Pantalla 6: Encuesta BIT (1 = Sí, 0 = No)
    dom.btnVotoSi.addEventListener("click", () => cerrarSesionYReiniciar(1, false));
    dom.btnVotoNo.addEventListener("click", () => cerrarSesionYReiniciar(0, false));

    // Salidas seguras inferiores permanentes
    dom.btnVolverInicio.addEventListener("click", () => cerrarSesionYReiniciar(null, true));
    dom.btnPedirAyudaPersona.addEventListener("click", () => {
      if (state.isRecording) detenerGrabacionVoz();
      mostrarDerivacionHumana(false);
    });
  }

  configurarModoKiosco();
  actualizarTextosBilingues();
  enlazarControles();
})();
