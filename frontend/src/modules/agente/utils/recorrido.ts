import { EstadoPaso, PasoTraza, RecorridoAtencion, RutaEjecucion } from '../types/agente.types';

/** Pausa entre cada parte del recorrido de la pregunta. */
export const PAUSA_RECORRIDO_MS = 900;

export const ETIQUETA_RUTA: Record<RutaEjecucion, string> = {
  aclaracion: 'Aclaración',
  tool_use: 'Tool use',
  react: 'ReAct',
  sin_herramientas: 'Sin herramientas',
};

/** Pastilla del tema claro (tema-claro.css) para cada estado de un paso. */
export const TONO_ESTADO: Record<EstadoPaso, string> = {
  ok: 'tc-exito',
  error: 'tc-error',
  omitida: 'tc-neutro',
};

export const confianzaTexto = (confianza: number | null | undefined): string =>
  typeof confianza === 'number' ? confianza.toFixed(2) : '—';

export const argumentosTexto = (argumentos: PasoTraza['argumentos']): string =>
  Object.keys(argumentos).length ? JSON.stringify(argumentos) : '(sin argumentos)';

/** Parte del recorrido que se pinta como caja. */
export interface ParteRecorrido {
  clave: string;
  /** Lo que se ve en la caja: solo el nombre. */
  nombre: string;
  titulo: string;
  detalle: string;
  estado?: EstadoPaso;
}

/**
 * Partes en el orden en que se pintan: Pregunta → Router → ruta → pasos reales → resultado.
 * Aclaración: solo router y ruta. Sin traza: solo el router.
 */
export const partesRecorrido = (recorrido: RecorridoAtencion): ParteRecorrido[] => {
  const router: ParteRecorrido = {
    clave: 'router',
    nombre: recorrido.router.elegido ? 'Tema elegido' : 'Router',
    titulo: recorrido.router.elegido ? 'Tema elegido' : 'Router',
    detalle: recorrido.router.elegido
      ? `${recorrido.router.tema} · elegido por el usuario`
      : `${recorrido.router.tema} · confianza ${confianzaTexto(recorrido.router.confianza)}`,
  };
  if (recorrido.pasos === null) return [router];
  const etiquetaRuta = recorrido.ruta ? ETIQUETA_RUTA[recorrido.ruta] : 'sin dato';
  const ruta: ParteRecorrido = { clave: 'ruta', nombre: etiquetaRuta, titulo: 'Ruta', detalle: etiquetaRuta };
  if (recorrido.ruta === 'aclaracion') return [router, ruta];

  const pasos: ParteRecorrido[] = recorrido.pasos.map(paso => ({
    clave: `paso-${paso.numero}`,
    nombre: paso.herramienta ?? paso.tipo,
    titulo: paso.herramienta ?? paso.tipo,
    detalle: paso.estado === 'omitida' ? 'omitida (límite por paso)' : paso.resumen || paso.estado,
    estado: paso.estado,
  }));
  const partes: ParteRecorrido[] = [
    { clave: 'pregunta', nombre: 'Pregunta', titulo: 'Pregunta', detalle: recorrido.pregunta },
    router,
    ruta,
    ...pasos,
  ];
  if (recorrido.cierre) {
    const { completa, llamadas, llamadas_omitidas } = recorrido.cierre;
    partes.push({
      clave: 'resultado',
      nombre: 'Resultado',
      titulo: 'Resultado',
      detalle: `${completa ? 'Respuesta completa' : 'Respuesta incompleta'} · ${llamadas} llamadas al modelo`
        + (llamadas_omitidas ? ` · ${llamadas_omitidas} omitidas` : ''),
    });
  }
  return partes;
};

/** Texto para lectores de pantalla con el recorrido completo. */
export const describirRecorrido = (recorrido: RecorridoAtencion): string => {
  const partes = partesRecorrido(recorrido).map(parte =>
    `${parte.titulo}: ${parte.detalle}${parte.estado && parte.estado !== 'omitida' ? ` (${parte.estado})` : ''}`);
  const sinDetalle = recorrido.pasos === null ? ' No hay detalle disponible de los pasos.' : '';
  return `Recorrido de la pregunta. ${partes.join('. ')}.${sinDetalle}`;
};
