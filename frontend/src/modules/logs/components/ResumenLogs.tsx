import { LogSeverity, RespuestaLogs } from '../types/logs.types';
import { SEVERIDADES, TONO_SEVERIDAD } from '../utils/formato';

interface Propiedades {
  resumen?: RespuestaLogs['resumen'];
  activa?: string;
  elegir: (severidad: LogSeverity | undefined) => void;
}

/** Conteo por severidad; cada pastilla filtra (o quita el filtro) al pulsarla. */
export function ResumenLogs({ resumen, activa, elegir }: Propiedades) {
  return <div className="logs-conteo" role="group" aria-label="Registros por severidad">
    {SEVERIDADES.map(severidad => {
      const seleccionada = activa === severidad;
      return <button key={severidad} type="button" aria-pressed={seleccionada}
        className={`tc-pastilla tc-mono logs-chip ${TONO_SEVERIDAD[severidad]}${seleccionada ? ' activa' : ''}`}
        onClick={() => elegir(seleccionada ? undefined : severidad)}>
        {severidad}: {resumen?.por_severidad?.[severidad] ?? '–'}
      </button>;
    })}
  </div>;
}
