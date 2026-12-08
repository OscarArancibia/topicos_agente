import { ReactNode } from 'react';

export function CabeceraReporte({ titulo, descripcion, children }: { titulo: string; descripcion: string; children?: ReactNode }) {
  return <header className="tc-cabecera">
    <div>
      <h2 className="tc-subtitulo">{titulo}</h2>
      <p className="tc-texto-sec">{descripcion}</p>
    </div>
    {children && <div className="reporte-acciones">{children}</div>}
  </header>;
}
