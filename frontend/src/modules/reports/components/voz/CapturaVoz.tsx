import { ControlVoz } from '../../hooks/useVoiceReport';
import { MicrofonoAnimado } from './MicrofonoAnimado';
import { TranscripcionVoz } from './TranscripcionVoz';
import { IconoEnviar } from './IconosVoz';

export function CapturaVoz({ voz }: { voz: ControlVoz }) {
  const ocupado = voz.status === 'processing' || voz.status === 'listening';
  return <div className="voz-captura">
    <MicrofonoAnimado voz={voz} />
    <TranscripcionVoz voz={voz} />
    <form className="voz-consulta" onSubmit={e => { e.preventDefault(); void voz.sendQuery(voz.typedQuery); }}>
      <label className="tc-etiqueta" htmlFor="consulta-reporte">También puedes escribir tu consulta</label>
      <div className="voz-consulta-fila">
        <textarea id="consulta-reporte" className="tc-campo" value={voz.typedQuery} maxLength={1000} rows={2}
          placeholder="Escribe una pregunta sobre los incidentes…" disabled={ocupado} onChange={e => voz.setTypedQuery(e.target.value)} />
        <button type="submit" className="tc-boton tc-boton-primario" disabled={!voz.typedQuery.trim() || ocupado}>
          {voz.status === 'processing' ? <span className="tc-spinner" aria-hidden="true" /> : <IconoEnviar />}
          {voz.status === 'processing' ? 'Generando…' : 'Generar'}
        </button>
      </div>
    </form>
    {voz.status === 'processing' && <div className="voz-procesando-aviso" role="status">
      <span className="tc-spinner" aria-hidden="true" />Generando reporte…
      <button type="button" className="tc-boton" onClick={voz.cancelRequest}>Cancelar</button>
    </div>}
    {voz.status === 'error' && <div className="tc-alerta voz-error" role="alert"><span>{voz.errorMessage}</span>
      {voz.requestError && voz.lastQuery &&
        <button type="button" className="tc-boton" onClick={() => { void voz.sendQuery(voz.lastQuery); }}>Reintentar</button>}
    </div>}
  </div>;
}
