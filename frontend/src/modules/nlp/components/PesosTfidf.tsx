import { PasosNlp } from '../types/nlp.types';

/** El backend devuelve hasta 30 términos; por encima no se puede afirmar qué raíces quedaron fuera. */
const LIMITE_TERMINOS = 30;

function Lectura({ pasos }: { pasos: PasosNlp }) {
  const [primero, segundo] = pasos.caracteristicas_tfidf;
  const terminos = new Set(pasos.caracteristicas_tfidf.map(t => t.termino));
  const fuera = pasos.caracteristicas_tfidf.length < LIMITE_TERMINOS
    ? [...new Set(pasos.tokens_procesados)].filter(token => !terminos.has(token))
    : [];
  if (!primero) return <p className="tc-pequeno tc-texto-sec">Ningún término del texto está en el vocabulario del modelo: la predicción puede ser poco informativa.</p>;
  return <p className="tc-pequeno tc-texto-sec">
    El término <code className="tc-mono nlp-codigo">{primero.termino}</code> concentra el mayor peso ({primero.peso.toFixed(4)})
    {segundo && <>, seguido de <code className="tc-mono nlp-codigo">{segundo.termino}</code> ({segundo.peso.toFixed(4)})</>}.
    {fuera.length > 0 && <> {fuera.length === 1 ? 'La raíz' : 'Las raíces'} {fuera.map((t, i) =>
      <span key={t}>{i > 0 && ', '}<code className="tc-mono nlp-codigo">{t}</code></span>)} no {fuera.length === 1 ? 'forma' : 'forman'} parte del vocabulario aprendido.</>}
  </p>;
}

export function PesosTfidf({ pasos }: { pasos: PasosNlp }) {
  return <article className="tc-tarjeta nlp-panel" aria-labelledby="titulo-tfidf">
    <header className="nlp-panel-cabecera">
      <div className="nlp-panel-titulo">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><path d="M6 20V10M12 20V4M18 20v-7" /></svg>
        <h2 id="titulo-tfidf" className="tc-subtitulo">Pesos TF-IDF</h2>
      </div>
      <span className="tc-mono tc-texto-sec">N-gramas [{pasos.rango_ngramas.join(', ')}]</span>
    </header>
    <p className="tc-pequeno tc-texto-sec">Ponderación final de cada término activo en el vector de características utilizado por el clasificador.</p>

    {pasos.caracteristicas_tfidf.length > 0 && <div className="tc-tabla-contenedor tc-blanca">
      <table className="tc-tabla">
        <thead><tr><th scope="col">Término</th><th scope="col" className="tc-derecha">Peso</th><th scope="col" className="nlp-columna-aporte">Aporte</th></tr></thead>
        <tbody>{pasos.caracteristicas_tfidf.map(({ termino, peso }, i) => <tr key={termino}>
          <td className="tc-mono">{termino}</td>
          <td className="tc-mono tc-derecha nlp-valor-primario">{peso.toFixed(4)}</td>
          <td><div className="nlp-barra" role="img" aria-label={`${(peso * 100).toFixed(1)} %`}>
            <span className={i === 0 ? 'principal' : ''} style={{ width: `${Math.min(peso, 1) * 100}%` }} />
          </div></td>
        </tr>)}</tbody>
      </table>
    </div>}

    <div className="nlp-lectura">
      <span className="tc-etiqueta nlp-lectura-titulo">Lectura del vector</span>
      <Lectura pasos={pasos} />
    </div>
  </article>;
}
