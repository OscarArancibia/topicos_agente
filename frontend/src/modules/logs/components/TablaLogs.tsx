import { AuditLogItem } from '../types/logs.types';
import { fechaLog, duracionLog, TONO_SEVERIDAD } from '../utils/formato';

const COLUMNAS = ['Fecha/Hora', 'Severidad', 'Método', 'Ruta', 'Estado', 'Duración', 'Usuario', 'IP'];
const LENTO_MS = 1000;

export function TablaLogs({ registros, cargando, seleccionado, seleccionar }: {
  registros: AuditLogItem[]; cargando: boolean; seleccionado?: number; seleccionar: (registro: AuditLogItem) => void;
}) {
  return <div className="tc-tabla-contenedor" aria-busy={cargando}>
    <table className="tc-tabla logs-tabla">
      <caption className="tc-oculto">Registros HTTP · horario de Bolivia. Selecciona una fila para ver su detalle.</caption>
      <thead><tr>
        {COLUMNAS.map(titulo => <th key={titulo} scope="col">{titulo}</th>)}
        <th scope="col"><span className="tc-oculto">Detalle</span></th>
      </tr></thead>
      <tbody>{registros.map(r => {
        const activo = seleccionado === r.id;
        return <tr key={r.id} className={activo ? 'logs-seleccionado' : ''}>
          <td className="tc-mono tc-texto-sec tc-nowrap">{fechaLog(r.timestamp)}</td>
          <td><span className={`tc-pastilla tc-mono tc-recta ${TONO_SEVERIDAD[r.severity] ?? 'tc-neutro'}`}>{r.severity}</span></td>
          <td className={`tc-mono${r.method === 'GET' ? '' : ' logs-metodo'}`}>{r.method}</td>
          <td className="tc-mono logs-ruta">{r.path}</td>
          <td className={`tc-mono${r.status_code >= 400 ? ' logs-estado-error' : ''}`}>{r.status_code}</td>
          <td className={`tc-mono tc-nowrap ${r.duration_ms >= LENTO_MS ? 'logs-lento' : 'tc-texto-sec'}`}>{duracionLog(r.duration_ms)}</td>
          <td className="tc-pequeno">{r.user_identifier || <span className="tc-texto-sec">Sin usuario</span>}</td>
          <td className="tc-mono tc-texto-sec">{r.ip_address || 'Sin IP'}</td>
          <td><button type="button" className="logs-ver" aria-expanded={activo}
            aria-label={`Ver detalle del registro ${r.id}`} onClick={() => seleccionar(r)}>Ver</button></td>
        </tr>;
      })}</tbody>
    </table>
    {cargando && !registros.length && <p className="tc-vacio" role="status">Consultando registros…</p>}
    {!cargando && !registros.length && <p className="tc-vacio">No se encontraron registros con esos filtros.</p>}
  </div>;
}
