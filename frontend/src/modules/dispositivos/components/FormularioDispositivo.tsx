import { FormEvent, useState } from 'react';
import { DispositivoEstado, OpcionesDispositivos, RegistroDispositivoPayload } from '../types/dispositivos.types';
import { erroresPorCampo, mensajeError } from '../utils/etiquetas';
import { IconoAgregar, IconoRouter } from './IconosDispositivos';

const VACIO: RegistroDispositivoPayload = { nombre: '', tipo: 'Router', estado: 'OPERATIVO', ip: '', mac: '', ubicacion: '', notas: '' };
const IPV4 = /^(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}$/;
const MAC = /^[0-9A-Fa-f]{2}([:-]?)[0-9A-Fa-f]{2}(\1[0-9A-Fa-f]{2}){4}$/;

interface Propiedades {
  opciones: OpcionesDispositivos;
  onRegistrar: (datos: RegistroDispositivoPayload) => Promise<unknown>;
}

export function FormularioDispositivo({ opciones, onRegistrar }: Propiedades) {
  const [datos, cambiarDatos] = useState<RegistroDispositivoPayload>(VACIO);
  const [errores, cambiarErrores] = useState<Record<string, string>>({});
  const [enviando, cambiarEnvio] = useState(false);
  const [mensaje, cambiarMensaje] = useState('');
  const [errorGeneral, cambiarErrorGeneral] = useState('');
  const tipos = opciones.tiposRegistro.length ? opciones.tiposRegistro : [VACIO.tipo];

  const actualizar = (campo: keyof RegistroDispositivoPayload, valor: string) => {
    cambiarDatos(previos => ({ ...previos, [campo]: valor }));
    if (errores[campo]) cambiarErrores(({ [campo]: _, ...resto }) => resto);
  };

  // Validación inmediata en el cliente; el backend vuelve a validar y comprueba duplicados
  const validar = (): Record<string, string> => {
    const encontrados: Record<string, string> = {};
    if (!datos.nombre.trim()) encontrados.nombre = 'Escribe el nombre del dispositivo.';
    if (datos.ip.trim() && !IPV4.test(datos.ip.trim()) && !datos.ip.includes(':')) encontrados.ip = 'Dirección IP inválida.';
    if (datos.mac.trim() && !MAC.test(datos.mac.trim())) encontrados.mac = 'Formato de MAC inválido. Usa 00:1A:2B:3C:4D:5E.';
    return encontrados;
  };

  async function enviar(evento: FormEvent) {
    evento.preventDefault();
    cambiarMensaje(''); cambiarErrorGeneral('');
    const encontrados = validar();
    cambiarErrores(encontrados);
    if (Object.keys(encontrados).length) return;
    cambiarEnvio(true);
    try {
      await onRegistrar({ ...datos, nombre: datos.nombre.trim(), ip: datos.ip.trim(), mac: datos.mac.trim() });
      cambiarMensaje(`Dispositivo "${datos.nombre.trim()}" registrado. Ya está disponible para asociarlo a tickets.`);
      cambiarDatos(VACIO);
    } catch (err) {
      const porCampo = erroresPorCampo(err);
      cambiarErrores(porCampo);
      if (!Object.keys(porCampo).length) cambiarErrorGeneral(mensajeError(err, 'No se pudo registrar el dispositivo.'));
    } finally {
      cambiarEnvio(false);
    }
  }

  const limpiar = () => { cambiarDatos(VACIO); cambiarErrores({}); cambiarMensaje(''); cambiarErrorGeneral(''); };

  const ayuda = (campo: string) => errores[campo]
    ? <span id={`error-${campo}`} className="dispositivos-error-campo" role="alert">{errores[campo]}</span> : null;
  const atributos = (campo: string) => ({
    'aria-invalid': Boolean(errores[campo]) || undefined,
    'aria-describedby': errores[campo] ? `error-${campo}` : undefined,
  });

  return <section className="tc-tarjeta dispositivos-formulario" aria-labelledby="titulo-formulario-dispositivo">
    <header>
      <div>
        <span className="tc-eyebrow">Nuevo equipo</span>
        <h2 id="titulo-formulario-dispositivo" className="tc-subtitulo">Datos del dispositivo</h2>
      </div>
      <span className="dispositivos-icono-cabecera"><IconoRouter /></span>
    </header>
    <form onSubmit={enviar} noValidate>
      <fieldset disabled={enviando}>
        <div className="dispositivos-campo">
          <label className="tc-etiqueta" htmlFor="disp-nombre">Nombre del dispositivo</label>
          <input id="disp-nombre" className="tc-campo" maxLength={100} placeholder="ej. Router Cisco RV340"
            value={datos.nombre} onChange={e => actualizar('nombre', e.target.value)} {...atributos('nombre')} />
          {ayuda('nombre')}
        </div>
        <div className="dispositivos-par">
          <div className="dispositivos-campo">
            <label className="tc-etiqueta" htmlFor="disp-tipo">Tipo de equipo</label>
            <select id="disp-tipo" className="tc-campo" value={datos.tipo} onChange={e => actualizar('tipo', e.target.value)} {...atributos('tipo')}>
              {tipos.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
            {ayuda('tipo')}
          </div>
          <div className="dispositivos-campo">
            <label className="tc-etiqueta" htmlFor="disp-estado">Estado inicial</label>
            <select id="disp-estado" className="tc-campo" value={datos.estado} onChange={e => actualizar('estado', e.target.value as DispositivoEstado)}>
              {(opciones.estados.length ? opciones.estados : [{ valor: 'OPERATIVO' as const, etiqueta: 'Operativo' }])
                .map(e => <option key={e.valor} value={e.valor}>{e.etiqueta}</option>)}
            </select>
          </div>
        </div>
        <div className="dispositivos-par">
          <div className="dispositivos-campo">
            <label className="tc-etiqueta" htmlFor="disp-ip">Dirección IP</label>
            <input id="disp-ip" className="tc-campo tc-mono" inputMode="decimal" placeholder="192.168.10.1"
              value={datos.ip} onChange={e => actualizar('ip', e.target.value)} {...atributos('ip')} />
            {ayuda('ip')}
          </div>
          <div className="dispositivos-campo">
            <label className="tc-etiqueta" htmlFor="disp-mac">Dirección MAC</label>
            <input id="disp-mac" className="tc-campo tc-mono" maxLength={17} placeholder="00:1A:2B:3C:4D:5E"
              value={datos.mac} onChange={e => actualizar('mac', e.target.value)} {...atributos('mac')} />
            {ayuda('mac')}
          </div>
        </div>
        <div className="dispositivos-campo">
          <label className="tc-etiqueta" htmlFor="disp-ubicacion">Ubicación / Área</label>
          <input id="disp-ubicacion" className="tc-campo" maxLength={100} placeholder="ej. Piso 3 · Rack Principal"
            value={datos.ubicacion} onChange={e => actualizar('ubicacion', e.target.value)} {...atributos('ubicacion')} />
          {ayuda('ubicacion')}
        </div>
        <div className="dispositivos-campo">
          <label className="tc-etiqueta" htmlFor="disp-notas">Notas técnicas (opcional)</label>
          <textarea id="disp-notas" className="tc-campo" rows={3} maxLength={1000} placeholder="Firmware, VLAN asignada o detalles de enlace…"
            value={datos.notas} onChange={e => actualizar('notas', e.target.value)} {...atributos('notas')} />
          {ayuda('notas')}
        </div>
        <div className="dispositivos-acciones">
          <button type="submit" className="tc-boton tc-boton-primario">
            {enviando ? <span className="tc-spinner" aria-hidden="true" /> : <IconoAgregar />}
            {enviando ? 'Registrando…' : 'Registrar dispositivo'}
          </button>
          <button type="button" className="tc-boton" onClick={limpiar}>Limpiar</button>
        </div>
      </fieldset>
    </form>
    {errorGeneral && <p className="tc-alerta" role="alert">{errorGeneral}</p>}
    {mensaje && <p className="dispositivos-exito" role="status">{mensaje}</p>}
  </section>;
}
