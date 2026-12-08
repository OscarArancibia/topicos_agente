import { ControlVoz } from '../../hooks/useVoiceReport';

export function ResultadoVoz({ voz }: { voz: ControlVoz }) {
  if (!voz.result) return null;
  const { speech } = voz;
  return <section className="tc-tarjeta reporte-respuesta" aria-live="polite">
    <header>
      <div>
        <span className="tc-eyebrow">Respuesta del servicio de IA</span>
        <h3 className="tc-titulo-md">{voz.result.title}</h3>
        {voz.result.query && <p className="tc-pequeno tc-texto-sec">Consulta: {voz.result.query}</p>}
      </div>
      <div className="reporte-acciones">
        {speech.status === 'idle'
          ? <button type="button" className="tc-boton" disabled={!speech.supported} onClick={() => speech.speak(voz.plainText)}>Reproducir respuesta</button>
          : <>
            {speech.status === 'speaking'
              ? <button type="button" className="tc-boton" onClick={speech.pause}>Pausar</button>
              : <button type="button" className="tc-boton" onClick={speech.resume}>Continuar</button>}
            <button type="button" className="tc-boton" onClick={speech.stop}>Detener</button>
          </>}
      </div>
    </header>
    <article>{voz.rendered}</article>
  </section>;
}
