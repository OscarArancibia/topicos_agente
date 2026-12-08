import { useEffect, useState } from 'react';
import { nombreMetodo } from '../utils/formato';

interface Propiedades {
  cargando: boolean;
  completado: boolean;
  metodo?: string;
}

const TOTAL = 6;

/** Franja de las 6 etapas. La API ya terminó cuando se ilumina: la secuencia solo presenta el resultado. */
export function EtapasPipeline({ cargando, completado, metodo }: Propiedades) {
  const [iluminadas, cambiarIluminadas] = useState(0);
  useEffect(() => {
    cambiarIluminadas(0);
    if (!completado) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      cambiarIluminadas(TOTAL);
      return;
    }
    const temporizadores = Array.from({ length: TOTAL }, (_, i) =>
      window.setTimeout(() => cambiarIluminadas(i + 1), (i + 1) * 120));
    return () => temporizadores.forEach(window.clearTimeout);
  }, [completado, metodo]);

  const etapas = ['Normalización', 'Tokenización', 'Stop words', nombreMetodo(metodo), 'N-gramas', 'TF-IDF'];
  const estado = cargando ? 'Procesando la descripción…' : completado ? 'Procesamiento completado' : 'Pendiente de análisis';

  return <div className="nlp-etapas">
    <div className="tc-fila">
      <span className="tc-etiqueta" role="status">{estado}</span>
      <span className={`tc-mono ${completado ? 'nlp-valor-exito' : 'tc-texto-sec'}`}>{completado ? iluminadas : 0} / {TOTAL} etapas</span>
    </div>
    <ol className={`nlp-etapas-lista${cargando ? ' procesando' : ''}`} aria-label="Etapas del pipeline">
      {etapas.map((etapa, i) => {
        const lista = completado && i < iluminadas;
        return <li key={etapa} className={lista ? 'lista' : ''}>
          {lista
            ? <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="m8 12 3 3 5-6" /></svg>
            : <span className="nlp-etapa-numero" aria-hidden="true">{i + 1}</span>}
          <span className="nlp-etapa-nombre">{etapa}</span>
        </li>;
      })}
    </ol>
  </div>;
}
