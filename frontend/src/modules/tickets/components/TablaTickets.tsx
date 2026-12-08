import { Ticket } from '../types/tickets.types';
import { ETIQUETA_ESTADO, TONO_ESTADO, TONO_PRIORIDAD } from '../utils/etiquetas';

const COLUMNAS = ['ID', 'Fecha/Hora', 'Título', 'Dispositivo', 'Estado', 'Categoría (ML)', 'Prioridad', 'Usuario'];

const fechaCorta = (valor: string) => new Date(valor).toLocaleString('es-BO', {
  timeZone: 'America/La_Paz', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false,
});

export function TablaTickets({ tickets, cargando, total }: { tickets: Ticket[]; cargando: boolean; total: number }) {
  return <div className="tc-tabla-contenedor tickets-tabla" aria-busy={cargando}>
    <div className="tickets-tabla-cabecera">
      <h2 className="tc-titulo-md" id="titulo-historial">Historial de incidentes · horario de Bolivia</h2>
      <span className="tc-pastilla tc-secundario tc-mono">{total} {total === 1 ? 'registro' : 'registros'}</span>
    </div>
    <div className="tickets-tabla-scroll">
      <table className="tc-tabla" aria-labelledby="titulo-historial">
        <thead><tr>{COLUMNAS.map(t => <th scope="col" key={t}>{t}</th>)}</tr></thead>
        <tbody>{!cargando && tickets.map(t => <tr key={t.id}>
          <td className="tc-mono tickets-id">#{t.id}</td>
          <td className="tc-mono tc-texto-sec tc-nowrap">{fechaCorta(t.fechaCreacion)}</td>
          <td className="tickets-titulo"><details><summary>{t.titulo}</summary><p className="tc-pequeno tc-texto-sec">{t.descripcion}</p></details></td>
          <td className="tc-pequeno tc-texto-sec">{t.dispositivoNombre || 'Sin dispositivo'}</td>
          <td><span className={`tc-pastilla ${TONO_ESTADO[t.estado] ?? 'tc-secundario'}`}>{ETIQUETA_ESTADO[t.estado] ?? t.estado}</span></td>
          <td className="tc-mono tickets-categoria">
            {t.categoria ? t.categoria.replace(/_/g, ' ') : <span className="tc-texto-sec">Sin diagnóstico</span>}
            {t.categoria && t.probabilidad !== null && <small className="tc-texto-sec">{(t.probabilidad * 100).toFixed(1)} %</small>}
          </td>
          <td>{t.prioridad
            ? <span className={`tc-pastilla ${TONO_PRIORIDAD[t.prioridad] ?? 'tc-neutro'}`}>{t.prioridad}</span>
            : <span className="tc-pequeno tc-texto-sec">Sin asignar</span>}</td>
          <td className="tc-pequeno tc-texto-sec">{t.usuarioNombre || 'Sin usuario'}</td>
        </tr>)}</tbody>
      </table>
    </div>
    {cargando
      ? <p className="tc-vacio" role="status">Cargando tickets…</p>
      : !tickets.length && <p className="tc-vacio">No se encontraron tickets para estos filtros.</p>}
  </div>;
}
