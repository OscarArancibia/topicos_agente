import { RespuestaLogs } from '../types/logs.types';

export function PaginacionLogs({ datos, cargando, cambiar }: {
  datos: RespuestaLogs; cargando: boolean; cambiar: (pagina: number) => void;
}) {
  return <footer className="tc-paginacion">
    <span className="tc-pequeno tc-texto-sec">{datos.count} registro(s)</span>
    <div>
      <button type="button" className="tc-boton" disabled={cargando || !datos.previous}
        onClick={() => cambiar(datos.current_page - 1)}>Anterior</button>
      <span className="tc-pequeno tc-texto-sec">Página {datos.current_page} de {datos.total_pages || 1}</span>
      <button type="button" className="tc-boton" disabled={cargando || !datos.next}
        onClick={() => cambiar(datos.current_page + 1)}>Siguiente</button>
    </div>
  </footer>;
}
