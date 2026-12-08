import { ComparacionModelos as DatosComparacion } from '../../types/nlp.types';
import { modelosOrdenados, nombreModelo, porcentaje, promedio, tonoMetrica } from '../../utils/formato';

export function ComparacionModelos({ datos }: { datos: DatosComparacion }) {
  return <article className="tc-tarjeta nlp-comparacion" aria-labelledby="titulo-comparacion">
    <h2 id="titulo-comparacion" className="tc-subtitulo">Comparación de clasificadores</h2>
    <div className="tc-tabla-contenedor tc-blanca">
      <table className="tc-tabla">
        <thead><tr>
          <th scope="col">Modelo</th>
          <th scope="col" className="tc-derecha">F1 macro val.</th>
          <th scope="col" className="tc-derecha">Accuracy</th>
          <th scope="col" className="tc-derecha">Precision macro</th>
          <th scope="col" className="tc-derecha">Recall macro</th>
          <th scope="col" className="tc-derecha">F1 macro prueba</th>
        </tr></thead>
        <tbody>{modelosOrdenados(datos).map(([nombre, resultado]) => {
          const macro = promedio(resultado.prueba);
          const activo = nombre === datos.modelo_elegido;
          const celdas = [resultado.f1_macro_validacion, resultado.prueba.accuracy, macro.precision, macro.recall, macro['f1-score']];
          return <tr key={nombre} className={activo ? 'nlp-fila-activa' : ''}>
            <th scope="row" className="tc-titulo-md nlp-modelo">
              <span>{nombreModelo(nombre)}</span>
              {activo && <span className="tc-pastilla tc-primario">Activo</span>}
            </th>
            {celdas.map((valor, i) => <td key={i} className={`tc-mono tc-derecha ${tonoMetrica(valor)}`}>{porcentaje(valor)}</td>)}
          </tr>;
        })}</tbody>
      </table>
    </div>
  </article>;
}
