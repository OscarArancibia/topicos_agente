import { ReactNode, createContext, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import { Mensaje, MensajeAclaracion, MensajeAgente, MensajeRespuesta, ResumenSesion } from '../types/agente.types';
import { agenteApi } from '../services/agenteApi';
import { mensajeDesdeAtencion, mensajeErrorConsulta, recorridoDesde, temaAclaracion } from '../utils/consultas';

/**
 * Conversación del asistente durante la sesión: vive por encima del router de vistas, así que
 * sobrevive al cambiar de vista, y se guarda en sessionStorage (por usuario) para sobrevivir a una
 * recarga. Se borra al cerrar sesión, al cambiar de usuario y con «Nuevo chat».
 */

const PREFIJO_CLAVE = 'agente_chat_';
const MAXIMO_GUARDADO = 50;
const VERSION = 1;

export const claveChat = (usuarioId: number | string) => `${PREFIJO_CLAVE}${usuarioId}`;

/** Acumulado del resumen de sesión (no depende de cuántos mensajes se conserven). */
interface Acumulado {
  consultas: number;
  sumaConfianza: number;
  respuestasConConfianza: number;
}

const ACUMULADO_VACIO: Acumulado = { consultas: 0, sumaConfianza: 0, respuestasConConfianza: 0 };

interface ChatGuardado {
  version: number;
  mensajes: Mensaje[];
  acumulado: Acumulado;
}

const esMensaje = (valor: unknown): valor is Mensaje => {
  if (!valor || typeof valor !== 'object') return false;
  const m = valor as Record<string, unknown>;
  if (typeof m.id !== 'string') return false;
  if (m.rol === 'usuario') return typeof m.texto === 'string';
  if (m.rol !== 'agente') return false;
  if (m.tipo === 'aclaracion') return typeof m.texto === 'string' && Array.isArray(m.opciones);
  return m.tipo === 'respuesta' && Array.isArray(m.contenido);
};

const esAcumulado = (valor: unknown): valor is Acumulado => {
  if (!valor || typeof valor !== 'object') return false;
  const a = valor as Record<string, unknown>;
  return ['consultas', 'sumaConfianza', 'respuestasConConfianza'].every(
    campo => typeof a[campo] === 'number' && Number.isFinite(a[campo]),
  );
};

/** Lee el chat guardado; si falta, no se puede leer o no tiene la forma esperada, empieza vacío. */
const leerChat = (usuarioId: number): Omit<ChatGuardado, 'version'> => {
  try {
    const crudo = window.sessionStorage.getItem(claveChat(usuarioId));
    if (!crudo) return { mensajes: [], acumulado: ACUMULADO_VACIO };
    const datos = JSON.parse(crudo) as Partial<ChatGuardado>;
    if (datos?.version !== VERSION || !Array.isArray(datos.mensajes) || !datos.mensajes.every(esMensaje)
        || !esAcumulado(datos.acumulado)) {
      return { mensajes: [], acumulado: ACUMULADO_VACIO };
    }
    return { mensajes: datos.mensajes, acumulado: datos.acumulado };
  } catch {
    return { mensajes: [], acumulado: ACUMULADO_VACIO };
  }
};

const guardarChat = (usuarioId: number, mensajes: Mensaje[], acumulado: Acumulado) => {
  try {
    // El mensaje «Consultando…» no se guarda: tras una recarga esa petición ya no existe.
    const conservados = mensajes.filter(m => !(m.rol === 'agente' && m.tipo === 'respuesta' && m.cargando));
    if (!conservados.length && !acumulado.consultas) {
      window.sessionStorage.removeItem(claveChat(usuarioId));
      return;
    }
    const datos: ChatGuardado = { version: VERSION, mensajes: conservados.slice(-MAXIMO_GUARDADO), acumulado };
    window.sessionStorage.setItem(claveChat(usuarioId), JSON.stringify(datos));
  } catch {
    // Sin espacio o almacenamiento bloqueado: el chat sigue en memoria durante la sesión.
  }
};

const borrarChatGuardado = (usuarioId: number) => {
  try {
    window.sessionStorage.removeItem(claveChat(usuarioId));
  } catch {
    // Nada que hacer: el almacenamiento no está disponible.
  }
};

const mensajeCargando = (id: string): MensajeRespuesta => ({
  id,
  rol: 'agente',
  tipo: 'respuesta',
  cargando: true,
  contenido: [{ tipo: 'texto', valor: 'Consultando la base operativa…' }],
});

const mensajeFallo = (id: string, texto: string): MensajeRespuesta => ({
  id,
  rol: 'agente',
  tipo: 'respuesta',
  contenido: [
    { tipo: 'destacado', valor: 'No se pudo responder. ' },
    { tipo: 'texto', valor: texto },
  ],
});

export interface AgenteContextType {
  mensajes: Mensaje[];
  cargando: boolean;
  resumen: ResumenSesion;
  /** Recorrido de la última respuesta (con el id del mensaje: una respuesta nueva lo reemplaza). */
  recorrido: (NonNullable<MensajeRespuesta['recorrido']> & { id: string }) | null;
  /** Consulta normal; devuelve false si no se envió (vacía o con otra consulta en curso). */
  enviar: (texto: string) => boolean;
  /** Opción elegida en una aclaración: se envían la pregunta original guardada y el tema. */
  responderAclaracion: (mensaje: MensajeAclaracion, opcion: string) => void;
  /** Borra mensajes, aclaración pendiente, resumen de sesión y recorrido. */
  nuevoChat: () => void;
}

export const AgenteContext = createContext<AgenteContextType | undefined>(undefined);

export const AgenteProvider = ({ children }: { children: ReactNode }) => {
  const { user, loading: cargandoSesion } = useAuth();
  const usuarioId = user?.id ?? null;

  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [acumulado, setAcumulado] = useState<Acumulado>(ACUMULADO_VACIO);
  const [cargando, setCargando] = useState(false);
  // Dueño del chat en memoria: nunca se guarda ni se muestra el chat de un usuario a otro.
  const [propietario, setPropietario] = useState<number | null>(null);
  const contador = useRef(0);
  const enCurso = useRef(false);
  // Cambia con «Nuevo chat», cierre de sesión o cambio de usuario: una respuesta de una
  // generación anterior se descarta y no aparece en el chat nuevo.
  const generacion = useRef(0);
  const ultimoUsuario = useRef<number | null>(null);

  const reiniciar = useCallback(() => {
    generacion.current += 1;
    enCurso.current = false;
    setCargando(false);
    setMensajes([]);
    setAcumulado(ACUMULADO_VACIO);
  }, []);

  // Sesión: carga el chat del usuario que entra y borra el del que sale.
  useEffect(() => {
    if (cargandoSesion) return; // al recargar, aún no se sabe quién es el usuario
    const anterior = ultimoUsuario.current;
    if (anterior === usuarioId) return;
    if (anterior !== null) borrarChatGuardado(anterior); // cerró sesión o cambió de usuario
    ultimoUsuario.current = usuarioId;
    reiniciar();
    if (usuarioId !== null) {
      const guardado = leerChat(usuarioId);
      setMensajes(guardado.mensajes);
      setAcumulado(guardado.acumulado);
    }
    setPropietario(usuarioId);
  }, [usuarioId, cargandoSesion, reiniciar]);

  useEffect(() => {
    if (propietario === null || propietario !== usuarioId) return;
    guardarChat(propietario, mensajes, acumulado);
  }, [mensajes, acumulado, propietario, usuarioId]);

  const nuevoId = (prefijo: string) => `${prefijo}-${Date.now()}-${contador.current++}`;

  /**
   * Envía una consulta al backend. `pregunta` es lo que se manda (en una aclaración, la pregunta
   * original), `aclaracion` el tema elegido y `visible` lo que se muestra en la burbuja del usuario.
   * La petición vive en el proveedor: termina aunque se cambie de vista.
   */
  const consultar = (pregunta: string, visible: string, aclaracion?: string, preguntaOriginal?: string): boolean => {
    if (enCurso.current || usuarioId === null) return false;
    enCurso.current = true;
    setCargando(true);
    const miGeneracion = generacion.current;
    const vigente = () => generacion.current === miGeneracion;

    const idRespuesta = nuevoId('a');
    setMensajes(previos => [
      ...previos,
      { id: nuevoId('u'), rol: 'usuario', texto: visible },
      mensajeCargando(idRespuesta),
    ]);
    setAcumulado(previo => ({ ...previo, consultas: previo.consultas + 1 }));

    const reemplazar = (mensaje: MensajeAgente) =>
      setMensajes(previos => previos.map(m => (m.id === idRespuesta ? mensaje : m)));

    agenteApi
      .consultar(pregunta, aclaracion, preguntaOriginal)
      .then(resultado => {
        if (!vigente()) return;
        const { atencion, meta } = resultado;
        // Si vuelve a pedir aclaración, se conservan la pregunta original y el tema elegido.
        const mensaje = mensajeDesdeAtencion(idRespuesta, atencion, meta, preguntaOriginal ?? pregunta,
          recorridoDesde(visible, resultado), aclaracion);
        reemplazar(mensaje);
        if (mensaje.tipo === 'respuesta' && mensaje.metadatos) {
          const { confianza } = mensaje.metadatos;
          setAcumulado(previo => ({
            ...previo,
            sumaConfianza: previo.sumaConfianza + confianza,
            respuestasConConfianza: previo.respuestasConConfianza + 1,
          }));
        }
      })
      .catch(err => {
        if (vigente()) reemplazar(mensajeFallo(idRespuesta, mensajeErrorConsulta(err)));
      })
      .finally(() => {
        if (!vigente()) return;
        enCurso.current = false;
        setCargando(false);
      });
    return true;
  };

  /**
   * Lo que escribe el usuario. Si el último mensaje es la pregunta específica de un tema ya
   * elegido, la respuesta va con ese tema fijado (no pasa otra vez por el router).
   */
  const enviar = (texto: string): boolean => {
    const pregunta = texto.trim();
    if (!pregunta) return false;
    const ultimo = mensajes[mensajes.length - 1];
    if (ultimo?.rol === 'agente' && ultimo.tipo === 'aclaracion' && ultimo.temaFijado && ultimo.preguntaOriginal) {
      return consultar(pregunta, pregunta, ultimo.temaFijado, ultimo.preguntaOriginal);
    }
    return consultar(pregunta, pregunta);
  };

  const responderAclaracion = (mensaje: MensajeAclaracion, opcion: string) => {
    if (!mensaje.preguntaOriginal) return; // sin pregunta original no hay nada que precisar
    consultar(mensaje.preguntaOriginal, `${opcion}: ${mensaje.preguntaOriginal}`, temaAclaracion(opcion));
  };

  const nuevoChat = () => {
    if (enCurso.current) return; // el botón está desactivado mientras hay una consulta en curso
    reiniciar();
    if (usuarioId !== null) borrarChatGuardado(usuarioId);
  };

  // Recorrido de la última respuesta: mientras carga, o si falla, el último mensaje no tiene recorrido.
  const recorrido = useMemo(() => {
    const ultimo = mensajes[mensajes.length - 1];
    if (!ultimo || ultimo.rol !== 'agente' || !ultimo.recorrido) return null;
    return { id: ultimo.id, ...ultimo.recorrido };
  }, [mensajes]);

  const resumen = useMemo<ResumenSesion>(() => ({
    consultas: acumulado.consultas,
    confianzaMedia: acumulado.respuestasConConfianza
      ? acumulado.sumaConfianza / acumulado.respuestasConConfianza
      : null,
  }), [acumulado]);

  // Un chat que no es del usuario actual nunca se expone (p. ej., durante el cambio de usuario).
  const visibles = propietario !== null && propietario === usuarioId ? mensajes : [];

  return (
    <AgenteContext.Provider value={{
      mensajes: visibles,
      cargando,
      resumen: propietario !== null && propietario === usuarioId ? resumen : { consultas: 0, confianzaMedia: null },
      recorrido: visibles.length ? recorrido : null,
      enviar,
      responderAclaracion,
      nuevoChat,
    }}>
      {children}
    </AgenteContext.Provider>
  );
};
