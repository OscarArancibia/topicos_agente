import { useVoiceReport } from '../hooks/useVoiceReport';
import { CabeceraReporte } from './comunes/CabeceraReporte';
import { CapturaVoz } from './voz/CapturaVoz';
import { ResultadoVoz } from './voz/ResultadoVoz';
import { IconoCalendario } from './voz/IconosVoz';
import '../styles/voz.css';

export function VoiceReport() {
  const voz = useVoiceReport();
  const ocupado = voz.status === 'processing' || voz.status === 'listening';
  return <div className="reporte-vista">
    <section className="tc-tarjeta voz-panel">
      <CabeceraReporte titulo="Análisis por voz (IA)" descripcion="Pregunta en voz alta sobre los incidentes de red; el proveedor seleccionado responde usando las métricas del sistema.">
        <button type="button" className="tc-boton" disabled={ocupado} onClick={voz.loadWeeklySummary}>
          <IconoCalendario />Resumen semanal
        </button>
      </CabeceraReporte>
      <div className="voz-proveedor">
        <label className="tc-etiqueta" htmlFor="proveedor-ia">Proveedor de IA</label>
        <select id="proveedor-ia" className="tc-campo" value={voz.proveedor} disabled={ocupado}
          onChange={e => { voz.cambiarProveedor(e.target.value as 'groq' | 'deepseek'); voz.setResult(null); }}>
          <option value="groq">Groq</option><option value="deepseek">DeepSeek</option>
        </select>
      </div>
      <CapturaVoz voz={voz} />
    </section>
    <ResultadoVoz voz={voz} />
  </div>;
}
