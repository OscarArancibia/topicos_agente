import { NlpAnalysisResponse } from '../types/nlp.types';
import { nombreCategoria, porcentaje } from '../utils/formato';

interface Propiedades {
  resultado: NlpAnalysisResponse | null;
  cargando: boolean;
  error: string | null;
}

function Insignia({ cargando, error, resultado }: Propiedades) {
  if (cargando) return <span className="tc-pastilla tc-terciario"><span className="tc-spinner" aria-hidden="true" />Analizando</span>;
  if (error) return <span className="tc-pastilla tc-error">Sin resultado</span>;
  if (resultado) return <span className="tc-pastilla tc-exito">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10" /></svg>
    Análisis completado</span>;
  return <span className="tc-pastilla tc-secundario">En espera</span>;
}

export function ResultadoDiagnostico(props: Propiedades) {
  const { resultado, cargando, error } = props;
  const vacio = cargando ? '…' : '—';
  return <section className="tc-tarjeta nlp-diagnostico" aria-labelledby="titulo-diagnostico" aria-live="polite" aria-busy={cargando}>
    <div className="tc-fila">
      <h2 id="titulo-diagnostico" className="tc-subtitulo">Diagnóstico sugerido</h2>
      <Insignia {...props} />
    </div>

    {error
      ? <div className="tc-alerta" role="alert"><span><strong>No se pudo completar el análisis.</strong> {error}</span></div>
      : <div className="nlp-categoria">
          <span className="tc-etiqueta">Categoría predicha</span>
          <span className="nlp-categoria-valor">{resultado ? nombreCategoria(resultado.categoria_predecida) : vacio}</span>
        </div>}

    <div className="nlp-cifras">
      <div className="tc-caja">
        <span className="tc-etiqueta">Probabilidad del modelo</span>
        <span className="nlp-cifra nlp-valor-primario">{resultado ? porcentaje(resultado.probabilidad) : vacio}</span>
      </div>
      <div className="tc-caja">
        <span className="tc-etiqueta">Tiempo de inferencia</span>
        <span className="nlp-cifra">{resultado ? `${resultado.tiempo_inferencia_ms} ms` : vacio}</span>
      </div>
    </div>

    <p className="tc-pequeno tc-texto-sec nlp-nota">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></svg>
      <span>La categoría es una sugerencia para revisión técnica. Esta consulta no modifica tickets.</span>
    </p>
  </section>;
}
