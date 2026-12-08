import { EvaluacionModelo, MetricasCategoria } from '../../types/nlp.types';
import { nombreCategoria, porcentaje, tonoMetrica } from '../../utils/formato';

export function TablaMetricas({ evaluacion, titulo }: { evaluacion: EvaluacionModelo; titulo: string }) {
  return <div className="tc-tabla-contenedor tc-blanca">
    <table className="tc-tabla tc-compacta">
      <caption className="tc-oculto">{titulo}</caption>
      <thead><tr>
        <th scope="col">Categoría</th>
        <th scope="col" className="tc-derecha">Prec.</th>
        <th scope="col" className="tc-derecha">Recall</th>
        <th scope="col" className="tc-derecha">F1</th>
        <th scope="col" className="tc-derecha">Casos</th>
      </tr></thead>
      <tbody>{evaluacion.categorias.map(categoria => {
        const valores = evaluacion.reporte[categoria] as MetricasCategoria | undefined;
        if (!valores) return null;
        return <tr key={categoria}>
          <th scope="row" className="tc-mono nlp-fila-categoria">{nombreCategoria(categoria)}</th>
          <td className="tc-mono tc-derecha">{porcentaje(valores.precision)}</td>
          <td className="tc-mono tc-derecha">{porcentaje(valores.recall)}</td>
          <td className={`tc-mono tc-derecha ${tonoMetrica(valores['f1-score'])}`}>{porcentaje(valores['f1-score'])}</td>
          <td className="tc-mono tc-derecha tc-texto-sec">{valores.support}</td>
        </tr>;
      })}</tbody>
    </table>
  </div>;
}
