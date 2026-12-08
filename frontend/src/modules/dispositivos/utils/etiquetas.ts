import { DispositivoEstado } from '../types/dispositivos.types';

export const ETIQUETA_ESTADO_DISPOSITIVO: Record<DispositivoEstado, string> = {
  OPERATIVO: 'Operativo',
  EN_OBSERVACION: 'En observación',
  EN_MANTENIMIENTO: 'En mantenimiento',
};

/** Tonos de pastilla del tema claro (tema-claro.css). */
export const TONO_ESTADO_DISPOSITIVO: Record<DispositivoEstado, string> = {
  OPERATIVO: 'tc-exito',
  EN_OBSERVACION: 'tc-aviso',
  EN_MANTENIMIENTO: 'tc-secundario',
};

/** Extrae el primer mensaje de error del formato { error: { message, details } } del backend. */
export const mensajeError = (err: any, porDefecto: string): string => {
  const detalles = err?.response?.data?.error?.details;
  if (detalles && typeof detalles === 'object') {
    const primero = Object.values(detalles)[0];
    if (Array.isArray(primero) && primero.length) return String(primero[0]);
    if (typeof primero === 'string') return primero;
  }
  return err?.response?.data?.error?.message || porDefecto;
};

/** Errores por campo devueltos por el backend al validar el alta. */
export const erroresPorCampo = (err: any): Record<string, string> => {
  const detalles = err?.response?.data?.error?.details;
  if (!detalles || typeof detalles !== 'object') return {};
  return Object.fromEntries(Object.entries(detalles).map(([campo, valor]) => [campo, Array.isArray(valor) ? String(valor[0]) : String(valor)]));
};
