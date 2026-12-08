import { seccionesDesdeMarkdown } from './markdown';
import { Atencion, Herramienta, HerramientaId, MensajeAgente, MetaAtencion } from '../types/agente.types';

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
 * Traduce la `Atencion` del backend al mensaje que ya sabe pintar el hilo.
 * `preguntaOriginal` es la pregunta que se envió; si el agente pide aclaración, queda guardada
 * en el mensaje para reenviarla con el tema elegido.
 */
export const mensajeDesdeAtencion = (
  id: string,
  atencion: Atencion,
  meta: MetaAtencion,
  preguntaOriginal?: string,
): MensajeAgente => {
  if (atencion.aclaracion) {
    const conOpciones = atencion.ruta === 'aclaracion';
    return {
      id,
      rol: 'agente',
      tipo: 'aclaracion',
      texto: atencion.respuesta.replace(/\*\*(.+?)\*\*/g, '$1'),
      // El enrutador ofrece temas; el especialista en incidencias pide un dato concreto (sin opciones).
      opciones: conOpciones ? OPCIONES_ACLARACION : [],
      preguntaOriginal: conOpciones ? preguntaOriginal : undefined,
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
