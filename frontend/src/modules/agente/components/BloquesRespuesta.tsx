import { BloqueRespuesta, FragmentoRespuesta } from '../types/agente.types';

export const Fragmento = ({ fragmento }: { fragmento: FragmentoRespuesta }) => {
  switch (fragmento.tipo) {
    case 'destacado': return <strong>{fragmento.valor}</strong>;
    case 'referencia': return <span className="agente-referencia">{fragmento.valor}</span>;
    case 'codigo': return <span className="agente-codigo">{fragmento.valor}</span>;
    default: return <>{fragmento.valor}</>;
  }
};

const Linea = ({ fragmentos }: { fragmentos: FragmentoRespuesta[] }) => (
  <>{fragmentos.map((fragmento, i) => <Fragmento key={i} fragmento={fragmento} />)}</>
);

const Bloque = ({ bloque }: { bloque: BloqueRespuesta }) => {
  switch (bloque.tipo) {
    case 'titulo':
      return <h3 className="agente-md-titulo"><Linea fragmentos={bloque.fragmentos} /></h3>;
    case 'aviso':
      return <p className="agente-md-aviso"><Linea fragmentos={bloque.fragmentos} /></p>;
    case 'lista': {
      const Etiqueta = bloque.ordenada ? 'ol' : 'ul';
      return (
        <Etiqueta className="agente-md-lista">
          {bloque.items.map((item, i) => <li key={i}><Linea fragmentos={item} /></li>)}
        </Etiqueta>
      );
    }
    case 'tabla':
      return (
        <div className="agente-md-tabla-contenedor">
          <table className="agente-md-tabla">
            <thead>
              <tr>
                {bloque.cabecera.map((celda, i) => (
                  <th key={i} scope="col" className={bloque.numericas[i] ? 'numerica' : undefined}><Linea fragmentos={celda} /></th>
                ))}
              </tr>
            </thead>
            <tbody>
              {bloque.filas.map((fila, i) => (
                <tr key={i}>
                  {fila.map((celda, j) => (
                    <td key={j} className={bloque.numericas[j] ? 'numerica' : undefined}><Linea fragmentos={celda} /></td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    default:
      return <p><Linea fragmentos={bloque.fragmentos} /></p>;
  }
};

export function BloquesRespuesta({ bloques, className }: { bloques: BloqueRespuesta[]; className?: string }) {
  return (
    <div className={className}>
      {bloques.map((bloque, i) => <Bloque key={i} bloque={bloque} />)}
    </div>
  );
}
