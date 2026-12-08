import { httpClient } from '@/shared/http/client';
import { ApiResponse } from '@/shared/types/common.types';
import { Atencion, MetaAtencion, ResultadoConsulta } from '../types/agente.types';

type RespuestaAsistente = ApiResponse<Atencion> & { meta?: Partial<MetaAtencion> };

/** El agente consulta el modelo varias veces: se le da más margen que al resto de la API. */
const TIEMPO_MAXIMO_MS = 90_000;

export const agenteApi = {
  /**
   * Consulta normal: solo `pregunta`. Respuesta a una aclaración: `pregunta` es la pregunta
   * original y `aclaracion` el tema elegido; el backend las combina.
   */
  consultar: async (pregunta: string, aclaracion?: string): Promise<ResultadoConsulta> => {
    const respuesta = await httpClient.post<RespuestaAsistente>(
      '/asistente/consultar/',
      aclaracion ? { pregunta, aclaracion } : { pregunta },
      { timeout: TIEMPO_MAXIMO_MS },
    );
    const { data, meta } = respuesta.data;
    return {
      atencion: data,
      meta: {
        confianza: meta?.confianza ?? null,
        herramientas: meta?.herramientas ?? [],
        ejecucion_id: meta?.ejecucion_id ?? null,
        duracion_ms: meta?.duracion_ms ?? null,
      },
    };
  },

  /** Herramientas que el backend registra para el usuario actual (consultar_logs solo para ADMIN). */
  herramientas: async (): Promise<string[]> => {
    const respuesta = await httpClient.get<ApiResponse<string[]>>('/asistente/herramientas/');
    return respuesta.data.data ?? [];
  },
};
