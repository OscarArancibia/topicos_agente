import { useEffect, useState } from 'react';
import { useTickets } from '../hooks/useTickets';
import { etiquetaEstado } from '../utils/etiquetas';

type DatosTickets = ReturnType<typeof useTickets>;

export function FiltrosTickets({ datos }: { datos: DatosTickets }) {
  const { filters, updateFilters, opciones } = datos;
  // La categoría se escribe libremente: se espera una pausa antes de consultar
  const [categoria, cambiarCategoria] = useState(filters.categoria || '');
  useEffect(() => {
    const espera = window.setTimeout(() => {
      if ((filters.categoria || '') !== categoria.trim()) updateFilters({ categoria: categoria.trim() || undefined });
    }, 400);
    return () => window.clearTimeout(espera);
  }, [categoria]); // eslint-disable-line react-hooks/exhaustive-deps

  const hayFiltros = Boolean(categoria || filters.prioridad || filters.estado || filters.fechaInicio || filters.fechaFin);
  const limpiar = () => {
    cambiarCategoria('');
    updateFilters({ categoria: undefined, prioridad: undefined, estado: undefined, fechaInicio: undefined, fechaFin: undefined });
  };

  return <div className="tc-tarjeta tickets-filtros" role="search" aria-label="Filtros del historial">
    <div className="tickets-filtro tickets-filtro-categoria">
      <label className="tc-etiqueta" htmlFor="filtro-categoria">Categoría</label>
      <input id="filtro-categoria" className="tc-campo" placeholder="Categoría…" value={categoria} onChange={e => cambiarCategoria(e.target.value)} />
    </div>
    <div className="tickets-filtro">
      <label className="tc-etiqueta" htmlFor="filtro-prioridad">Prioridad</label>
      <select id="filtro-prioridad" className="tc-campo" value={filters.prioridad || ''} onChange={e => updateFilters({ prioridad: e.target.value || undefined })}>
        <option value="">Todas</option>{opciones.prioridades.map(v => <option key={v} value={v}>{v}</option>)}
      </select>
    </div>
    <div className="tickets-filtro">
      <label className="tc-etiqueta" htmlFor="filtro-estado">Estado</label>
      <select id="filtro-estado" className="tc-campo" value={filters.estado || ''} onChange={e => updateFilters({ estado: e.target.value || undefined })}>
        <option value="">Todos</option>{opciones.estados.map(v => <option key={v} value={v}>{etiquetaEstado(v)}</option>)}
      </select>
    </div>
    <div className="tickets-filtro">
      <label className="tc-etiqueta" htmlFor="filtro-desde">Desde</label>
      <input id="filtro-desde" className="tc-campo" type="date" max={filters.fechaFin} value={filters.fechaInicio || ''}
        onChange={e => updateFilters({ fechaInicio: e.target.value || undefined })} />
    </div>
    <div className="tickets-filtro">
      <label className="tc-etiqueta" htmlFor="filtro-hasta">Hasta</label>
      <input id="filtro-hasta" className="tc-campo" type="date" min={filters.fechaInicio} value={filters.fechaFin || ''}
        onChange={e => updateFilters({ fechaFin: e.target.value || undefined })} />
    </div>
    <button type="button" className="tc-boton tickets-limpiar" disabled={!hayFiltros} onClick={limpiar}>Limpiar</button>
  </div>;
}
