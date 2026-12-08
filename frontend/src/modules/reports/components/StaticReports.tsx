import { useHistorialReportes } from '../hooks/useHistorialReportes';
import { FiltrosHistorial } from './estaticos/FiltrosHistorial';
import { TablaHistorial } from './estaticos/TablaHistorial';
import { PaginacionHistorial } from './estaticos/PaginacionHistorial';
import { IconoPdf, IconoTabla } from './estaticos/IconosHistorial';

export function StaticReports() {
  const datos = useHistorialReportes();
  const desactivado = datos.exporting !== null || datos.loading || !datos.totalElements;
  return <div className="historial">
    <header className="tc-cabecera">
      <div>
        <h2 className="tc-subtitulo">Reportes Estáticos</h2>
        <p className="tc-texto-sec">Historial de incidentes con exportación del resultado filtrado.</p>
      </div>
      <div className="historial-acciones">
        <button type="button" className="tc-boton tc-boton-error" onClick={datos.handlePdf} disabled={desactivado}>
          {datos.exporting === 'pdf' ? <span className="tc-spinner" aria-hidden="true" /> : <IconoPdf />}
          {datos.exporting === 'pdf' ? 'Generando…' : 'Exportar a PDF'}
        </button>
        <button type="button" className="tc-boton tc-boton-exito" onClick={datos.handleCsv} disabled={desactivado}>
          {datos.exporting === 'csv' ? <span className="tc-spinner" aria-hidden="true" /> : <IconoTabla />}
          {datos.exporting === 'csv' ? 'Generando…' : 'Exportar a CSV'}
        </button>
      </div>
    </header>
    <FiltrosHistorial datos={datos} />
    {datos.error
      ? <p className="tc-alerta" role="alert">{datos.error}</p>
      : <><TablaHistorial tickets={datos.tickets} loading={datos.loading} /><PaginacionHistorial datos={datos} /></>}
  </div>;
}
