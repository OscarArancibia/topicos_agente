import { useEffect, useState } from 'react';
import { LogFilterParams } from '../types/logs.types';
import { SEVERIDADES } from '../utils/formato';

interface Propiedades {
  filtros: LogFilterParams;
  aplicar: (filtros: Partial<LogFilterParams>) => void;
}

const ESPERA_MS = 400;

/** Los textos se envían al backend como parámetros tras una pausa al escribir. */
export function FiltrosLogs({ filtros, aplicar }: Propiedades) {
  const [usuario, cambiarUsuario] = useState(filtros.user || '');
  const [busqueda, cambiarBusqueda] = useState(filtros.search || '');

  useEffect(() => {
    const valor = usuario.trim() || undefined;
    if (valor === filtros.user) return;
    const espera = window.setTimeout(() => aplicar({ user: valor }), ESPERA_MS);
    return () => window.clearTimeout(espera);
  }, [usuario]);

  useEffect(() => {
    const valor = busqueda.trim() || undefined;
    if (valor === filtros.search) return;
    const espera = window.setTimeout(() => aplicar({ search: valor }), ESPERA_MS);
    return () => window.clearTimeout(espera);
  }, [busqueda]);

  return <div className="logs-filtros" role="search" aria-label="Filtros de registros">
    <select className="tc-campo" aria-label="Filtrar por severidad" value={filtros.severity || ''}
      onChange={e => aplicar({ severity: e.target.value || undefined })}>
      <option value="">Todas las Severidades</option>
      {SEVERIDADES.map(valor => <option key={valor} value={valor}>{valor}</option>)}
    </select>
    <input className="tc-campo logs-campo-usuario" type="search" aria-label="Filtrar por usuario"
      placeholder="Filtrar por usuario..." value={usuario} onChange={e => cambiarUsuario(e.target.value)} />
    <input className="tc-campo logs-campo-busqueda" type="search" aria-label="Buscar en ruta, IP o mensaje"
      placeholder="Buscar ruta, IP o mensaje..." value={busqueda} onChange={e => cambiarBusqueda(e.target.value)} />
  </div>;
}
