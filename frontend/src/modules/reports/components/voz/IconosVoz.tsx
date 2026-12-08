import React from 'react';
export const MicIcon: React.FC<{ size?: number }> = ({ size = 40 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="9" y="2" width="6" height="12" rx="3" />
    <path d="M5 10a7 7 0 0 0 14 0" />
    <line x1="12" y1="17" x2="12" y2="22" />
    <line x1="8" y1="22" x2="16" y2="22" />
  </svg>
);

export const StopIcon: React.FC = () => (
  <svg width={34} height={34} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <rect x="6" y="6" width="12" height="12" rx="2" />
  </svg>
);

const trazo = { fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const };

export const IconoCalendario: React.FC = () => (
  <svg width={18} height={18} viewBox="0 0 24 24" {...trazo} aria-hidden="true" style={{ color: 'var(--tc-primario)' }}>
    <rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" />
  </svg>
);

export const IconoEnviar: React.FC = () => (
  <svg width={18} height={18} viewBox="0 0 24 24" {...trazo} aria-hidden="true">
    <path d="M22 2 11 13" /><path d="m22 2-7 20-4-9-9-4 20-7z" />
  </svg>
);
