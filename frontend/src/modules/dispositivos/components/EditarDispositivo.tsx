import { FormEvent, useEffect, useRef, useState } from 'react';
import { DispositivoEstado, DispositivoInventario, EdicionDispositivoPayload, OpcionesDispositivos } from '../types/dispositivos.types';
import { erroresPorCampo, mensajeError } from '../utils/etiquetas';
import { IconoCandado, IconoCerrar } from './IconosDispositivos';

const IPV4 = /^(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}$/;

interface Propiedades {
  dispositivo: DispositivoInventario;
  opciones: OpcionesDispositivos;
  onGuardar: (id: number, cambios: EdicionDispositivoPayload) => Promise<unknown>;
  onCerrar: () => void;
}

const valoresIniciales = (d: DispositivoInventario): EdicionDispositivoPayload => ({
  nombre: d.nombre, estado: d.estado ?? 'OPERATIVO', ip: d.ip ?? '', ubicacion: d.ubicacion ?? '', notas: d.notas ?? '',
});

/** Diálogo modal de edición: nombre, estado, IP, ubicación y notas. MAC y tipo se muestran bloqueados. */
export function EditarDispositivo({ dispositivo, opciones, onGuardar, onCerrar }: Propiedades) {
  const dialogo = useRef<HTMLDialogElement>(null);
  const [datos, cambiarDatos] = useState(() => valoresIniciales(dispositivo));
  const [errores, cambiarErrores] = useState<Record<string, string>>({});
  const [errorGeneral, cambiarErrorGeneral] = useState('');
  const [guardando, cambiarGuardando] = useState(false);
  const iniciales = valoresIniciales(dispositivo);
  // Un equipo sin estado registrado puede guardarse tal cual para fijar su estado inicial
  const hayCambios = !dispositivo.estado || (Object.keys(datos) as (keyof EdicionDispositivoPayload)[]).some(c => datos[c].trim() !== iniciales[c].trim());

  useEffect(() => {
    const elemento = dialogo.current;
    if (elemento && !elemento.open) elemento.showModal();
    return () => elemento?.close();
  }, []);

  const actualizar = (campo: keyof EdicionDispositivoPayload, valor: string) => {
    cambiarDatos(previos => ({ ...previos, [campo]: valor }));
    if (errores[campo]) cambiarErrores(({ [campo]: _, ...resto }) => resto);
  };

  async function guardar(evento: FormEvent) {
    evento.preventDefault();
    cambiarErrorGeneral('');
    const encontrados: Record<string, string> = {};
    if (!datos.nombre.trim()) encontrados.nombre = 'Escribe el nombre del dispositivo.';
    if (datos.ip.trim() && !IPV4.test(datos.ip.trim()) && !datos.ip.includes(':')) encontrados.ip = 'Dirección IP inválida.';
    cambiarErrores(encontrados);
    if (Object.keys(encontrados).length) return;
    cambiarGuardando(true);
    try {
      await onGuardar(dispositivo.id, { ...datos, nombre: datos.nombre.trim(), ip: datos.ip.trim() });
      onCerrar();
    } catch (err) {
      const porCampo = erroresPorCampo(err);
      cambiarErrores(porCampo);
      if (!Object.keys(porCampo).length || porCampo.mac || porCampo.tipo) cambiarErrorGeneral(mensajeError(err, 'No se pudieron guardar los cambios.'));
    } finally {
      cambiarGuardando(false);
    }
  }

  const ayuda = (campo: string) => errores[campo]
    ? <span id={`editar-error-${campo}`} className="dispositivos-error-campo" role="alert">{errores[campo]}</span> : null;
  const atributos = (campo: string) => ({
    'aria-invalid': Boolean(errores[campo]) || undefined,
    'aria-describedby': errores[campo] ? `editar-error-${campo}` : undefined,
  });

  return <dialog ref={dialogo} className="tc-tokens dispositivos-dialogo" aria-labelledby="titulo-editar-dispositivo"
    onCancel={e => { if (guardando) e.preventDefault(); else onCerrar(); }}
    onClick={e => { if (e.target === dialogo.current && !guardando) onCerrar(); }}>
    <form onSubmit={guardar} noValidate className="dispositivos-dialogo-contenido">
      <header>
        <div>
          <span className="tc-eyebrow">Editar equipo</span>
          <h2 id="titulo-editar-dispositivo" className="tc-subtitulo">{dispositivo.nombre}</h2>
        </div>
        <button type="button" className="dispositivos-cerrar" aria-label="Cerrar" onClick={onCerrar} disabled={guardando}><IconoCerrar /></button>
      </header>

      <fieldset disabled={guardando}>
        <div className="dispositivos-campo">
          <label className="tc-etiqueta" htmlFor="editar-nombre">Nombre del dispositivo</label>
          <input id="editar-nombre" className="tc-campo" maxLength={100} value={datos.nombre}
            onChange={e => actualizar('nombre', e.target.value)} {...atributos('nombre')} autoFocus />
          {ayuda('nombre')}
        </div>
        <div className="dispositivos-par">
          <div className="dispositivos-campo">
            <label className="tc-etiqueta" htmlFor="editar-estado">Estado</label>
            <select id="editar-estado" className="tc-campo" value={datos.estado} onChange={e => actualizar('estado', e.target.value as DispositivoEstado)}>
              {opciones.estados.map(e => <option key={e.valor} value={e.valor}>{e.etiqueta}</option>)}
            </select>
            {!dispositivo.estado && <span className="tc-pequeno tc-texto-sec">Este equipo aún no tenía estado registrado.</span>}
          </div>
          <div className="dispositivos-campo">
            <label className="tc-etiqueta" htmlFor="editar-ip">Dirección IP</label>
            <input id="editar-ip" className="tc-campo tc-mono" inputMode="decimal" placeholder="Sin IP asignada" value={datos.ip}
              onChange={e => actualizar('ip', e.target.value)} {...atributos('ip')} />
            {ayuda('ip')}
          </div>
        </div>
        <div className="dispositivos-par">
          <div className="dispositivos-campo">
            <span className="tc-etiqueta" id="editar-mac-etiqueta">Dirección MAC</span>
            <span className="dispositivos-bloqueado tc-mono" aria-labelledby="editar-mac-etiqueta">
              <IconoCandado />{dispositivo.mac || 'Sin MAC registrada'}</span>
          </div>
          <div className="dispositivos-campo">
            <span className="tc-etiqueta" id="editar-tipo-etiqueta">Tipo de equipo</span>
            <span className="dispositivos-bloqueado" aria-labelledby="editar-tipo-etiqueta">
              <IconoCandado />{dispositivo.tipo || 'Sin tipo'}</span>
          </div>
        </div>
        <div className="dispositivos-campo">
          <label className="tc-etiqueta" htmlFor="editar-ubicacion">Ubicación / Área</label>
          <input id="editar-ubicacion" className="tc-campo" maxLength={100} value={datos.ubicacion}
            onChange={e => actualizar('ubicacion', e.target.value)} {...atributos('ubicacion')} />
          {ayuda('ubicacion')}
        </div>
        <div className="dispositivos-campo">
          <label className="tc-etiqueta" htmlFor="editar-notas">Notas técnicas</label>
          <textarea id="editar-notas" className="tc-campo" rows={3} maxLength={1000} value={datos.notas}
            onChange={e => actualizar('notas', e.target.value)} {...atributos('notas')} />
          {ayuda('notas')}
        </div>
      </fieldset>

      {errorGeneral && <p className="tc-alerta" role="alert">{errorGeneral}</p>}
      <p className="tc-pequeno tc-texto-sec">La MAC identifica el hardware y el tipo clasifica el equipo: no se pueden modificar.</p>

      <footer className="dispositivos-acciones">
        <button type="submit" className="tc-boton tc-boton-primario" disabled={guardando || !hayCambios}>
          {guardando && <span className="tc-spinner" aria-hidden="true" />}{guardando ? 'Guardando…' : 'Guardar cambios'}
        </button>
        <button type="button" className="tc-boton" onClick={onCerrar} disabled={guardando}>Cancelar</button>
      </footer>
    </form>
  </dialog>;
}
