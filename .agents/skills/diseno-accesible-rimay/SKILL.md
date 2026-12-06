---
name: diseno-accesible-rimay
description: >-
  Diseña, implementa y audita interfaces táctiles ultra-accesibles para el kiosco bilingüe Rimay
  (Quechua Wanka y Español) y módulos de orientación en salud dirigidos a personas con baja adopción
  tecnológica. Úsala siempre que el usuario pida crear, maquetar, mejorar o revisar pantallas,
  componentes React/Tailwind/CSS, flujos UI/UX, tarjetas de respuesta o mensajes instructivos para
  Rimay, con frases como "diseña la pantalla de...", "haz la interfaz más accesible", "crea el
  componente de respuesta" o "revisa esta vista para adultos mayores".
---

# diseno-accesible-rimay

## Resumen
Esta skill garantiza que cada pantalla, componente y mensaje de la interfaz de Rimay sea comprensible al instante para personas con baja adopción tecnológica y baja alfabetización digital en un kiosco táctil de salud. Prioriza baja carga cognitiva, pantallas limpias sin saturación y presentación visual de todas las instrucciones en listas paso a paso.

## Cuándo usar esta skill
- Al diseñar o maquetar cualquier pantalla del kiosco Rimay (inicio, consentimiento, categorías, escucha de voz, respuesta o derivación).
- Al crear componentes en React, Tailwind CSS, HTML o prototipos visuales para usuarios con poca experiencia digital.
- Al redactar o formatear respuestas administrativas (citas, horarios, ubicaciones, documentos y SIS) para mostrarlas en pantalla.
- Al auditar o simplificar una interfaz existente que tenga demasiados textos, botones o íconos.

## Pasos y reglas de diseño

### 1. Reducir la carga cognitiva (cero saturación)
Los usuarios con poca experiencia tecnológica se bloquean cuando ven muchas opciones a la vez. Mantén cada vista enfocada en una sola acción principal.

- Limita cada pantalla a una sola decisión o tarea principal mediante un flujo lineal paso a paso.
- Muestra como máximo 3 a 5 botones de acción principal por vista; evita menús anidados, barras laterales, menús hamburguesa y carruseles ocultos.
- Conserva al menos un 35 % de espacio en blanco (márgenes amplios y separación clara entre bloques) para dar descanso visual.
- Coloca como máximo 1 ícono simple y reconocible por botón o tarjeta, siempre acompañado de una etiqueta corta de 2 a 4 palabras. Nunca uses íconos decorativos sin función ni íconos solos sin texto.
- Evita el scroll vertical largo en pantallas de kiosco; si el contenido no cabe de forma limpia, divídelo en pantallas secuenciales con botones grandes de "Siguiente" y "Atrás".

### 2. Presentar todas las instrucciones como listas visuales (prohibido texto plano)
Los bloques de texto corrido cansan y confunden en una sala de espera. Toda guía, requisito o procedimiento debe ser escaneable en segundos.

- Transforma obligatoriamente cualquier instrucción, trámite o conjunto de indicaciones en una lista visual estructurada de pasos numerados o tarjetas con viñetas claras.
- Nunca renderices párrafos largos ni texto plano continuo (máximo 1 o 2 líneas cortas por paso, alrededor de 10 a 14 palabras por ítem).
- Usa insignias numéricas grandes y visibles (1, 2, 3) con alto contraste en el borde izquierdo de cada paso, acompañadas de un título breve en negrita y una línea corta de detalle.
- Destaca visualmente con negrita o etiquetas tipo chip los datos clave que el usuario debe recordar (nombre de ventanilla, horario, documento o ubicación).
- Muestra un máximo de 3 a 4 pasos por pantalla para mantener claridad y tamaño de letra grande.

### 3. Garantizar ergonomía táctil y legibilidad en kiosco (pantalla de 15")
Las pantallas táctiles públicas suelen usarse de pie, con prisa o por adultos mayores con vista cansada o menor precisión motriz.

- Define áreas táctiles grandes: mínimo `64px` a `80px` de alto (`min-h-[72px]`) para botones principales, con una separación mínima de `16px` (`gap-4`) entre controles para evitar toques accidentales.
- Emplea tipografía sans-serif limpia y de gran tamaño: títulos principales entre `28px` y `34px`, ítems de lista e instrucciones entre `20px` y `24px`, y texto de botones en `20px` o más en negrita. No uses texto menor a `16px`.
- Aplica contraste alto (estándar WCAG AAA >= 7:1 en textos): fondo claro neutro (por ejemplo `#F8FAFC`), texto principal muy oscuro (`#0F172A`), color primario institucional de salud (verde oscuro accesible `#0F6B4A`), un segundo color cálido distinguible para Quechua Wanka y ámbar/rojo únicamente para alertas o ayuda urgente.
- Proporciona retroalimentación visual inmediata en cada interacción (cambio claro de fondo/borde al pulsar, indicador animado simple de "Escuchando..." al hablar) sin depender de efectos hover, ya que no existen en pantallas táctiles.

### 4. Asegurar inclusión bilingüe, multimodal y red de seguridad humana
Ningún usuario debe quedar atrapado si no quiere hablar frente a otros o si el sistema no entiende su consulta.

- Ubica el selector de idioma (Español / Quechua Wanka) de forma prominente en el inicio y accesible en la cabecera para cambiar en cualquier momento.
- Ofrece siempre una ruta 100 % táctil alternativa al micrófono (botones grandes de las 5 categorías: Citas, Horarios, Ubicaciones, Documentos y SIS) para entornos ruidosos o usuarios que prefieran no hablar.
- Incluye controles claros de audio en toda pantalla de respuesta: botón grande de "Repetir audio" y opción de "Hablar más lento".
- Mantén siempre visibles en la zona inferior dos salidas seguras: "Volver al inicio" y "Pedir ayuda a una persona" (derivación a facilitador).
- Antes de activar el micrófono, presenta un aviso breve de privacidad bilingüe (Ley N.° 29733) con dos botones claros: aceptar uso temporal de voz o continuar solo tocando opciones. Nunca pidas DNI, nombres ni datos clínicos.

## Patrón obligatorio para instrucciones paso a paso
Al generar componentes de respuesta (por ejemplo en React + Tailwind o HTML/CSS equivalente), estructura las instrucciones con este patrón visual en lugar de un `<p>` plano:

```jsx
<ol className="space-y-4">
  {pasos.map((paso, index) => (
    <li
      key={index}
      className="flex items-start gap-4 rounded-2xl border-2 border-slate-200 bg-white p-5 shadow-sm"
    >
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-emerald-700 text-2xl font-bold text-white">
        {index + 1}
      </span>
      <div className="space-y-1">
        <h3 className="text-xl font-bold text-slate-900">{paso.titulo}</h3>
        <p className="text-lg leading-snug text-slate-700">{paso.detalle}</p>
      </div>
    </li>
  ))}
</ol>
```

## Lista de verificación antes de entregar
Comprueba cada punto antes de dar por terminada cualquier pantalla o componente:

- [ ] No existe ninguna instrucción o explicación de trámite escrita en párrafo plano; todo está estructurado en lista visual numerada o tarjetas de pasos cortos.
- [ ] La pantalla tiene como máximo 5 botones principales y suficiente espacio en blanco (>= 35 %) sin saturación de íconos ni textos secundarios.
- [ ] Todos los botones táctiles tienen al menos `64px` de alto (`72px` en principales) con separación mínima de `16px`, y los textos de lectura superan los `20px` (ningún texto menor a `16px`).
- [ ] Existen botones visibles de cambio de idioma, ruta táctil sin micrófono, "Volver al inicio", "Pedir ayuda a una persona" y (en pantallas de respuesta) "Repetir audio" y "Hablar más lento".
- [ ] No se solicitan datos personales (DNI, nombre, historia clínica) ni se ofrecen funciones médicas o de diagnóstico.

## Errores frecuentes (Gotchas)
- **Saturar con "ayuda" innecesaria:** agregar subtítulos largos, notas al pie o múltiples íconos por tarjeta empeora la comprensión. Elimina todo texto que no ayude a tomar la decisión inmediata.
- **Usar texto plano devuelto por el backend:** si la base de datos guarda una respuesta en un solo bloque de texto, sepárala en un arreglo de pasos (`pasos: [{ titulo, detalle }]`) antes de mostrarla en la interfaz.
- **Diseñar como web de escritorio:** evita encabezados con múltiples pestañas, enlaces pequeños subrayados, campos de búsqueda abiertos obligatorios o interacciones que dependan de hover o doble clic.
- **Olvidar el límite de intentos por voz:** si tras 2 intentos por voz la confianza es baja, cambia automáticamente a las tarjetas táctiles grandes o destaca el botón de llamar a un facilitador en lugar de mostrar un mensaje técnico de error.
