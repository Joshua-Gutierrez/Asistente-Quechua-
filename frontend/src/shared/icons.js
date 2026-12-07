export const ICONS = {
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

export const TOPIC_COLORS = {
  citas: "#1366b3",
  horarios: "#0f8f80",
  ubicaciones: "#d1631a",
  documentos: "#6a4fc7",
  sis: "#1c8a4f",
  tupa_general: "#1366b3",
};

export const TOPIC_ICONS = {
  citas: "cal",
  horarios: "clock",
  ubicaciones: "pin",
  documentos: "doc",
  sis: "shield",
};

export const TOPICS = ["citas", "horarios", "ubicaciones", "documentos", "sis"];

export const sv = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
export const ic = (name, color = "") =>
  `<span class="ico"${color ? ` style="--c:${color}"` : ""}>${sv(name)}</span>`;
