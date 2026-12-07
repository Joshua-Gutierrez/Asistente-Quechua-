export async function iniciarSesionApi(idiomaInicial) {
  const resp = await fetch("/api/sesiones/iniciar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ idioma_inicial: idiomaInicial }),
  });
  if (!resp.ok) throw new Error("Servidor de base de datos no disponible.");
  return resp.json();
}

export async function registrarConsentimientoApi(codigoSesion, idioma, aceptado) {
  const resp = await fetch("/api/consentimiento", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      codigo_sesion: codigoSesion,
      idioma,
      aceptado,
    }),
  });
  if (!resp.ok) throw new Error("No se pudo guardar la preferencia.");
  return resp.json();
}

export async function obtenerFaqsCategoriaApi(idioma, categoria) {
  const resp = await fetch(
    `/api/faqs?idioma=${encodeURIComponent(idioma)}&categoria=${encodeURIComponent(categoria)}`
  );
  if (!resp.ok) throw new Error("No se pudieron cargar los temas.");
  return resp.json();
}

export async function consultarTactilApi(codigoSesion, idioma, pregunta, faqCodigo) {
  const resp = await fetch("/api/consultar-texto", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      codigo_sesion: codigoSesion,
      idioma,
      pregunta,
      modo_entrada: "tactil",
      faq_codigo_tactil: faqCodigo,
    }),
  });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.detail || "Error en consulta.");
  return data;
}

export async function consultarVozApi(codigoSesion, idioma, blobAudio, velocidad) {
  const fd = new FormData();
  fd.append("codigo_sesion", codigoSesion);
  fd.append("idioma", idioma);
  fd.append("archivo_audio", blobAudio, "voz_ram.webm");
  fd.append("velocidad_respuesta", velocidad);
  fd.append("incluir_audio_base64", "true");

  const resp = await fetch("/api/consultar-voz", { method: "POST", body: fd });
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.detail || "No se pudo procesar el audio.");
  return data;
}

export async function sintetizarAudioApi({ idioma, velocidad, faqCodigo, interaccionId, textoLibre }) {
  const resp = await fetch("/api/tts/sintetizar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      idioma,
      velocidad,
      faq_codigo: faqCodigo,
      interaccion_id: interaccionId,
      texto_libre: !faqCodigo && !interaccionId ? textoLibre : null,
    }),
  });
  if (!resp.ok) return null;
  return resp.blob();
}

export async function finalizarSesionApi(codigoSesion, fueUtilBit) {
  const resp = await fetch("/api/sesiones/finalizar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      codigo_sesion: codigoSesion,
      fue_util: fueUtilBit,
    }),
  });
  return resp.ok ? resp.json() : null;
}
