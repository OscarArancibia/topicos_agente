import { useHistorialReportes } from '../../hooks/useHistorialReportes';
import { etiquetaEstado } from '@/modules/tickets/utils/etiquetas';

type Historial = ReturnType<typeof useHistorialReportes>;

export function FiltrosHistorial({ datos }: { datos: Historial }) {
  const { filters, opciones, updateFilters } = datos;
  const hayFiltros = Boolean(filters.estado || filters.prioridad || filters.fechaInicio || filters.fechaFin);
  return <div className="tc-tarjeta tc-barra-filtros" role="search" aria-label="Filtros del historial">
    <select className="tc-campo" aria-label="Filtrar por estado" value={filters.estado || ''}
      onChange={e => updateFilters({ estado: e.target.value || undefined })}>
      <option value="">Todos los estados</option>
      {opciones.estados.map(valor => <option key={valor} value={valor}>{etiquetaEstado(valor)}</option>)}
    </select>
    <select className="tc-campo" aria-label="Filtrar por prioridad" value={filters.prioridad || ''}
      onChange={e => updateFilters({ prioridad: e.target.value || undefined })}>
      <option value="">Todas las prioridades</option>
      {opciones.prioridades.map(valor => <option key={valor} value={valor}>{valor}</option>)}
    </select>
    <label className="tc-etiqueta">Desde
      <input className="tc-campo" type="date" value={filters.fechaInicio || ''} max={filters.fechaFin}
        onChange={e => updateFilters({ fechaInicio: e.target.value || undefined })} />
    </label>
    <label className="tc-etiqueta">Hasta
      <input className="tc-campo" type="date" value={filters.fechaFin || ''} min={filters.fechaInicio}
        onChange={e => updateFilters({ fechaFin: e.target.value || undefined })} />
    </label>
    {hayFiltros && <button type="button" className="tc-boton"
      onClick={() => updateFilters({ estado: undefined, prioridad: undefined, fechaInicio: undefined, fechaFin: undefined })}>
      Limpiar filtros</button>}
  </div>;
}
