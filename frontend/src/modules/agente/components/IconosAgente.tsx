const base = { width: 16, height: 16, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true };

export const IconoCandado = () => (
  <svg {...base}><rect x="5" y="11" width="14" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></svg>
);

export const IconoEnviar = () => (
  <svg {...base} width={18} height={18}><path d="M4 4l16 8-16 8 3-8-3-8z" /><path d="M7 12h13" /></svg>
);
