import { EventoRegistro } from '../types/agente.types';

const ETIQUETAS: Record<string, string> = {
  pregunta: 'Pregunta',
  ruta: 'Ruta',
  herramienta: 'Herramienta',
  resultado: 'Resultado',
  error_herramienta: 'Error',
  decision: 'Decisión',
  pensamiento: 'Razonamiento',
  respuesta: 'Respuesta',
};

const recortar = (texto: string, maximo = 240) => (texto.length > maximo ? `${texto.slice(0, maximo)}…` : texto);

/** Texto breve de cada evento; el registro completo queda en /api/v1/asistente/ejecuciones/<id>/. */
const describir = (evento: EventoRegistro): string => {
  switch (evento.evento) {
    case 'ruta':
      return `${evento.tipo} · confianza ${Number(evento.confianza).toFixed(2)} (umbral ${evento.umbral}) · ${evento.motivo}`;
    case 'herramienta':
      return `${evento.nombre}(${JSON.stringify(evento.argumentos ?? {})})`;
    case 'decision':
      return `${evento.accion} · ${evento.motivo}`;
    case 'respuesta':
      return String(evento.titulo ?? '');
    default:
      return recortar(String(evento.texto ?? ''));
  }
};

interface Props {
  ejecucionId?: number | null;
  eventos: EventoRegistro[];
}

export function RegistroEjecucion({ ejecucionId, eventos }: Props) {
  const visibles = eventos.filter(e => e.evento in ETIQUETAS && e.evento !== 'pregunta');
  if (!visibles.length) return null;
  return (
    <details className="agente-detalle">
      <summary>Registro de ejecución{ejecucionId ? ` #${ejecucionId}` : ''}</summary>
      <ol className="agente-registro">
        {visibles.map((evento, i) => (
          <li key={i} className={evento.evento === 'error_herramienta' ? 'error' : undefined}>
            <span className="agente-registro-etiqueta">{ETIQUETAS[evento.evento]}</span>
            <span className="agente-registro-texto">{describir(evento)}</span>
          </li>
        ))}
      </ol>
    </details>
  );
}
