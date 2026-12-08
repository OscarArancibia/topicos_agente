import { useEffect, useRef } from 'react';
import { Mensaje, MensajeAclaracion } from '../types/agente.types';
import { RespuestaAgente } from './RespuestaAgente';
import { AclaracionAgente } from './AclaracionAgente';

interface Props {
  mensajes: Mensaje[];
  onElegirOpcion: (mensaje: MensajeAclaracion, opcion: string) => void;
}

export function HiloConversacion({ mensajes, onElegirOpcion }: Props) {
  const final = useRef<HTMLDivElement>(null);
  const cantidadPrevia = useRef(mensajes.length);

  // Al volver a la vista (el chat se conserva en AgenteProvider), muestra el último mensaje.
  useEffect(() => {
    if (mensajes.length) final.current?.scrollIntoView({ block: 'nearest' });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Desplaza suavemente con cada mensaje nuevo
  useEffect(() => {
    if (mensajes.length <= cantidadPrevia.current) return;
    cantidadPrevia.current = mensajes.length;
    final.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [mensajes.length]);

  return (
    <div className="agente-hilo" role="log" aria-live="polite" aria-label="Conversación con el asistente">
      {mensajes.map(mensaje => {
        if (mensaje.rol === 'usuario') {
          return (
            <div key={mensaje.id} className="agente-fila-usuario">
              <p className="agente-burbuja">{mensaje.texto}</p>
            </div>
          );
        }
        return mensaje.tipo === 'aclaracion'
          ? <AclaracionAgente key={mensaje.id} mensaje={mensaje} onElegir={opcion => onElegirOpcion(mensaje, opcion)} />
          : <RespuestaAgente key={mensaje.id} mensaje={mensaje} />;
      })}
      <div ref={final} />
    </div>
  );
}
