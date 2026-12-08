export type HerramientaId = 'listar_dispositivos' | 'contar_tickets' | 'consultar_logs' | 'estado_accesos';

export interface Herramienta {
  id: HerramientaId;
  activa: boolean;
}

/** Fragmento de una respuesta: texto plano, énfasis o referencia monoespaciada (ticket, usuario). */
export interface FragmentoRespuesta {
  tipo: 'texto' | 'destacado' | 'referencia' | 'codigo';
  valor: string;
}

export interface MetadatosRespuesta {
  tipo: string;
  confianza: number;
  consultas: number;
  estado: 'completa' | 'parcial';
  herramientas: HerramientaId[];
}

export interface MensajeUsuario {
  id: string;
  rol: 'usuario';
  texto: string;
}

export interface MensajeRespuesta {
  id: string;
  rol: 'agente';
  tipo: 'respuesta';
  contenido: FragmentoRespuesta[];
  metadatos?: MetadatosRespuesta;
}

export interface MensajeAclaracion {
  id: string;
  rol: 'agente';
  tipo: 'aclaracion';
  texto: string;
  opciones: string[];
}

export type MensajeAgente = MensajeRespuesta | MensajeAclaracion;
export type Mensaje = MensajeUsuario | MensajeAgente;

export interface ResumenSesion {
  consultas: number;
  confianzaMedia: number | null;
}
