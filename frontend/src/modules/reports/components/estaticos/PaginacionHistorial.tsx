import { useHistorialReportes } from '../../hooks/useHistorialReportes';

export function PaginacionHistorial({ datos }: { datos: ReturnType<typeof useHistorialReportes> }) {
  return <footer className="tc-paginacion">
    <div>
      <label className="tc-pequeno tc-texto-sec" htmlFor="historial-filas">Filas por página</label>
      <select id="historial-filas" className="tc-campo" value={datos.filters.size}
        onChange={e => datos.updateFilters({ size: Number(e.target.value) })}>
        {[10, 25, 50].map(valor => <option key={valor} value={valor}>{valor}</option>)}
      </select>
      <span className="tc-pequeno tc-texto-sec">· {datos.totalElements} incidente(s)</span>
    </div>
    <div>
      <button type="button" className="tc-boton" disabled={datos.loading || datos.page <= 1}
        onClick={() => datos.cambiarPagina(datos.page - 1)}>Anterior</button>
      <span className="tc-pequeno tc-texto-sec">Página {datos.totalPages ? datos.page : 0} de {datos.totalPages}</span>
      <button type="button" className="tc-boton" disabled={datos.loading || datos.page >= datos.totalPages}
        onClick={() => datos.cambiarPagina(datos.page + 1)}>Siguiente</button>
    </div>
  </footer>;
}
