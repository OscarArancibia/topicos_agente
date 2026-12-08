import { KeyboardEvent, useState } from 'react';
import { useNlp } from '../hooks/useNlp';
import { useMetricas } from '../hooks/useMetricas';
import { metodoElegido, nombreMetodo, nombreModelo } from '../utils/formato';
import { FormularioIncidente } from './FormularioIncidente';
import { ResultadoDiagnostico } from './ResultadoDiagnostico';
import { PasosPreprocesamiento } from './PasosPreprocesamiento';
import { PesosTfidf } from './PesosTfidf';
import { PanelMetricas } from './metricas/PanelMetricas';
import '@/shared/styles/tema-claro.css';
import '../styles/nlp.css';

type Pestana = 'preprocesamiento' | 'evaluacion';
const PESTANAS: { id: Pestana; titulo: string }[] = [
  { id: 'preprocesamiento', titulo: 'Preprocesamiento y TF-IDF' },
  { id: 'evaluacion', titulo: 'Evaluación de los modelos' },
];

export function NlpDashboard() {
  const [texto, cambiarTexto] = useState('');
  const [pestana, cambiarPestana] = useState<Pestana>('preprocesamiento');
  const { analysis, loading, error, analyze, clear } = useNlp();
  const metricas = useMetricas();
  const metodo = analysis?.preprocesamiento.metodo ?? (metricas.datos ? metodoElegido(metricas.datos) : undefined);

  // Flechas izquierda/derecha entre pestañas (patrón WAI-ARIA tabs)
  function teclaPestana(evento: KeyboardEvent<HTMLButtonElement>) {
    if (evento.key !== 'ArrowRight' && evento.key !== 'ArrowLeft') return;
    const siguiente = PESTANAS[(PESTANAS.findIndex(p => p.id === pestana) + 1) % PESTANAS.length];
    cambiarPestana(siguiente.id);
    document.getElementById(`pestana-${siguiente.id}`)?.focus();
  }

  return <div className="tema-claro nlp-pagina">
    <header className="tc-cabecera">
      <div>
        <span className="tc-eyebrow">Análisis de texto · Mi Red</span>
        <h1 className="tc-titulo">Clasificación de incidentes de red</h1>
        <p className="tc-texto-sec">Describe un incidente para consultar su categoría, inspeccionar el cálculo TF-IDF y revisar la evaluación de los modelos.</p>
      </div>
      {metricas.datos && <span className="tc-pastilla tc-mono tc-secundario nlp-modelo-activo">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true"><circle cx="12" cy="12" r="3" /><path d="M12 2v4M12 18v4M2 12h4M18 12h4" /></svg>
        {nombreModelo(metricas.datos.modelo_elegido)} · {nombreMetodo(metodoElegido(metricas.datos))}
      </span>}
    </header>

    {/* Barra de análisis: fija sobre las pestañas */}
    <section className="nlp-superior" aria-label="Entrada de incidente y diagnóstico sugerido">
      <FormularioIncidente texto={texto} cargando={loading} completado={Boolean(analysis)} metodo={metodo}
        cambiarTexto={valor => { cambiarTexto(valor); if (analysis || error) clear(); }}
        analizar={() => { void analyze(texto); }}
        limpiar={() => { cambiarTexto(''); clear(); }} />
      <ResultadoDiagnostico resultado={analysis} cargando={loading} error={error} />
    </section>

    <section className="nlp-vistas">
      <div className="tc-fila nlp-vistas-cabecera">
        <div role="tablist" aria-label="Vistas de análisis NLP" className="tc-pestanas">
          {PESTANAS.map(p => <button key={p.id} id={`pestana-${p.id}`} type="button" role="tab" className="tc-pestana"
            aria-selected={pestana === p.id} aria-controls={`panel-${p.id}`} tabIndex={pestana === p.id ? 0 : -1}
            onClick={() => cambiarPestana(p.id)} onKeyDown={teclaPestana}>{p.titulo}</button>)}
        </div>
        <span className="tc-pequeno tc-texto-sec">Cambia de pestaña para inspeccionar el desglose del texto o las métricas de validación.</span>
      </div>

      <div id="panel-preprocesamiento" role="tabpanel" aria-labelledby="pestana-preprocesamiento" hidden={pestana !== 'preprocesamiento'}>
        {analysis
          ? <div className="nlp-preprocesamiento tc-entrar">
              <PasosPreprocesamiento pasos={analysis.preprocesamiento} />
              <PesosTfidf pasos={analysis.preprocesamiento} />
            </div>
          : <p className="tc-tarjeta tc-vacio">{loading ? 'Procesando la descripción…' : 'Analiza un incidente para ver su normalización, tokens, raíces y pesos TF-IDF.'}</p>}
      </div>

      <div id="panel-evaluacion" role="tabpanel" aria-labelledby="pestana-evaluacion" hidden={pestana !== 'evaluacion'}>
        <PanelMetricas {...metricas} />
      </div>
    </section>
  </div>;
}
