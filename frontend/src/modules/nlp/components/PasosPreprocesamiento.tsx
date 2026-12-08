import { ReactNode } from 'react';
import { PasosNlp } from '../types/nlp.types';

function Paso({ titulo, detalle, children }: { titulo: string; detalle?: ReactNode; children: ReactNode }) {
  return <div className="tc-caja nlp-paso">
    <div className="tc-fila"><h3 className="tc-titulo-md">{titulo}</h3>{detalle && <span className="tc-mono tc-texto-sec">{detalle}</span>}</div>
    {children}
  </div>;
}

function Fichas({ valores, clase = 'nlp-ficha', vacio = 'Ninguno' }: { valores: string[]; clase?: string; vacio?: string }) {
  if (!valores.length) return <p className="tc-pequeno tc-texto-sec">{vacio}</p>;
  return <ul className="nlp-fichas">{valores.map((valor, i) => <li key={`${valor}-${i}`} className={`tc-mono ${clase}`}>{valor}</li>)}</ul>;
}

export function PasosPreprocesamiento({ pasos }: { pasos: PasosNlp }) {
  const stemming = pasos.metodo === 'stemming';
  const conNgramas = (pasos.rango_ngramas[1] ?? 1) > 1;
  const total = conNgramas ? 5 : 4;
  return <article className="tc-tarjeta nlp-panel" aria-labelledby="titulo-pasos">
    <header className="nlp-panel-cabecera">
      <div className="nlp-panel-titulo">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><rect x="3" y="3" width="6" height="6" rx="1" /><rect x="15" y="15" width="6" height="6" rx="1" /><path d="M6 9v4a2 2 0 0 0 2 2h7" /></svg>
        <h2 id="titulo-pasos" className="tc-subtitulo">Preprocesamiento paso a paso</h2>
      </div>
      <span className="tc-mono tc-texto-sec">{total} etapas</span>
    </header>

    <div className="nlp-pasos">
      <Paso titulo="1. Normalización" detalle="minúsculas · sin acentos">
        <p className="tc-mono nlp-normalizado">{pasos.texto_normalizado || 'El texto quedó vacío.'}</p>
      </Paso>

      <Paso titulo="2. Tokenización" detalle={`${pasos.tokens.length} tokens`}>
        <Fichas valores={pasos.tokens} />
      </Paso>

      <Paso titulo="3. Filtrado de Stop words">
        <div className="nlp-columnas">
          <div><span className="tc-etiqueta">Stop words eliminadas ({pasos.palabras_eliminadas.length})</span>
            <Fichas valores={pasos.palabras_eliminadas} clase="nlp-ficha nlp-ficha-tachada" vacio="Ninguna" /></div>
          <div><span className="tc-etiqueta">Tokens sin stop words ({pasos.tokens_sin_palabras_vacias.length})</span>
            <Fichas valores={pasos.tokens_sin_palabras_vacias} clase="nlp-ficha nlp-ficha-secundaria" /></div>
        </div>
      </Paso>

      <Paso titulo={stemming ? '4. Stemming: raíces' : '4. Lematización: lemas'}
        detalle={<span className="nlp-valor-primario">{stemming ? 'SpanishStemmer (Snowball)' : 'spaCy es_core_news_sm'}</span>}>
        <Fichas valores={pasos.tokens_procesados} clase="nlp-ficha nlp-ficha-primaria" />
      </Paso>

      {conNgramas && <Paso titulo="5. N-gramas" detalle={`rango ${pasos.rango_ngramas.join(' a ')}`}>
        <Fichas valores={pasos.ngramas} />
      </Paso>}
    </div>
  </article>;
}
