import { useRef } from 'react';
import { useAgente } from '../hooks/useAgente';
import { SugerenciasConsulta } from './SugerenciasConsulta';
import { HiloConversacion } from './HiloConversacion';
import { FormularioConsulta } from './FormularioConsulta';
import { PanelLateral } from './PanelLateral';
import { IconoCandado } from './IconosAgente';
import '../styles/agente.css';

export function AgenteDashboard() {
  const datos = useAgente();
  const campoRef = useRef<HTMLTextAreaElement>(null);

  const usarSugerencia = (texto: string) => {
    datos.setBorrador(texto);
    campoRef.current?.focus();
  };

  return (
    <div className="agente-pagina">
      <section className="agente-principal" aria-labelledby="agente-titulo">
        <header className="agente-cabecera">
          <div>
            <h1 id="agente-titulo">Asistente de consultas</h1>
            <p>Pregunta sobre tickets, equipos y registros en lenguaje natural.</p>
          </div>
          <span className="agente-insignia"><IconoCandado /> Solo lectura</span>
        </header>

        <SugerenciasConsulta sugerencias={datos.sugerencias} onElegir={usarSugerencia} />
        <HiloConversacion mensajes={datos.mensajes} onElegirOpcion={datos.responderAclaracion} />
        <FormularioConsulta
          valor={datos.borrador}
          onCambiar={datos.setBorrador}
          onEnviar={() => datos.enviar()}
          campoRef={campoRef}
        />
      </section>

      <PanelLateral herramientas={datos.herramientas} resumen={datos.resumen} />
    </div>
  );
}
