import { seccionesDesdeMarkdown } from './markdown';
import {
  Atencion,
  Herramienta,
  HerramientaId,
  MensajeAgente,
  MetaAtencion,
  PasoTraza,
  RecorridoAtencion,
  ResultadoConsulta,
} from '../types/agente.types';

export const SUGERENCIAS: string[] = [
  'El laboratorio se quedó sin internet',
  '¿Cuántos tickets pendientes hay?',
  '¿Qué equipos hay en el piso 2?',
  '¿Errores graves esta semana?',
];

/**
 * Catálogo de herramientas que la vista sabe mostrar (agentes/asistente_consultas/tool_use.py),
 * en el orden del panel; la primera es el modelo del primer parcial. Las que se muestran como
 * disponibles las decide el backend según el rol (`herramientasDisponibles`).
 */
export const HERRAMIENTAS: Herramienta[] = [
  { id: 'clasificar_incidencia', activa: true },
  { id: 'procedimiento_recomendado', activa: true },
  { id: 'contar_tickets', activa: true },
  { id: 'listar_dispositivos', activa: true },
  { id: 'tickets_de_dispositivo', activa: true },
  { id: 'consultar_logs', activa: true },
];

/** Temas que se ofrecen cuando el agente pide una aclaración. */
export const OPCIONES_ACLARACION = ['Incidencia', 'Tickets', 'Equipos', 'Accesos'];

const IDS_HERRAMIENTAS = new Set<string>(HERRAMIENTAS.map(h => h.id));

/** Filtra el catálogo con los nombres que devolvió el backend para este usuario. */
export const herramientasDisponibles = (nombres: string[]): Herramienta[] => {
  const disponibles = new Set(nombres);
  return HERRAMIENTAS.filter(h => disponibles.has(h.id));
};

/** Valor que espera el backend en `aclaracion` para cada opción (TEMAS_ACLARACION en views.py). */
export const temaAclaracion = (opcion: string): string => opcion.trim().toLowerCase();

/**
 * Recorrido de una respuesta. Todo sale de `ruta` y `traza` del backend (registro de ejecución);
 * si no vino traza, el router se arma con el tipo y la confianza que devolvió la API.
 */
export const recorridoDesde = (pregunta: string, resultado: ResultadoConsulta): RecorridoAtencion => {
  const { atencion, meta, ruta, traza } = resultado;
  const pasoRouter = traza?.find(p => p.tipo === 'router');
  const router = pasoRouter
    ? { tema: pasoRouter.tema ?? atencion.tipo, confianza: pasoRouter.confianza ?? null,
        motivo: pasoRouter.motivo, umbral: pasoRouter.umbral ?? null, elegido: !!pasoRouter.elegido_por_usuario }
    : { tema: atencion.tipo, confianza: meta.confianza };
  const pasos: PasoTraza[] | null = traza ? traza.filter(p => p.tipo !== 'router') : null;
  const esAclaracion = ruta === 'aclaracion' || atencion.ruta === 'aclaracion';
  return {
    pregunta,
    ruta,
    router,
    pasos,
    cierre: esAclaracion ? null : {
      completa: atencion.completa,
      llamadas: atencion.llamadas,
      llamadas_omitidas: atencion.llamadas_omitidas ?? 0,
    },
  };
};

/**
 * Traduce la `Atencion` del backend al mensaje que ya sabe pintar el hilo.
 * `preguntaOriginal` es la pregunta que se envió; si el agente pide aclaración, queda guardada
 * en el mensaje para reenviarla con el tema elegido.
 */
export const mensajeDesdeAtencion = (
  id: string,
  atencion: Atencion,
  meta: MetaAtencion,
  preguntaOriginal?: string,
  recorrido: RecorridoAtencion | null = null,
  temaEnviado?: string,
): MensajeAgente => {
  if (atencion.aclaracion) {
    // Solo la aclaración del router ofrece temas. Si el usuario ya eligió uno, la aclaración es
    // específica de ese tema: sin botones, y el tema queda fijado para la próxima pregunta.
    const conOpciones = atencion.ruta === 'aclaracion' && !temaEnviado;
    const temaFijado = !conOpciones && temaEnviado ? temaEnviado : undefined;
    return {
      id,
      rol: 'agente',
      tipo: 'aclaracion',
      texto: atencion.respuesta.replace(/\*\*(.+?)\*\*/g, '$1'),
      // El enrutador ofrece temas; el especialista en incidencias pide un dato concreto (sin opciones).
      opciones: conOpciones ? OPCIONES_ACLARACION : [],
      preguntaOriginal: conOpciones || temaFijado ? preguntaOriginal : undefined,
      temaFijado,
      recorrido,
    };
  }
  return {
    id,
    rol: 'agente',
    tipo: 'respuesta',
    contenido: [],
    secciones: seccionesDesdeMarkdown(atencion.respuesta),
    metadatos: meta.confianza === null ? undefined : {
      tipo: atencion.tipo,
      confianza: meta.confianza,
      consultas: atencion.llamadas,
      estado: atencion.completa ? 'completa' : 'parcial',
      herramientas: meta.herramientas.filter((h): h is HerramientaId => IDS_HERRAMIENTAS.has(h)),
    },
    ruta: atencion.ruta,
    clasificacion: atencion.clasificacion,
    ejecucionId: meta.ejecucion_id,
    recorrido,
    registro: atencion.registro,
  };
};

/** Mensaje en español para cada fallo de la consulta. */
export const mensajeErrorConsulta = (err: any): string => {
  const estado: number | undefined = err?.response?.status;
  const delServidor: string | undefined = err?.response?.data?.error?.message;
  if (!err?.response) {
    return err?.code === 'ECONNABORTED'
      ? 'La consulta tardó demasiado. Inténtalo de nuevo con una pregunta más concreta.'
      : 'No hay conexión con el servidor. Revisa tu red e inténtalo de nuevo.';
  }
  if (estado === 400) return delServidor || 'Escribe una pregunta para el asistente.';
  if (estado === 401 || estado === 403) return 'Tu sesión no permite usar el asistente. Vuelve a iniciar sesión.';
  if (estado === 502) return delServidor || 'El asistente no pudo responder en este momento. Inténtalo de nuevo en unos minutos.';
  if (estado === 503) return delServidor || 'El asistente no está disponible en este momento.';
  return 'Ocurrió un error inesperado al consultar al asistente.';
};
