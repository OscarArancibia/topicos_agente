import { ComparacionModelos as DatosComparacion } from '../../types/nlp.types';
import { modelosOrdenados, nombreModelo } from '../../utils/formato';
import { ComparacionModelos } from './ComparacionModelos';
import { BloqueEvaluacion } from './BloqueEvaluacion';

interface Propiedades {
  datos: DatosComparacion | null;
  cargando: boolean;
  error: string;
  reintentar: () => void;
}

const Leyenda = () => <span className="nlp-leyenda">
  <span className="nlp-valor-exito"><i className="nlp-muestra tc-exito" aria-hidden="true" /> Aciertos</span>
  <span className="nlp-valor-aviso"><i className="nlp-muestra tc-aviso" aria-hidden="true" /> Confusiones</span>
</span>;

/** Pestaña de evaluación. Los valores vienen de los resultados guardados del entrenamiento (GET /nlp/metricas/). */
export function PanelMetricas({ datos, cargando, error, reintentar }: Propiedades) {
  if (cargando) return <p className="tc-tarjeta tc-vacio" role="status">Cargando métricas guardadas…</p>;
  if (error) return <div className="tc-alerta" role="alert"><span>{error}</span>
    <button type="button" className="tc-boton" onClick={reintentar}>Reintentar</button></div>;
  if (!datos) return null;

  const modelos = modelosOrdenados(datos);
  const revision = datos.revision_adicional;
  const nombres = modelos.map(([nombre]) => nombreModelo(nombre));
  const bloques = modelos.length + (revision ? 1 : 0);

  return <div className="nlp-evaluacion">
    <div className="tc-aviso-banda" role="note">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 3 2 20h20z" /><path d="M12 10v4M12 17h.01" /></svg>
      <div className="tc-fila nlp-aviso-texto">
        <span>{datos.advertencia}</span>
        <span className="tc-mono">Resultados guardados · sin reentrenamiento</span>
      </div>
    </div>

    <div className="nlp-resumen-modelos">
      <article className="tc-tarjeta nlp-modelo-elegido">
        <div>
          <span className="tc-eyebrow">Validación y resultados</span>
          <h2 className="tc-subtitulo">Modelo seleccionado: {nombreModelo(datos.modelo_elegido)}</h2>
          <p className="tc-pequeno tc-texto-sec">{datos.criterio}.</p>
        </div>
        <div className="nlp-cantidades">
          <div className="tc-caja"><span className="tc-etiqueta">Test de plantillas</span>
            <strong className="tc-titulo-md">{datos.cantidad_prueba} textos</strong></div>
          <div className="tc-caja"><span className="tc-etiqueta">Entrenamiento</span>
            <strong className="tc-titulo-md">{datos.cantidad_entrenamiento} textos</strong></div>
        </div>
      </article>
      <ComparacionModelos datos={datos} />
    </div>

    <article className="tc-tarjeta nlp-detalle" aria-labelledby="titulo-detalle">
      <header className="tc-fila nlp-detalle-cabecera">
        <div>
          <h2 id="titulo-detalle" className="tc-subtitulo">Métricas por categoría y matrices de confusión</h2>
          <p className="tc-pequeno tc-texto-sec">
            Desglose completo de {nombres.join(', ')}{revision ? ` y los ${revision.casos.length} casos adicionales` : ''}.
          </p>
        </div>
        <span className="tc-pastilla tc-mono tc-secundario">{bloques} bloques de evaluación</span>
      </header>

      {modelos.map(([nombre, resultado], i) => <BloqueEvaluacion key={nombre}
        titulo={`${nombreModelo(nombre)}: ${i === 0 ? 'categorías, matriz y configuración' : 'categorías y matriz de confusión'}`}
        evaluacion={resultado.prueba} parametros={resultado.mejores_parametros} />)}

      {revision
        ? <BloqueEvaluacion evaluacion={revision} leyenda={<Leyenda />}
            titulo={`Métricas y matriz de los casos adicionales (${revision.casos.length} textos)`} />
        : <p className="tc-pequeno tc-texto-sec">No hay evaluación adicional disponible para el pipeline actual.</p>}
      {revision && <p className="tc-pequeno tc-texto-sec">{revision.origen} Solo se evaluó el pipeline ganador, sin reentrenarlo: es una muestra pequeña y distinta que no estima el rendimiento en una red real.</p>}
    </article>
  </div>;
}
