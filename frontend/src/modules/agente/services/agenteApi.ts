import { httpClient } from '@/shared/http/client';
import { ApiResponse } from '@/shared/types/common.types';
import { Atencion, MetaAtencion, PasoTraza, ResultadoConsulta, RutaEjecucion } from '../types/agente.types';

type RespuestaAsistente = ApiResponse<Atencion> & {
  meta?: Partial<MetaAtencion>;
  ruta?: RutaEjecucion | null;
  traza?: PasoTraza[] | null;
};

/** El agente consulta el modelo varias veces: se le da más margen que al resto de la API. */
const TIEMPO_MAXIMO_MS = 90_000;

export const agenteApi = {
  /**
   * Consulta normal: solo `pregunta`. Al elegir un tema: `pregunta` es la pregunta original y
   * `aclaracion` el tema. Al responder la pregunta específica del tema: `pregunta` es lo que escribió
   * el usuario, `aclaracion` el tema fijado y `preguntaOriginal` la pregunta original. El backend las combina.
   */
  consultar: async (pregunta: string, aclaracion?: string, preguntaOriginal?: string): Promise<ResultadoConsulta> => {
    const cuerpo = !aclaracion
      ? { pregunta }
      : preguntaOriginal
        ? { pregunta, aclaracion, pregunta_original: preguntaOriginal }
        : { pregunta, aclaracion };
    const respuesta = await httpClient.post<RespuestaAsistente>(
      '/asistente/consultar/',
      cuerpo,
      { timeout: TIEMPO_MAXIMO_MS },
    );
    const { data, meta, ruta, traza } = respuesta.data;
    return {
      atencion: data,
      meta: {
        confianza: meta?.confianza ?? null,
        herramientas: meta?.herramientas ?? [],
        ejecucion_id: meta?.ejecucion_id ?? null,
        duracion_ms: meta?.duracion_ms ?? null,
      },
      ruta: ruta ?? null,
      traza: Array.isArray(traza) ? traza : null,
    };
  },

  /** Herramientas que el backend registra para el usuario actual (consultar_logs solo para ADMIN). */
  herramientas: async (): Promise<string[]> => {
    const respuesta = await httpClient.get<ApiResponse<string[]>>('/asistente/herramientas/');
    return respuesta.data.data ?? [];
  },
};
