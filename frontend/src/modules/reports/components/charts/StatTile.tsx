import React from 'react';

interface StatTileProps {
  label: string;
  value: string;
  hint?: string;
  /** Resalta la cifra con el color primario (indicador de la ventana activa). */
  destacado?: boolean;
}

export const StatTile: React.FC<StatTileProps> = ({ label, value, hint, destacado = false }) => (
  <article className="tc-tarjeta reporte-indicador">
    <span className="tc-etiqueta">{label}</span>
    <span className={`reporte-indicador-valor${destacado ? ' primario' : ''}`}>{value}</span>
    {hint && <span className="tc-pequeno tc-texto-sec">{hint}</span>}
  </article>
);
