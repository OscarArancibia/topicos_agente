import { useState } from 'react';
import { useAuditLogs } from '../hooks/useAuditLogs';
import { AuditLogItem } from '../types/logs.types';
import { exportarLogs } from '../utils/exportarLogs';
import { FiltrosLogs } from './FiltrosLogs';
import { ResumenLogs } from './ResumenLogs';
import { TablaLogs } from './TablaLogs';
import { DetalleLog } from './DetalleLog';
import { PaginacionLogs } from './PaginacionLogs';
import '@/shared/styles/tema-claro.css';
import '../styles/logs.css';

const IconoRefrescar = ({ girando }: { girando: boolean }) => (
  <svg className={girando ? 'logs-girando' : undefined} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M20 11a8 8 0 1 0-2.3 5.7" /><path d="M20 4v7h-7" />
  </svg>
);

export function LogsDashboard() {
  const { datos, loading, error, filters, updateFilters, refresh, actualizado } = useAuditLogs();
  const [seleccionado, seleccionar] = useState<AuditLogItem | null>(null);
  function actualizar() { seleccionar(null); refresh(); }
  function aplicar(cambios: Parameters<typeof updateFilters>[0]) { seleccionar(null); updateFilters(cambios); }

  return <div className="tema-claro logs-pagina">
    <header className="tc-cabecera">
      <div>
        <h1 className="tc-titulo">Módulo de Auditoría y Logs</h1>
        <p className="tc-pequeno tc-texto-sec" aria-live="polite">
          {actualizado ? `Última consulta: ${actualizado.toLocaleTimeString('es-BO')}` : 'Consultando registros…'}
        </p>
      </div>
      <div className="logs-acciones">
        <button type="button" className="tc-boton" disabled={loading || !datos?.results.length}
          onClick={() => datos && exportarLogs(datos.results)}>Exportar página (CSV)</button>
        <button type="button" className="tc-boton" disabled={loading} onClick={actualizar}>
          <IconoRefrescar girando={loading} />{loading ? 'Consultando…' : 'Refrescar'}
        </button>
      </div>
    </header>

    <section className="tc-tarjeta logs-barra" aria-label="Filtros y resumen">
      <FiltrosLogs filtros={filters} aplicar={aplicar} />
      <ResumenLogs resumen={datos?.resumen} activa={filters.severity} elegir={severity => aplicar({ severity })} />
    </section>

    {error
      ? <div className="tc-alerta" role="alert"><span>{error}</span>
          <button type="button" className="tc-boton" onClick={actualizar}>Reintentar</button></div>
      : <>
          <TablaLogs registros={datos?.results ?? []} cargando={loading} seleccionado={seleccionado?.id} seleccionar={seleccionar} />
          {seleccionado && <DetalleLog key={seleccionado.id} registro={seleccionado} cerrar={() => seleccionar(null)} />}
          {datos && <PaginacionLogs datos={datos} cargando={loading} cambiar={page => { seleccionar(null); updateFilters({ page }); }} />}
        </>}
  </div>;
}
