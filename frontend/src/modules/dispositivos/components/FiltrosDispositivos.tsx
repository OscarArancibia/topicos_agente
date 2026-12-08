import { useEffect, useState } from 'react';
import { DispositivoEstado, FiltrosDispositivos as Filtros, OpcionesDispositivos } from '../types/dispositivos.types';
import { IconoBuscar } from './IconosDispositivos';

interface Propiedades {
  filtros: Filtros;
  opciones: OpcionesDispositivos;
  actualizar: (cambios: Partial<Filtros>) => void;
}

export function FiltrosDispositivos({ filtros, opciones, actualizar }: Propiedades) {
  // La búsqueda espera una pausa al escribir antes de consultar
  const [busqueda, cambiarBusqueda] = useState(filtros.busqueda || '');
  useEffect(() => {
    const espera = window.setTimeout(() => {
      if ((filtros.busqueda || '') !== busqueda.trim()) actualizar({ busqueda: busqueda.trim() || undefined });
    }, 400);
    return () => window.clearTimeout(espera);
  }, [busqueda]); // eslint-disable-line react-hooks/exhaustive-deps

  return <div className="tc-tarjeta dispositivos-filtros" role="search" aria-label="Filtros de dispositivos">
    <div className="dispositivos-filtro dispositivos-filtro-busqueda">
      <label className="tc-etiqueta" htmlFor="buscar-dispositivo">Buscar equipo</label>
      <div className="dispositivos-busqueda">
        <IconoBuscar />
        <input id="buscar-dispositivo" className="tc-campo" type="search" placeholder="Nombre, IP o ubicación…"
          value={busqueda} onChange={e => cambiarBusqueda(e.target.value)} />
      </div>
    </div>
    <div className="dispositivos-filtro">
      <label className="tc-etiqueta" htmlFor="filtro-tipo-dispositivo">Tipo</label>
      <select id="filtro-tipo-dispositivo" className="tc-campo" value={filtros.tipo || ''} onChange={e => actualizar({ tipo: e.target.value || undefined })}>
        <option value="">Todos</option>
        {opciones.tipos.map(t => <option key={t} value={t}>{t}</option>)}
      </select>
    </div>
    <div className="dispositivos-filtro">
      <label className="tc-etiqueta" htmlFor="filtro-estado-dispositivo">Estado</label>
      <select id="filtro-estado-dispositivo" className="tc-campo" value={filtros.estado || ''}
        onChange={e => actualizar({ estado: (e.target.value || undefined) as DispositivoEstado | undefined })}>
        <option value="">Todos</option>
        {opciones.estados.map(e => <option key={e.valor} value={e.valor}>{e.etiqueta}</option>)}
      </select>
    </div>
  </div>;
}
