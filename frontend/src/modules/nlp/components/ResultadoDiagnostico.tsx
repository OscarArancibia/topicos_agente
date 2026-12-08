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
  const nivel = resultado?.relevancia?.nivel;
  if (nivel === 'sin_relacion') return <span className="tc-pastilla tc-aviso">Texto no relacionado</span>;
  if (nivel === 'baja_confianza') return <span className="tc-pastilla tc-aviso">Poco concluyente</span>;
  if (resultado) return <span className="tc-pastilla tc-exito">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10" /></svg>
    Análisis completado</span>;
  return <span className="tc-pastilla tc-secundario">En espera</span>;
}

const IconoAviso = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" /><path d="M12 9v4M12 17h.01" />
  </svg>
);

export function ResultadoDiagnostico(props: Propiedades) {
  const { resultado, cargando, error } = props;
  const vacio = cargando ? '…' : '—';
  const relevancia = resultado?.relevancia;
  // Sin términos reconocidos la "predicción" es solo el sesgo del modelo: no se presenta como diagnóstico
  const sinRelacion = relevancia?.nivel === 'sin_relacion';
  const pocoConcluyente = relevancia?.nivel === 'baja_confianza';

  return <section className="tc-tarjeta nlp-diagnostico" aria-labelledby="titulo-diagnostico" aria-live="polite" aria-busy={cargando}>
    <div className="tc-fila">
      <h2 id="titulo-diagnostico" className="tc-subtitulo">Diagnóstico sugerido</h2>
      <Insignia {...props} />
    </div>

    {error
      ? <div className="tc-alerta" role="alert"><span><strong>No se pudo completar el análisis.</strong> {error}</span></div>
      : sinRelacion
        ? <div className="nlp-categoria nlp-categoria-descartada">
            <span className="tc-etiqueta">Categoría predicha</span>
            <span className="nlp-categoria-valor">Sin categoría</span>
          </div>
        : <div className={`nlp-categoria${pocoConcluyente ? ' nlp-categoria-dudosa' : ''}`}>
            <span className="tc-etiqueta">Categoría predicha{pocoConcluyente && ' · poco concluyente'}</span>
            <span className="nlp-categoria-valor">{resultado ? nombreCategoria(resultado.categoria_predecida) : vacio}</span>
          </div>}

    {!error && relevancia?.mensaje && <div className="tc-aviso-banda nlp-relevancia" role="status">
      <IconoAviso /><span>{relevancia.mensaje}</span>
    </div>}

    <div className="nlp-cifras">
      <div className="tc-caja">
        <span className="tc-etiqueta">Probabilidad del modelo</span>
        <span className={`nlp-cifra ${sinRelacion ? 'tc-texto-sec' : 'nlp-valor-primario'}`}>
          {resultado ? (sinRelacion ? 'No aplica' : porcentaje(resultado.probabilidad)) : vacio}</span>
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
