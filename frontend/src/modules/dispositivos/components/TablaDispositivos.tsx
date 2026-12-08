import { DispositivoInventario } from '../types/dispositivos.types';
import { ETIQUETA_ESTADO_DISPOSITIVO, TONO_ESTADO_DISPOSITIVO } from '../utils/etiquetas';
import { IconoEditar } from './IconosDispositivos';

const COLUMNAS = ['Equipo', 'Tipo', 'IP / MAC', 'Ubicación', 'Estado'];

interface Propiedades {
  dispositivos: DispositivoInventario[];
  cargando: boolean;
  onSeleccionar: (dispositivo: DispositivoInventario) => void;
}

export function TablaDispositivos({ dispositivos, cargando, onSeleccionar }: Propiedades) {
  const total = dispositivos.length;
  return <div className="tc-tabla-contenedor dispositivos-tabla" aria-busy={cargando}>
    <div className="dispositivos-tabla-cabecera">
      <div>
        <h2 className="tc-titulo-md" id="titulo-dispositivos">Dispositivos registrados</h2>
        <p className="tc-pequeno tc-texto-sec">Selecciona un equipo para editarlo.</p>
      </div>
      <span className="tc-pastilla tc-secundario tc-mono">{total} {total === 1 ? 'equipo' : 'equipos'}</span>
    </div>
    <div className="dispositivos-tabla-scroll">
      <table className="tc-tabla" aria-labelledby="titulo-dispositivos">
        <thead><tr>{COLUMNAS.map(c => <th key={c} scope="col">{c}</th>)}</tr></thead>
        <tbody>{!cargando && dispositivos.map(d => <tr key={d.id} className="dispositivos-fila" onClick={() => onSeleccionar(d)}>
          <td className="dispositivos-nombre" title={d.notas || undefined}>
            {/* El botón da acceso por teclado; la fila entera también es clicable */}
            <button type="button" className="dispositivos-editar" onClick={e => { e.stopPropagation(); onSeleccionar(d); }}
              aria-label={`Editar ${d.nombre}`}>
              <span className="tc-titulo-md">{d.nombre}</span><IconoEditar />
            </button>
          </td>
          <td className="tc-pequeno tc-texto-sec">{d.tipo || 'Sin tipo'}</td>
          <td>
            <span className="dispositivos-red">
              <span className="tc-mono dispositivos-ip">{d.ip || '—'}</span>
              <span className="tc-mono tc-texto-sec">{d.mac || '—'}</span>
            </span>
          </td>
          <td className="tc-pequeno tc-texto-sec">{d.ubicacion || 'Sin asignar'}</td>
          <td>{d.estado
            ? <span className={`tc-pastilla ${TONO_ESTADO_DISPOSITIVO[d.estado]}`}>{ETIQUETA_ESTADO_DISPOSITIVO[d.estado]}</span>
            : <span className="tc-pequeno tc-texto-sec">Sin registrar</span>}</td>
        </tr>)}</tbody>
      </table>
    </div>
    {cargando
      ? <p className="tc-vacio" role="status">Cargando dispositivos…</p>
      : !total && <p className="tc-vacio">No hay dispositivos para estos filtros.</p>}
  </div>;
}
