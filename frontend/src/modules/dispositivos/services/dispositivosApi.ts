import { httpClient } from '@/shared/http/client';
import { ApiResponse } from '@/shared/types/common.types';
import { DispositivoInventario, EdicionDispositivoPayload, FiltrosDispositivos, OpcionesDispositivos, RegistroDispositivoPayload } from '../types/dispositivos.types';

export const dispositivosApi = {
  listar: async (filtros: FiltrosDispositivos = {}): Promise<DispositivoInventario[]> => {
    const respuesta = await httpClient.get<DispositivoInventario[]>('/dispositivos/', { params: filtros });
    return respuesta.data;
  },
  opciones: async (): Promise<OpcionesDispositivos> => {
    const respuesta = await httpClient.get<OpcionesDispositivos>('/dispositivos/opciones/');
    return respuesta.data;
  },
  registrar: async (datos: RegistroDispositivoPayload): Promise<DispositivoInventario> => {
    const respuesta = await httpClient.post<ApiResponse<DispositivoInventario>>('/dispositivos/', datos);
    return respuesta.data.data;
  },
  editar: async (id: number, cambios: EdicionDispositivoPayload): Promise<DispositivoInventario> => {
    const respuesta = await httpClient.patch<ApiResponse<DispositivoInventario>>(`/dispositivos/${id}/`, cambios);
    return respuesta.data.data;
  },
};
