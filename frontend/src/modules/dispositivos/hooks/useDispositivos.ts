import { useCallback, useEffect, useState } from 'react';
import { dispositivosApi } from '../services/dispositivosApi';
import { DispositivoInventario, EdicionDispositivoPayload, FiltrosDispositivos, OpcionesDispositivos, RegistroDispositivoPayload } from '../types/dispositivos.types';
import { mensajeError } from '../utils/etiquetas';

const OPCIONES_VACIAS: OpcionesDispositivos = { tipos: [], tiposRegistro: [], estados: [] };

export const useDispositivos = () => {
  const [dispositivos, cambiarDispositivos] = useState<DispositivoInventario[]>([]);
  const [opciones, cambiarOpciones] = useState<OpcionesDispositivos>(OPCIONES_VACIAS);
  const [filtros, cambiarFiltros] = useState<FiltrosDispositivos>({});
  const [cargando, cambiarCargando] = useState(true);
  const [error, cambiarError] = useState<string | null>(null);

  const cargar = useCallback(async (actuales: FiltrosDispositivos) => {
    cambiarCargando(true);
    cambiarError(null);
    try {
      cambiarDispositivos(await dispositivosApi.listar(actuales));
    } catch (err) {
      cambiarDispositivos([]);
      cambiarError(mensajeError(err, 'No se pudieron obtener los dispositivos.'));
    } finally {
      cambiarCargando(false);
    }
  }, []);

  useEffect(() => { void cargar(filtros); }, [filtros, cargar]);

  const cargarOpciones = useCallback(() => {
    dispositivosApi.opciones().then(cambiarOpciones).catch(() => cambiarOpciones(OPCIONES_VACIAS));
  }, []);
  useEffect(cargarOpciones, [cargarOpciones]);

  const actualizarFiltros = (cambios: Partial<FiltrosDispositivos>) => cambiarFiltros(previos => ({ ...previos, ...cambios }));

  /** Registra y recarga la lista; lanza el error para que el formulario muestre los mensajes por campo. */
  const registrar = async (datos: RegistroDispositivoPayload) => {
    const creado = await dispositivosApi.registrar(datos);
    await cargar(filtros);
    cargarOpciones();
    return creado;
  };

  /** Guarda la edición y recarga la lista (el dispositivo puede dejar de cumplir los filtros). */
  const editar = async (id: number, cambios: EdicionDispositivoPayload) => {
    const actualizado = await dispositivosApi.editar(id, cambios);
    await cargar(filtros);
    return actualizado;
  };

  return { dispositivos, opciones, filtros, cargando, error, actualizarFiltros, registrar, editar, refrescar: () => cargar(filtros) };
};
