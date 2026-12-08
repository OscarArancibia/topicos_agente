import { useState } from 'react';
import { useReportMetrics } from '../hooks/useReportData';
import { CabeceraReporte } from './comunes/CabeceraReporte';
import { IndicadoresReportes } from './dashboard/IndicadoresReportes';
import { GraficosReportes } from './dashboard/GraficosReportes';

const IconoRefrescar = ({ girando }: { girando: boolean }) => (
  <svg className={girando ? 'reporte-girando' : undefined} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ color: 'var(--tc-primario)' }}>
    <path d="M20 11a8 8 0 1 0-2.3 5.7" /><path d="M20 4v7h-7" />
  </svg>
);

export function VisualDashboard() {
  const [dias, cambiarDias] = useState(7);
  const { metrics, loading, error, refresh } = useReportMetrics(dias);
  return <div className="reporte-vista" aria-busy={loading}>
    <CabeceraReporte titulo="Dashboard visual" descripcion="Indicadores calculados a partir de los tickets registrados.">
      <label className="tc-etiqueta reporte-ventana" htmlFor="ventana-dashboard">Ventana</label>
      <select id="ventana-dashboard" className="tc-campo" value={dias} onChange={e => cambiarDias(Number(e.target.value))}>
        {[1, 7, 30, 90].map(valor => <option key={valor} value={valor}>{valor === 1 ? 'Último día' : `Últimos ${valor} días`}</option>)}
      </select>
      <button type="button" className="tc-boton" disabled={loading} onClick={refresh}>
        <IconoRefrescar girando={loading} />{loading ? 'Actualizando…' : 'Actualizar'}
      </button>
    </CabeceraReporte>
    {error && <p role="alert" className="tc-alerta">{error}</p>}
    {loading && !metrics && <p role="status" className="tc-tarjeta tc-vacio">Consultando métricas…</p>}
    {metrics && <><IndicadoresReportes metrics={metrics} /><GraficosReportes metrics={metrics} />
      <p className="reporte-pie">Actualizado: {new Date(metrics.generado_en).toLocaleString('es-BO', { timeZone: 'America/La_Paz' })} ·
        La ventana seleccionada se aplica al indicador de incidentes recientes; los demás indicadores muestran el histórico.</p></>}
  </div>;
}
