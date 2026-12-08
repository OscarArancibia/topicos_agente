import React from 'react';

const Svg: React.FC<{ size?: number; children: React.ReactNode }> = ({ size = 18, children }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>
);

export const IconoVolver = () => <Svg><path d="M19 12H5" /><path d="m12 19-7-7 7-7" /></Svg>;
export const IconoRouter = () => <Svg size={22}><rect x="2" y="13" width="20" height="8" rx="2" /><path d="M6 17h.01M10 17h.01" /><path d="M15 13V9" /><path d="M11.5 6.5a5 5 0 0 1 7 0" /><path d="M9 4a8.5 8.5 0 0 1 12 0" /></Svg>;
export const IconoAgregar = () => <Svg><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></Svg>;
export const IconoBuscar = () => <Svg><circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" /></Svg>;
