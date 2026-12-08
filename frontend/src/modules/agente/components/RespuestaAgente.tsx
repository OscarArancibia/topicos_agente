import { ClasificacionIncidencia, MensajeRespuesta } from '../types/agente.types';
import { BloquesRespuesta, Fragmento } from './BloquesRespuesta';
import { IconoInfo } from './IconosAgente';
import { RegistroEjecucion } from './RegistroEjecucion';

const NIVEL_RELEVANCIA: Record<ClasificacionIncidencia['relevancia']['nivel'], string> = {
  adecuada: 'texto reconocido',
  baja_confianza: 'poco concluyente',
  sin_relacion: 'sin términos de red',
};

/** Franja con el resultado real del clasificador del primer parcial. */
const Clasificacion = ({ clasificacion }: { clasificacion: ClasificacionIncidencia }) => (
  <div className="agente-clasificacion" aria-label="Resultado del clasificador de incidencias">
    <span className="agente-clasificacion-etiqueta">Clasificador de incidencias</span>
    <span className="agente-clasificacion-categoria">{clasificacion.categoria}</span>
    <span className="agente-mono">{(clasificacion.probabilidad * 100).toFixed(1)} %</span>
    <span className={`agente-clasificacion-nivel ${clasificacion.relevancia.nivel}`}>
      {NIVEL_RELEVANCIA[clasificacion.relevancia.nivel]}
    </span>
    <span className="agente-mono agente-clasificacion-tiempo">{clasificacion.tiempo_inferencia_ms} ms</span>
  </div>
);

export function RespuestaAgente({ mensaje }: { mensaje: MensajeRespuesta }) {
  const { metadatos, secciones } = mensaje;
  const servicioCaido = mensaje.ruta === 'servicio_no_disponible';
  return (
    <article className={`agente-tarjeta${servicioCaido ? ' aviso' : ''}`}>
      {mensaje.clasificacion && <Clasificacion clasificacion={mensaje.clasificacion} />}

      {secciones ? (
        <BloquesRespuesta bloques={secciones.cuerpo} className="agente-respuesta agente-md" />
      ) : (
        <p className="agente-respuesta">
          {mensaje.contenido.map((fragmento, i) => <Fragmento key={i} fragmento={fragmento} />)}
        </p>
      )}

      {secciones && secciones.limitaciones.length > 0 && (
        <aside className="agente-nota" aria-label="Limitaciones de la respuesta">
          <span className="agente-nota-titulo"><IconoInfo /> Ten en cuenta</span>
          <BloquesRespuesta bloques={secciones.limitaciones} className="agente-md agente-md-compacto" />
        </aside>
      )}

      {metadatos && (
        <footer className="agente-metadatos">
          <div className="agente-datos-usados">
            <span>Datos usados</span>
            {metadatos.herramientas.length === 0 && <span className="agente-mono">ninguno</span>}
            {metadatos.herramientas.map(h => <span key={h} className="agente-etiqueta-herramienta">{h}</span>)}
          </div>
          <p className="agente-mono">
            Ruta: {mensaje.ruta ?? metadatos.tipo} · Confianza {metadatos.confianza.toFixed(2)} · {metadatos.consultas} consultas · {metadatos.estado}
          </p>
          {secciones && secciones.datosUsados.length > 0 && (
            <details className="agente-detalle">
              <summary>Cómo se obtuvo esta respuesta</summary>
              <BloquesRespuesta bloques={secciones.datosUsados} className="agente-md agente-md-compacto" />
            </details>
          )}
          {mensaje.registro && <RegistroEjecucion ejecucionId={mensaje.ejecucionId} eventos={mensaje.registro} />}
        </footer>
      )}
    </article>
  );
}
