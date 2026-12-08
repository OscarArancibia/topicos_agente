import { Fragment, useEffect, useState } from 'react';
import { RecorridoAtencion } from '../types/agente.types';
import { PAUSA_RECORRIDO_MS, TONO_ESTADO, describirRecorrido, partesRecorrido } from '../utils/recorrido';
import '@/shared/styles/tema-claro.css';

/**
 * Panel lateral con el recorrido de la última respuesta: Pregunta → Router → ruta → pasos → resultado.
 * Cada caja muestra solo el nombre; el detalle va en el title y en el texto para lectores de pantalla.
 * Cada parte se pinta tras PAUSA_RECORRIDO_MS y queda pintada. Todo sale de `ruta` y `traza`
 * del backend; el componente se monta de nuevo (key) con cada respuesta, así el recorrido se reemplaza.
 */
export function RecorridoPregunta({ recorrido }: { recorrido: RecorridoAtencion }) {
  const partes = partesRecorrido(recorrido);
  const [pintadas, setPintadas] = useState(1);

  useEffect(() => {
    if (pintadas >= partes.length) return;
    const temporizador = window.setTimeout(() => setPintadas(n => n + 1), PAUSA_RECORRIDO_MS);
    return () => window.clearTimeout(temporizador);
  }, [pintadas, partes.length]);

  const terminado = pintadas >= partes.length;
  return (
    <section className="agente-panel agente-recorrido tc-tokens" aria-labelledby="agente-recorrido-titulo">
      <h2 id="agente-recorrido-titulo">Recorrido</h2>
      <p className="agente-sr-only">{describirRecorrido(recorrido)}</p>
      <ol className="agente-recorrido-lista" aria-hidden="true">
        {partes.slice(0, pintadas).map((parte, i) => {
          const fase = !terminado && i === pintadas - 1 ? 'activo' : 'listo';
          return (
            <Fragment key={parte.clave}>
              {i > 0 && <li className="agente-recorrido-flecha">↓</li>}
              <li className={`agente-recorrido-caja ${fase}`} title={parte.detalle}>
                <span className="agente-recorrido-nombre">{parte.nombre}</span>
                {parte.estado && parte.estado !== 'ok' && (
                  <span className={`tc-pastilla tc-recta ${TONO_ESTADO[parte.estado]}`}>{parte.estado}</span>
                )}
              </li>
            </Fragment>
          );
        })}
      </ol>
      {recorrido.pasos === null && <p className="agente-recorrido-aviso">No hay detalle disponible de los pasos.</p>}
    </section>
  );
}
