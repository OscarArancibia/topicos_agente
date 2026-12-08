import { FragmentoRespuesta, MensajeRespuesta } from '../types/agente.types';

const Fragmento = ({ fragmento }: { fragmento: FragmentoRespuesta }) => {
  switch (fragmento.tipo) {
    case 'destacado': return <strong>{fragmento.valor}</strong>;
    case 'referencia': return <span className="agente-referencia">{fragmento.valor}</span>;
    case 'codigo': return <span className="agente-codigo">{fragmento.valor}</span>;
    default: return <>{fragmento.valor}</>;
  }
};

export function RespuestaAgente({ mensaje }: { mensaje: MensajeRespuesta }) {
  const { metadatos } = mensaje;
  return (
    <article className="agente-tarjeta">
      <p className="agente-respuesta">
        {mensaje.contenido.map((fragmento, i) => <Fragmento key={i} fragmento={fragmento} />)}
      </p>
      {metadatos && (
        <footer className="agente-metadatos">
          <div className="agente-datos-usados">
            <span>Datos usados</span>
            {metadatos.herramientas.map(h => <span key={h} className="agente-etiqueta-herramienta">{h}</span>)}
          </div>
          <p className="agente-mono">
            Tipo: {metadatos.tipo} · Confianza {metadatos.confianza.toFixed(2)} · {metadatos.consultas} consultas · {metadatos.estado}
          </p>
        </footer>
      )}
    </article>
  );
}
