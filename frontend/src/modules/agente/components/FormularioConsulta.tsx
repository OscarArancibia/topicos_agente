import { FormEvent, KeyboardEvent, RefObject } from 'react';
import { IconoEnviar } from './IconosAgente';

interface Props {
  valor: string;
  onCambiar: (valor: string) => void;
  onEnviar: () => void;
  campoRef: RefObject<HTMLTextAreaElement>;
}

export function FormularioConsulta({ valor, onCambiar, onEnviar, campoRef }: Props) {
  const enviar = (evento: FormEvent) => {
    evento.preventDefault();
    onEnviar();
  };

  // Enter envía; Shift+Enter agrega un salto de línea
  const alPresionar = (evento: KeyboardEvent<HTMLTextAreaElement>) => {
    if (evento.key === 'Enter' && !evento.shiftKey && !evento.nativeEvent.isComposing) {
      evento.preventDefault();
      onEnviar();
    }
  };

  return (
    <form className="agente-formulario" onSubmit={enviar}>
      <textarea
        ref={campoRef}
        rows={2}
        value={valor}
        onChange={e => onCambiar(e.target.value)}
        onKeyDown={alPresionar}
        aria-label="Pregunta sobre tickets, equipos o registros"
        placeholder="Pregunta sobre tickets, equipos o registros..."
      />
      <button type="submit" className="agente-enviar" disabled={!valor.trim()}>
        <IconoEnviar />
        <span>Enviar</span>
      </button>
    </form>
  );
}
