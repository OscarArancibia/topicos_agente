import { useEffect, useState } from 'react';
import { Herramienta } from '../types/agente.types';
import { agenteApi } from '../services/agenteApi';
import { SUGERENCIAS, herramientasDisponibles } from '../utils/consultas';
import { useAgenteChat } from './useAgenteChat';

/**
 * Datos de la vista del asistente. La conversación (mensajes, aclaración pendiente, resumen de
 * sesión y recorrido) vive en AgenteProvider: la vista solo la lee y la escribe. Aquí queda lo
 * que es propio de la vista: el borrador del formulario y las herramientas disponibles.
 */
export const useAgente = () => {
  const chat = useAgenteChat();
  const [borrador, setBorrador] = useState('');
  // Las define el backend según el rol: hasta recibirlas (o si falla) no se muestra ninguna.
  const [herramientas, setHerramientas] = useState<Herramienta[]>([]);

  useEffect(() => {
    let vigente = true;
    agenteApi
      .herramientas()
      .then(nombres => { if (vigente) setHerramientas(herramientasDisponibles(nombres)); })
      .catch(() => { if (vigente) setHerramientas([]); });
    return () => { vigente = false; };
  }, []);

  /** Consulta normal: lo escrito no se combina con preguntas anteriores. */
  const enviar = (texto: string = borrador) => {
    if (chat.enviar(texto)) setBorrador('');
  };

  return {
    ...chat,
    borrador,
    setBorrador,
    enviar,
    sugerencias: SUGERENCIAS,
    herramientas,
  };
};

export type DatosAgente = ReturnType<typeof useAgente>;
