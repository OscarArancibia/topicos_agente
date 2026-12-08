import { Herramienta, RecorridoAtencion, ResumenSesion } from '../types/agente.types';
import { RecorridoPregunta } from './RecorridoPregunta';

interface Props {
  herramientas: Herramienta[];
  resumen: ResumenSesion;
  /** Recorrido de la última respuesta (con el id del mensaje: una respuesta nueva lo reemplaza). */
  recorrido: (RecorridoAtencion & { id: string }) | null;
}

export function PanelLateral({ herramientas, resumen, recorrido }: Props) {
  return (
    <aside className="agente-lateral" aria-label="Contexto del asistente">
      <section className="agente-panel">
        <h2>Herramientas activas</h2>
        <p>El agente ejecuta consultas de solo lectura sobre la base operativa:</p>
        <ul className="agente-herramientas">
          {herramientas.map(h => (
            <li key={h.id}>
              <span className="agente-mono">{h.id}</span>
              <span className={`agente-indicador${h.activa ? ' activo' : ''}`} aria-label={h.activa ? 'Activa' : 'Inactiva'} />
            </li>
          ))}
        </ul>
      </section>

      {recorrido && <RecorridoPregunta key={recorrido.id} recorrido={recorrido} />}

      <section className="agente-panel agente-resumen">
        <h2>Resumen de sesión</h2>
        <dl>
          <div><dt>Consultas</dt><dd>{resumen.consultas}</dd></div>
          <div>
            <dt>Confianza media</dt>
            <dd className="agente-primario">{resumen.confianzaMedia === null ? '—' : resumen.confianzaMedia.toFixed(2)}</dd>
          </div>
        </dl>
      </section>
    </aside>
  );
}
