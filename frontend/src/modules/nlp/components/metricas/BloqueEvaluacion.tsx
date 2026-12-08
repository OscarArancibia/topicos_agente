import { ReactNode } from 'react';
import { EvaluacionModelo } from '../../types/nlp.types';
import { aciertos, porcentaje } from '../../utils/formato';
import { TablaMetricas } from './TablaMetricas';
import { MatrizConfusion } from './MatrizConfusion';

interface Propiedades {
  titulo: string;
  evaluacion: EvaluacionModelo;
  parametros?: Record<string, unknown>;
  leyenda?: ReactNode;
}

/** Bloque con encabezado, configuración opcional, métricas por categoría y matriz de confusión. */
export function BloqueEvaluacion({ titulo, evaluacion, parametros, leyenda }: Propiedades) {
  const { correctos, total } = aciertos(evaluacion);
  const tasa = total ? correctos / total : 0;
  return <section className="nlp-bloque" aria-label={titulo}>
    <div className="tc-caja tc-fila">
      <h3 className="tc-titulo-md">{titulo}</h3>
      {leyenda ?? <span className={`tc-mono ${tasa >= 0.999 ? 'nlp-valor-exito' : 'nlp-valor-aviso'}`}>
        {correctos} / {total} aciertos ({porcentaje(tasa)})</span>}
    </div>
    {parametros && Object.keys(parametros).length > 0 && <div className="tc-caja nlp-parametros">
      <span className="tc-etiqueta">Configuración seleccionada:</span>
      {Object.entries(parametros).map(([clave, valor]) =>
        <code key={clave} className="tc-mono nlp-parametro">{clave}: {JSON.stringify(valor)}</code>)}
    </div>}
    <div className="nlp-bloque-tablas">
      <TablaMetricas evaluacion={evaluacion} titulo={`${titulo}: métricas por categoría`} />
      <MatrizConfusion evaluacion={evaluacion} titulo={`${titulo}: matriz de confusión`} />
    </div>
  </section>;
}
