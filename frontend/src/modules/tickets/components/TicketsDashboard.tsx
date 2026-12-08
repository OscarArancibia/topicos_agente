import { Link } from 'react-router-dom';
import { useTickets } from '../hooks/useTickets';
import { TicketForm } from './TicketForm';
import { FiltrosTickets } from './FiltrosTickets';
import { TablaTickets } from './TablaTickets';
import { PaginacionTickets } from './PaginacionTickets';
import '@/shared/styles/tema-claro.css';
import '../styles/tickets.css';

const IconoRefrescar = ({ girando }: { girando: boolean }) => (
  <svg className={girando ? 'tickets-girando' : undefined} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ color: 'var(--tc-primario)' }}>
    <path d="M20 11a8 8 0 1 0-2.3 5.7" /><path d="M20 4v7h-7" />
  </svg>
);

export function TicketsDashboard() {
  const datos = useTickets();
  return <div className="tema-claro tickets-pagina">
    <header className="tc-cabecera">
      <div>
        <span className="tc-eyebrow">Mi Red / Operaciones</span>
        <h1 className="tc-titulo">Gestión de Tickets e Incidentes</h1>
        <p className="tc-texto-sec">Registra fallas en lenguaje natural para clasificación automática y consulta el historial en tiempo real.</p>
      </div>
      <div className="tickets-acciones">
        <Link to="/dispositivos" className="tc-boton">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"
            aria-hidden="true" style={{ color: 'var(--tc-primario)' }}><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></svg>
          Registrar dispositivo
        </Link>
        <button type="button" className="tc-boton" disabled={datos.loading} onClick={datos.refresh}>
          <IconoRefrescar girando={datos.loading} />{datos.loading ? 'Actualizando…' : 'Refrescar'}
        </button>
      </div>
    </header>
    <div className="tickets-columnas">
      <TicketForm dispositivos={datos.dispositivos} onSubmit={datos.createTicket} />
      <section className="tickets-historial" aria-label="Historial de incidentes">
        <FiltrosTickets datos={datos} />
        {datos.error
          ? <p className="tc-alerta" role="alert">{datos.error}</p>
          : <><TablaTickets tickets={datos.tickets} cargando={datos.loading} total={datos.totalElements} />
            <PaginacionTickets datos={datos} /></>}
      </section>
    </div>
  </div>;
}
