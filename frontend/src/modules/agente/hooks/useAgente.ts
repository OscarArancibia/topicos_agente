import { useMemo, useRef, useState } from 'react';
import { Mensaje, ResumenSesion } from '../types/agente.types';
import { CONVERSACION_INICIAL, HERRAMIENTAS, SUGERENCIAS, respuestaVistaPrevia } from '../utils/datosDemo';

/**
 * Estado de la vista del asistente. Por ahora trabaja solo con datos locales:
 * cuando exista agenteApi, `enviar` delegará la consulta al backend.
 */
export const useAgente = () => {
  const [mensajes, setMensajes] = useState<Mensaje[]>(CONVERSACION_INICIAL);
  const [borrador, setBorrador] = useState('');
  const contador = useRef(0);

  const nuevoId = (prefijo: string) => `${prefijo}-${Date.now()}-${contador.current++}`;

  const enviar = (texto: string = borrador) => {
    const consulta = texto.trim();
    if (!consulta) return;
    setMensajes(previos => [
      ...previos,
      { id: nuevoId('u'), rol: 'usuario', texto: consulta },
      respuestaVistaPrevia(nuevoId('a')),
    ]);
    setBorrador('');
  };

  const resumen = useMemo<ResumenSesion>(() => {
    const consultas = mensajes.filter(m => m.rol === 'usuario').length;
    const confianzas = mensajes.flatMap(m =>
      m.rol === 'agente' && m.tipo === 'respuesta' && m.metadatos ? [m.metadatos.confianza] : [],
    );
    const confianzaMedia = confianzas.length
      ? confianzas.reduce((suma, valor) => suma + valor, 0) / confianzas.length
      : null;
    return { consultas, confianzaMedia };
  }, [mensajes]);

  return {
    mensajes,
    borrador,
    setBorrador,
    enviar,
    resumen,
    sugerencias: SUGERENCIAS,
    herramientas: HERRAMIENTAS,
  };
};

export type DatosAgente = ReturnType<typeof useAgente>;
