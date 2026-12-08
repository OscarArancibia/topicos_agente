export type HerramientaId =
  | 'clasificar_incidencia'
  | 'procedimiento_recomendado'
  | 'contar_tickets'
  | 'listar_dispositivos'
  | 'tickets_de_dispositivo'
  | 'consultar_logs';

export interface Herramienta {
  id: HerramientaId;
  activa: boolean;
}

/** Fragmento de una respuesta: texto plano, énfasis o referencia monoespaciada (ticket, usuario). */
export interface FragmentoRespuesta {
  tipo: 'texto' | 'destacado' | 'referencia' | 'codigo';
  valor: string;
}

/** Bloque de una respuesta en Markdown, ya interpretado (sin HTML). */
export type BloqueRespuesta =
  | { tipo: 'titulo' | 'parrafo' | 'aviso'; fragmentos: FragmentoRespuesta[] }
  | { tipo: 'lista'; ordenada: boolean; items: FragmentoRespuesta[][] }
  | { tipo: 'tabla'; cabecera: FragmentoRespuesta[][]; filas: FragmentoRespuesta[][][]; numericas: boolean[] };

/** Secciones que redacta el agente: respuesta, datos usados y limitaciones. */
export interface SeccionesRespuesta {
  cuerpo: BloqueRespuesta[];
  datosUsados: BloqueRespuesta[];
  limitaciones: BloqueRespuesta[];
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
  /** Respuesta del agente ya separada en secciones; si existe, reemplaza a «contenido». */
  secciones?: SeccionesRespuesta;
  metadatos?: MetadatosRespuesta;
  /** Ruta que eligió el agente (incidencia, consulta, fuera_de_alcance...). */
  ruta?: RutaAgente;
  /** Resultado real del clasificador de incidencias, si se usó. */
  clasificacion?: ClasificacionIncidencia | null;
  /** Registro de la ejecución, para revisar cómo se obtuvo la respuesta. */
  ejecucionId?: number | null;
  registro?: EventoRegistro[];
}

export interface MensajeAclaracion {
  id: string;
  rol: 'agente';
  tipo: 'aclaracion';
  texto: string;
  opciones: string[];
  /** Pregunta que originó la aclaración; se reenvía al backend junto con el tema elegido. */
  preguntaOriginal?: string;
}

export type MensajeAgente = MensajeRespuesta | MensajeAclaracion;
export type Mensaje = MensajeUsuario | MensajeAgente;

export interface ResumenSesion {
  consultas: number;
  confianzaMedia: number | null;
}

/** Respuesta del backend: la `Atencion` del agente (agentes/asistente_consultas/agente.py). */
export interface Atencion {
  pregunta: string;
  tipo: string;
  respuesta: string;
  completa: boolean;
  aclaracion: boolean;
  llamadas: number;
  costo_total: number;
  ruta: RutaAgente;
  confianza: number | null;
  clasificacion: ClasificacionIncidencia | null;
  registro: EventoRegistro[];
  /** Llamadas a herramientas que no se ejecutaron por el tope por paso (MAX_LLAMADAS_POR_PASO). */
  llamadas_omitidas: number;
}

export type RutaAgente =
  | 'aclaracion' | 'consulta' | 'incidencia' | 'fuera_de_alcance' | 'general' | 'servicio_no_disponible';

/** Resultado del clasificador del primer parcial (pipeline entrenado del módulo NLP). */
export interface ClasificacionIncidencia {
  categoria: string;
  probabilidad: number;
  tiempo_inferencia_ms: number;
  relevancia: { nivel: 'adecuada' | 'baja_confianza' | 'sin_relacion'; terminos_reconocidos: number; mensaje: string | null };
}

/** Un evento del registro de ejecución (ruta, herramienta, resultado, error, decisión...). */
export interface EventoRegistro {
  evento: string;
  [dato: string]: unknown;
}

/** Datos extra de la consulta: confianza del enrutador y herramientas que se ejecutaron. */
export interface MetaAtencion {
  confianza: number | null;
  herramientas: string[];
  ejecucion_id: number | null;
  duracion_ms: number | null;
}

export interface ResultadoConsulta {
  atencion: Atencion;
  meta: MetaAtencion;
}
