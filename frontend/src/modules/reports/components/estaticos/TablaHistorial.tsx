import { Ticket } from '@/modules/tickets/types/tickets.types';
import { ETIQUETA_ESTADO, TONO_ESTADO, TONO_PRIORIDAD } from '@/modules/tickets/utils/etiquetas';

const COLUMNAS = ['ID', 'Fecha/Hora', 'Título', 'Dispositivo', 'Estado', 'Categoría (ML)', 'Prioridad', 'Usuario'];

const fechaCorta = (valor: string) => new Date(valor).toLocaleString('es-BO', {
  timeZone: 'America/La_Paz', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
});

export function TablaHistorial({ tickets, loading }: { tickets: Ticket[]; loading: boolean }) {
  return <div className="tc-tabla-contenedor" aria-busy={loading}>
    <table className="tc-tabla historial-tabla">
      <caption className="tc-oculto">Incidentes registrados · horario de Bolivia</caption>
      <thead><tr>{COLUMNAS.map(titulo => <th key={titulo} scope="col">{titulo}</th>)}</tr></thead>
      <tbody>{tickets.map(t => <tr key={t.id}>
        <td className="tc-mono historial-id">#{t.id}</td>
        <td className="tc-mono tc-texto-sec tc-nowrap">{fechaCorta(t.fechaCreacion)}</td>
        <td className="historial-titulo" title={t.descripcion}>{t.titulo}</td>
        <td className="tc-pequeno tc-texto-sec">{t.dispositivoNombre || 'Sin dispositivo'}</td>
        <td><span className={`tc-pastilla ${TONO_ESTADO[t.estado] ?? 'tc-secundario'}`}>{ETIQUETA_ESTADO[t.estado] ?? t.estado}</span></td>
        <td className="tc-pequeno">
          {t.categoria ? t.categoria.replace(/_/g, ' ') : <span className="tc-texto-sec">Sin diagnóstico</span>}
          {t.categoria && t.probabilidad !== null && <span className="tc-mono tc-texto-sec"> · {(t.probabilidad * 100).toFixed(1)} %</span>}
        </td>
        <td>{t.prioridad
          ? <span className={`tc-pastilla ${TONO_PRIORIDAD[t.prioridad] ?? 'tc-neutro'}`}>{t.prioridad}</span>
          : <span className="tc-pequeno tc-texto-sec">Sin prioridad</span>}</td>
        <td className="tc-pequeno tc-texto-sec">{t.usuarioNombre || 'Sin usuario'}</td>
      </tr>)}</tbody>
    </table>
    {loading
      ? <p role="status" className="tc-vacio">Consultando historial…</p>
      : !tickets.length && <p className="tc-vacio">No hay incidentes para estos filtros.</p>}
  </div>;
}
