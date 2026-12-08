import { useState } from 'react';
import { AuditLogItem } from '../types/logs.types';
import { fechaLog } from '../utils/formato';

export function DetalleLog({ registro, cerrar }: { registro: AuditLogItem; cerrar: () => void }) {
  const [aviso, cambiarAviso] = useState('');
  async function copiar() {
    try { await navigator.clipboard.writeText(JSON.stringify(registro, null, 2)); cambiarAviso('Registro copiado.'); }
    catch { cambiarAviso('No se pudo acceder al portapapeles.'); }
  }
  return <section className="tc-tarjeta logs-detalle tc-entrar" aria-label="Detalle del registro seleccionado">
    <header className="tc-fila">
      <h2 className="tc-titulo-md">Registro #{registro.id}</h2>
      <button type="button" className="tc-boton" onClick={cerrar}>Cerrar detalle</button>
    </header>
    <p className="tc-mono tc-texto-sec">{fechaLog(registro.timestamp)} · {registro.method} · {registro.path}</p>
    <h3 className="tc-etiqueta">Mensaje</h3>
    <pre className="tc-caja tc-mono">{registro.message || 'Este registro no contiene un mensaje adicional.'}</pre>
    <div className="tc-fila">
      <button type="button" className="tc-boton" onClick={() => { void copiar(); }}>Copiar registro JSON</button>
      <span className="tc-pequeno tc-texto-sec" role="status">{aviso}</span>
    </div>
  </section>;
}
