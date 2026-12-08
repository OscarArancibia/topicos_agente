import { Herramienta, Mensaje, MensajeRespuesta } from '../types/agente.types';

/**
 * Datos de demostración para la vista del agente.
 * Se reemplazarán por el servicio del backend cuando se conecte el asistente.
 */
export const SUGERENCIAS: string[] = [
  '¿Cuántos tickets pendientes hay?',
  '¿Qué equipos hay en el piso 2?',
  '¿Errores graves esta semana?',
];

export const HERRAMIENTAS: Herramienta[] = [
  { id: 'listar_dispositivos', activa: true },
  { id: 'contar_tickets', activa: true },
  { id: 'consultar_logs', activa: true },
  { id: 'estado_accesos', activa: true },
];

export const CONVERSACION_INICIAL: Mensaje[] = [
  { id: 'u1', rol: 'usuario', texto: '¿Cuántos tickets pendientes hay en el Switch Cisco Piso 2?' },
  {
    id: 'a1',
    rol: 'agente',
    tipo: 'respuesta',
    contenido: [
      { tipo: 'texto', valor: 'Hay ' },
      { tipo: 'destacado', valor: '1 ticket pendiente de diagnóstico' },
      { tipo: 'texto', valor: ' en el Switch Cisco Piso 2: ' },
      { tipo: 'referencia', valor: '#1 Puertos bloqueados' },
      { tipo: 'texto', valor: ', reportado por ' },
      { tipo: 'codigo', valor: 'tester' },
      { tipo: 'texto', valor: '.' },
    ],
    metadatos: {
      tipo: 'tickets',
      confianza: 0.92,
      consultas: 2,
      estado: 'completa',
      herramientas: ['listar_dispositivos', 'contar_tickets'],
    },
  },
  { id: 'u2', rol: 'usuario', texto: '¿Y los del router?' },
  {
    id: 'a2',
    rol: 'agente',
    tipo: 'aclaracion',
    texto: 'Tu pregunta puede ser de varios temas. ¿Buscas tickets, equipos o accesos?',
    opciones: ['Tickets', 'Equipos', 'Accesos'],
  },
];

/** Respuesta local mientras el agente no está conectado al backend. */
export const respuestaVistaPrevia = (id: string): MensajeRespuesta => ({
  id,
  rol: 'agente',
  tipo: 'respuesta',
  contenido: [
    { tipo: 'destacado', valor: 'Vista previa: ' },
    { tipo: 'texto', valor: 'el asistente todavía no está conectado. Tu consulta se responderá con datos reales cuando se habilite el servicio.' },
  ],
});
