import { useState, FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { CreateTicketPayload, Dispositivo } from '../types/tickets.types';

interface Propiedades { dispositivos: Dispositivo[]; onSubmit: (datos: CreateTicketPayload) => Promise<string | null>; }

const IconoRegistrar = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <rect x="3" y="4" width="18" height="16" rx="2" /><path d="m8 12 3 3 5-6" />
  </svg>
);

export function TicketForm({ dispositivos, onSubmit }: Propiedades) {
  const [titulo, cambiarTitulo] = useState('');
  const [descripcion, cambiarDescripcion] = useState('');
  const [dispositivo, cambiarDispositivo] = useState('');
  const [enviando, cambiarEnvio] = useState(false);
  const [error, cambiarError] = useState('');
  const [mensaje, cambiarMensaje] = useState('');
  const longitud = descripcion.trim().length;

  async function enviar(evento: FormEvent) {
    evento.preventDefault(); cambiarError(''); cambiarMensaje('');
    if (longitud < 10 || longitud > 2000 || !titulo.trim() || !dispositivo) {
      cambiarError('Completa el título, selecciona un dispositivo y escribe una descripción de 10 a 2000 caracteres.'); return;
    }
    cambiarEnvio(true);
    try {
      const fallo = await onSubmit({ titulo: titulo.trim(), descripcion: descripcion.trim(), dispositivoId: Number(dispositivo) });
      if (fallo) cambiarError(fallo);
      else { cambiarTitulo(''); cambiarDescripcion(''); cambiarDispositivo(''); cambiarMensaje('Ticket registrado. Ya puedes consultarlo en el historial.'); }
    } catch { cambiarError('No se pudo registrar el ticket. Intenta nuevamente.'); }
    finally { cambiarEnvio(false); }
  }

  return <aside className="tc-tarjeta tickets-formulario">
    <header>
      <span className="tc-eyebrow">Nuevo reporte</span>
      <h2 className="tc-subtitulo">Reportar incidente</h2>
    </header>
    <form onSubmit={enviar}>
      <fieldset disabled={enviando}>
        <div className="tickets-campo">
          <label className="tc-etiqueta" htmlFor="ticket-titulo">Título</label>
          <input id="ticket-titulo" className="tc-campo" required maxLength={255} placeholder="Título del incidente"
            value={titulo} onChange={e => cambiarTitulo(e.target.value)} />
        </div>
        <div className="tickets-campo">
          <label className="tc-etiqueta" htmlFor="ticket-dispositivo">Dispositivo</label>
          <select id="ticket-dispositivo" className="tc-campo" required value={dispositivo} onChange={e => cambiarDispositivo(e.target.value)}>
            <option value="">Selecciona un dispositivo</option>
            {dispositivos.map(d => <option key={d.id} value={d.id}>{d.nombre}{d.ubicacion ? ` — ${d.ubicacion}` : ''}</option>)}
          </select>
          {!dispositivos.length && <span className="tc-pequeno tc-texto-sec">No hay dispositivos disponibles. <Link to="/dispositivos" className="tickets-enlace">Registra uno</Link> para poder reportar incidentes.</span>}
        </div>
        <div className="tickets-campo">
          <label className="tc-etiqueta" htmlFor="ticket-descripcion">Descripción</label>
          <textarea id="ticket-descripcion" className="tc-campo" rows={5} required minLength={10} maxLength={2000} value={descripcion}
            onChange={e => cambiarDescripcion(e.target.value)} placeholder="Describe los síntomas de la falla en lenguaje natural…" />
          <span className={`tc-mono ${longitud > 0 && longitud < 10 ? 'tickets-contador-corto' : 'tc-texto-sec'}`} aria-live="polite">
            {longitud} / 2000 caracteres (mínimo 10)</span>
        </div>
        <button type="submit" className="tc-boton tc-boton-primario tickets-enviar" disabled={!dispositivos.length}>
          {enviando ? <span className="tc-spinner" aria-hidden="true" /> : <IconoRegistrar />}
          {enviando ? 'Registrando…' : 'Registrar ticket'}
        </button>
      </fieldset>
    </form>
    {error && <p className="tc-alerta" role="alert">{error}</p>}
    {mensaje && <p className="tickets-exito" role="status">{mensaje}</p>}
  </aside>;
}
