import React, { useState } from 'react';

interface ChartCardProps {
  title: string;
  subtitle?: string;
  /** Filas para la vista de tabla accesible. */
  table: { headers: string[]; rows: (string | number)[][] };
  children: React.ReactNode;
}

export const ChartCard: React.FC<ChartCardProps> = ({ title, subtitle, table, children }) => {
  const [showTable, setShowTable] = useState(false);

  return (
    <article className="tc-tarjeta reporte-grafico">
      <header className="reporte-grafico-cabecera">
        <div>
          <h3 className="tc-titulo-md">{title}</h3>
          {subtitle && <p className="tc-pequeno tc-texto-sec">{subtitle}</p>}
        </div>
        <button type="button" className="tc-boton" onClick={() => setShowTable((v) => !v)} aria-pressed={showTable}>
          {showTable ? 'Ver gráfico' : 'Ver tabla'}
        </button>
      </header>

      {showTable ? (
        <div className="tc-tabla-contenedor tc-blanca">
          <table className="tc-tabla tc-compacta">
            <caption className="tc-oculto">{title}</caption>
            <thead><tr>{table.headers.map((h, i) => <th key={h} scope="col" className={i ? 'tc-derecha' : undefined}>{h}</th>)}</tr></thead>
            <tbody>
              {table.rows.map((row, i) => (
                <tr key={i}>{row.map((cell, j) => <td key={j} className={j ? 'tc-mono tc-derecha' : undefined}>{cell}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        children
      )}
    </article>
  );
};
