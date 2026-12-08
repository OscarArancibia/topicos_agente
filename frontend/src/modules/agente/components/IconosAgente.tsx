const base = { width: 16, height: 16, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true };

export const IconoCandado = () => (
  <svg {...base}><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg>
);

export const IconoEnviar = () => (
  <svg {...base} width={18} height={18}><path d="M4 4l16 8-16 8 3-8-3-8z" /><path d="M7 12h13" /></svg>
);

export const IconoNuevoChat = () => (
  <svg {...base} width={14} height={14}><path d="M12 5v14" /><path d="M5 12h14" /></svg>
);

export const IconoInfo = () => (
  <svg {...base} width={14} height={14}><circle cx="12" cy="12" r="9" /><path d="M12 11v5" /><path d="M12 8h.01" /></svg>
);

export const IconoPasoOk = () => (
  <svg {...base} width={12} height={12}><path d="M5 12l5 5 9-10" /></svg>
);

export const IconoPasoError = () => (
  <svg {...base} width={12} height={12}><path d="M6 6l12 12" /><path d="M18 6L6 18" /></svg>
);

export const IconoPasoOmitido = () => (
  <svg {...base} width={12} height={12}><circle cx="12" cy="12" r="8" /><path d="M8 12h8" /></svg>
);
