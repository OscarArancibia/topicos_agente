import { FormEvent } from 'react';
import { EtapasPipeline } from './EtapasPipeline';

interface Propiedades {
  texto: string;
  cargando: boolean;
  completado: boolean;
  metodo?: string;
  cambiarTexto: (texto: string) => void;
  analizar: () => void;
  limpiar: () => void;
}

const MAXIMO = 2000;

export function FormularioIncidente({ texto, cargando, completado, metodo, cambiarTexto, analizar, limpiar }: Propiedades) {
  function enviar(evento: FormEvent) { evento.preventDefault(); analizar(); }
  return <form className="tc-tarjeta nlp-formulario" onSubmit={enviar}>
    <div className="nlp-formulario-entrada">
      <div className="tc-fila">
        <label htmlFor="descripcion-nlp" className="tc-titulo-md">Descripción del incidente</label>
        <span className="tc-mono tc-texto-sec" id="contador-nlp">{texto.length} / {MAXIMO} caracteres</span>
      </div>
      <textarea id="descripcion-nlp" className="tc-campo nlp-texto" rows={3} required minLength={10} maxLength={MAXIMO}
        aria-describedby="contador-nlp limite-nlp" placeholder="Describe los síntomas que observas en la red…"
        value={texto} disabled={cargando} onChange={e => cambiarTexto(e.target.value)} />
      <div className="tc-fila">
        <div className="nlp-acciones">
          <button type="submit" className="tc-boton tc-boton-primario" disabled={cargando}>
            {cargando
              ? <span className="tc-spinner" aria-hidden="true" />
              : <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M9 3a4 4 0 0 0-4 4 3 3 0 0 0-2 5 3 3 0 0 0 2 5 4 4 0 0 0 7 1V4a3 3 0 0 0-3-1z" /><path d="M15 3a4 4 0 0 1 4 4 3 3 0 0 1 2 5 3 3 0 0 1-2 5 4 4 0 0 1-7 1" /></svg>}
            {cargando ? 'Analizando…' : 'Analizar incidente'}
          </button>
          <button type="button" className="tc-boton nlp-boton-limpiar" disabled={cargando} onClick={limpiar}>Limpiar</button>
        </div>
        <span className="tc-pequeno tc-texto-sec" id="limite-nlp">Mínimo 10 caracteres</span>
      </div>
    </div>
    <EtapasPipeline cargando={cargando} completado={completado} metodo={metodo} />
  </form>;
}
