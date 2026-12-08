interface Props {
  sugerencias: string[];
  onElegir: (texto: string) => void;
}

export function SugerenciasConsulta({ sugerencias, onElegir }: Props) {
  return (
    <div className="agente-sugerencias" role="group" aria-label="Consultas sugeridas">
      {sugerencias.map(texto => (
        <button key={texto} type="button" className="agente-chip" onClick={() => onElegir(texto)}>
          {texto}
        </button>
      ))}
    </div>
  );
}
