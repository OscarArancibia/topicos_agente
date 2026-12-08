import { MensajeAclaracion } from '../types/agente.types';
import { TrazaRespuesta } from './TrazaRespuesta';

interface Props {
  mensaje: MensajeAclaracion;
  onElegir: (opcion: string) => void;
}

export function AclaracionAgente({ mensaje, onElegir }: Props) {
  return (
    <article className="agente-tarjeta">
      <p className="agente-respuesta">{mensaje.texto}</p>
      {mensaje.opciones.length > 0 && (
        <div className="agente-opciones" role="group" aria-label="Elige un tema">
          {mensaje.opciones.map(opcion => (
            <button key={opcion} type="button" className="agente-opcion" onClick={() => onElegir(opcion)}>
              {opcion}
            </button>
          ))}
        </div>
      )}
      {mensaje.recorrido && <TrazaRespuesta recorrido={mensaje.recorrido} />}
    </article>
  );
}
