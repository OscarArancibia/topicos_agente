import { useTickets } from '../hooks/useTickets';

export function PaginacionTickets({ datos }: { datos: ReturnType<typeof useTickets> }) {
  const pagina = datos.filters.page || 1;
  return <footer className="tc-paginacion">
    <span className="tc-pequeno tc-texto-sec">{datos.totalElements} tickets en el resultado filtrado</span>
    <div>
      <button type="button" className="tc-boton" disabled={datos.loading || pagina <= 1} onClick={() => datos.goToPage(pagina - 1)}>Anterior</button>
      <span className="tc-pequeno tc-texto-sec">Página {datos.totalPages ? pagina : 0} de {datos.totalPages}</span>
      <button type="button" className="tc-boton" disabled={datos.loading || pagina >= datos.totalPages} onClick={() => datos.goToPage(pagina + 1)}>Siguiente</button>
    </div>
  </footer>;
}
