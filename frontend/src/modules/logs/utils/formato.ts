import { LogSeverity } from '../types/logs.types';
export const fechaLog = (valor: string) => new Date(valor).toLocaleString('es-BO', { timeZone: 'America/La_Paz' });
export const duracionLog = (valor: number) => `${valor.toLocaleString('es', { maximumFractionDigits: 2 })} ms`;

/** Variante visual de cada severidad real del backend (LogSeverity). */
export const TONO_SEVERIDAD: Record<LogSeverity, string> = {
  INFO: 'tc-exito',
  WARNING: 'tc-aviso',
  ERROR: 'tc-error',
  CRITICAL: 'tc-critico',
};
export const SEVERIDADES: LogSeverity[] = ['INFO', 'WARNING', 'ERROR', 'CRITICAL'];
