import { Link } from 'react-router-dom';
import { useDispositivos } from '../hooks/useDispositivos';
import { FormularioDispositivo } from './FormularioDispositivo';
import { FiltrosDispositivos } from './FiltrosDispositivos';
import { TablaDispositivos } from './TablaDispositivos';
import { IconoVolver } from './IconosDispositivos';
import '@/shared/styles/tema-claro.css';
import '../styles/dispositivos.css';

export function DispositivosDashboard() {
  const datos = useDispositivos();
  return <div className="tema-claro dispositivos-pagina">
    <header className="tc-cabecera">
      <div>
        <span className="tc-eyebrow">Mi Red / Inventario de Equipos</span>
        <h1 className="tc-titulo">Registrar Dispositivo</h1>
        <p className="tc-texto-sec">Da de alta equipos de infraestructura para asociarlos a incidentes, tickets y diagnósticos NLP.</p>
      </div>
      <Link to="/tickets" className="tc-boton dispositivos-volver"><IconoVolver />Volver a Tickets</Link>
    </header>
    <div className="dispositivos-columnas">
      <FormularioDispositivo opciones={datos.opciones} onRegistrar={datos.registrar} />
      <section className="dispositivos-listado" aria-label="Dispositivos registrados">
        <FiltrosDispositivos filtros={datos.filtros} opciones={datos.opciones} actualizar={datos.actualizarFiltros} />
        {datos.error
          ? <p className="tc-alerta" role="alert">{datos.error}</p>
          : <TablaDispositivos dispositivos={datos.dispositivos} cargando={datos.cargando} />}
      </section>
    </div>
  </div>;
}
