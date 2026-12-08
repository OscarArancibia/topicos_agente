import { useEffect, useMemo, useRef, useState } from 'react';
import { Herramienta, Mensaje, MensajeAclaracion, MensajeAgente, MensajeRespuesta, ResumenSesion } from '../types/agente.types';
import { agenteApi } from '../services/agenteApi';
import {
  SUGERENCIAS,
  herramientasDisponibles,
  mensajeDesdeAtencion,
  mensajeErrorConsulta,
  temaAclaracion,
} from '../utils/consultas';

const mensajeCargando = (id: string): MensajeRespuesta => ({
  id,
  rol: 'agente',
  tipo: 'respuesta',
  contenido: [{ tipo: 'texto', valor: 'Consultando la base operativa…' }],
});

const mensajeFallo = (id: string, texto: string): MensajeRespuesta => ({
  id,
  rol: 'agente',
  tipo: 'respuesta',
  contenido: [
    { tipo: 'destacado', valor: 'No se pudo responder. ' },
    { tipo: 'texto', valor: texto },
  ],
});

/** Estado de la vista del asistente: cada consulta va al backend por `agenteApi`. */
export const useAgente = () => {
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [borrador, setBorrador] = useState('');
  const [cargando, setCargando] = useState(false);
  // Las define el backend según el rol: hasta recibirlas (o si falla) no se muestra ninguna.
  const [herramientas, setHerramientas] = useState<Herramienta[]>([]);
  const contador = useRef(0);
  const enCurso = useRef(false);

  useEffect(() => {
    let vigente = true;
    agenteApi
      .herramientas()
      .then(nombres => { if (vigente) setHerramientas(herramientasDisponibles(nombres)); })
      .catch(() => { if (vigente) setHerramientas([]); });
    return () => { vigente = false; };
  }, []);

  const nuevoId = (prefijo: string) => `${prefijo}-${Date.now()}-${contador.current++}`;

  const reemplazar = (id: string, mensaje: MensajeAgente) =>
    setMensajes(previos => previos.map(m => (m.id === id ? mensaje : m)));

  /**
   * Envía una consulta al backend. `pregunta` es lo que se manda (en una aclaración, la pregunta
   * original), `aclaracion` el tema elegido y `visible` lo que se muestra en la burbuja del usuario.
   */
  const consultar = async (pregunta: string, visible: string, aclaracion?: string) => {
    if (enCurso.current) return; // consulta en curso
    enCurso.current = true;
    setCargando(true);

    const idRespuesta = nuevoId('a');
    setMensajes(previos => [
      ...previos,
      { id: nuevoId('u'), rol: 'usuario', texto: visible },
      mensajeCargando(idRespuesta),
    ]);

    try {
      const { atencion, meta } = await agenteApi.consultar(pregunta, aclaracion);
      // Si vuelve a pedir aclaración, se conserva la pregunta original (no el tema).
      reemplazar(idRespuesta, mensajeDesdeAtencion(idRespuesta, atencion, meta, pregunta));
    } catch (err) {
      reemplazar(idRespuesta, mensajeFallo(idRespuesta, mensajeErrorConsulta(err)));
    } finally {
      enCurso.current = false;
      setCargando(false);
    }
  };

  /** Consulta normal: lo escrito no se combina con preguntas anteriores. */
  const enviar = async (texto: string = borrador) => {
    const pregunta = texto.trim();
    if (!pregunta || enCurso.current) return; // pregunta vacía o consulta en curso
    setBorrador('');
    await consultar(pregunta, pregunta);
  };

  /** Opción elegida en una aclaración: se envía la pregunta original guardada y el tema, por separado. */
  const responderAclaracion = async (mensaje: MensajeAclaracion, opcion: string) => {
    if (!mensaje.preguntaOriginal) return; // sin pregunta original no hay nada que precisar
    await consultar(mensaje.preguntaOriginal, `${opcion}: ${mensaje.preguntaOriginal}`, temaAclaracion(opcion));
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
    responderAclaracion,
    cargando,
    resumen,
    sugerencias: SUGERENCIAS,
    herramientas,
  };
};

export type DatosAgente = ReturnType<typeof useAgente>;
