import { TicketEstado, TicketPrioridad } from '../types/tickets.types';

/** Etiquetas en español de los valores que guarda el backend (TicketEstado.choices). */
export const ETIQUETA_ESTADO: Record<TicketEstado, string> = {
  PENDIENTE_DIAGNOSTICO: 'Pendiente de diagnóstico',
  DIAGNOSTICADO: 'Diagnosticado',
  EN_PROCESO: 'En proceso',
  RESUELTO: 'Resuelto',
};

/** Variante visual de cada estado en el tema claro. */
export const TONO_ESTADO: Record<TicketEstado, string> = {
  PENDIENTE_DIAGNOSTICO: 'tc-aviso',
  DIAGNOSTICADO: 'tc-terciario',
  EN_PROCESO: 'tc-secundario',
  RESUELTO: 'tc-exito',
};

export const TONO_PRIORIDAD: Record<TicketPrioridad, string> = {
  Alta: 'tc-error',
  Media: 'tc-aviso',
  Baja: 'tc-neutro',
};

export const etiquetaEstado = (estado: string) => ETIQUETA_ESTADO[estado as TicketEstado] ?? estado;
