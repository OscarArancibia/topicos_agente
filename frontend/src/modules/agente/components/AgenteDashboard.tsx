import { useRef } from 'react';
import { useAgente } from '../hooks/useAgente';
import { SugerenciasConsulta } from './SugerenciasConsulta';
import { HiloConversacion } from './HiloConversacion';
import { FormularioConsulta } from './FormularioConsulta';
import { PanelLateral } from './PanelLateral';
import { IconoCandado, IconoNuevoChat } from './IconosAgente';
import '../styles/agente.css';

export function AgenteDashboard() {
  const datos = useAgente();
  const campoRef = useRef<HTMLTextAreaElement>(null);

  const nuevoChat = () => {
    if (!datos.mensajes.length || datos.cargando) return;
    if (!window.confirm('¿Empezar un chat nuevo? Se borrará la conversación actual y el resumen de sesión.')) return;
    datos.nuevoChat();
    datos.setBorrador('');
  };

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
          <div className="agente-cabecera-acciones">
            {datos.mensajes.length > 0 && (
              <button
                type="button"
                className="agente-boton-secundario tc-tokens"
                onClick={nuevoChat}
                disabled={datos.cargando}
                title={datos.cargando ? 'Espera a que termine la consulta en curso' : undefined}
              >
                <IconoNuevoChat /> Nuevo chat
              </button>
            )}
            <span className="agente-insignia"><IconoCandado /> Solo lectura</span>
          </div>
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

      <PanelLateral herramientas={datos.herramientas} resumen={datos.resumen} recorrido={datos.recorrido} />
    </div>
  );
}
