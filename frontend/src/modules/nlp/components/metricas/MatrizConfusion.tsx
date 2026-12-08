import { EvaluacionModelo } from '../../types/nlp.types';
import { abreviatura, nombreCategoria } from '../../utils/formato';

/** Filas: categoría real; columnas: predicción. Diagonal = aciertos; resto con valor = confusiones. */
export function MatrizConfusion({ evaluacion, titulo }: { evaluacion: EvaluacionModelo; titulo: string }) {
  return <div className="tc-tabla-contenedor tc-blanca">
    <table className="tc-tabla tc-compacta nlp-matriz">
      <caption className="tc-oculto">{titulo}. Filas: categoría real; columnas: predicción.</caption>
      <thead><tr>
        <th scope="col">Real ↓ / Pred. →</th>
        {evaluacion.categorias.map(categoria => <th key={categoria} scope="col" className="tc-centro tc-mono"
          title={nombreCategoria(categoria)} aria-label={nombreCategoria(categoria)}>{abreviatura(categoria)}</th>)}
      </tr></thead>
      <tbody>{evaluacion.matriz_confusion.map((fila, i) => <tr key={evaluacion.categorias[i]}>
        <th scope="row" className="tc-mono nlp-fila-categoria">{nombreCategoria(evaluacion.categorias[i])}</th>
        {fila.map((valor, j) => <td key={j}
          className={`tc-mono tc-centro ${i === j ? 'tc-exito' : valor ? 'tc-aviso' : 'tc-texto-sec'}`}>{valor}</td>)}
      </tr>)}</tbody>
    </table>
  </div>;
}
