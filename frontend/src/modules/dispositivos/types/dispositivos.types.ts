export type DispositivoEstado = 'OPERATIVO' | 'EN_OBSERVACION' | 'EN_MANTENIMIENTO';

/** Dispositivo del inventario (GET /dispositivos/). ip, mac y estado son null en registros previos al inventario. */
export interface DispositivoInventario {
  id: number;
  nombre: string;
  tipo: string | null;
  ubicacion: string | null;
  ip: string | null;
  mac: string | null;
  estado: DispositivoEstado | null;
  notas: string;
  fechaRegistro: string | null;
}

export interface RegistroDispositivoPayload {
  nombre: string;
  tipo: string;
  estado: DispositivoEstado;
  ip: string;
  mac: string;
  ubicacion: string;
  notas: string;
}

export interface FiltrosDispositivos {
  busqueda?: string;
  tipo?: string;
  estado?: DispositivoEstado;
}

export interface OpcionesDispositivos {
  tipos: string[];
  tiposRegistro: string[];
  estados: { valor: DispositivoEstado; etiqueta: string }[];
}

/** Campos editables (PATCH /dispositivos/:id/). La MAC y el tipo son de solo lectura. */
export interface EdicionDispositivoPayload {
  nombre: string;
  estado: DispositivoEstado;
  ip: string;
  ubicacion: string;
  notas: string;
}
