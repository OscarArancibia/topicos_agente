import { EstadoPaso, RecorridoAtencion } from '../types/agente.types';
import { IconoPasoError, IconoPasoOk, IconoPasoOmitido } from './IconosAgente';
import { ETIQUETA_RUTA, TONO_ESTADO, argumentosTexto, confianzaTexto } from '../utils/recorrido';
import '@/shared/styles/tema-claro.css';

const ICONOS: Record<EstadoPaso, () => JSX.Element> = { ok: IconoPasoOk, error: IconoPasoError, omitida: IconoPasoOmitido };

/**
 * «Ver cómo se llegó a esta respuesta»: la traza que arma el backend a partir del registro
 * de ejecución (no del texto del modelo). Es distinta de «Datos usados», que es el resumen.
 */
export function TrazaRespuesta({ recorrido }: { recorrido: RecorridoAtencion }) {
  const { router, ruta, pasos, cierre } = recorrido;
  return (
    <details className="agente-detalle agente-traza tc-tokens">
      <summary>Ver cómo se llegó a esta respuesta</summary>

      <section className="agente-traza-seccion" aria-label="Enrutamiento">
        <h3>Enrutamiento</h3>
        <div className="agente-traza-fila">
          <span className="agente-traza-etiqueta">Tema</span>
          <span className="tc-pastilla tc-terciario">{router.tema}</span>
          {router.elegido ? (
            <span className="tc-pastilla tc-aviso">elegido por el usuario (sin router)</span>
          ) : (
            <>
              <span className="agente-traza-etiqueta">Confianza del router</span>
              <span className="tc-pastilla tc-secundario tc-mono">{confianzaTexto(router.confianza)}</span>
              {router.umbral != null && <span className="agente-traza-nota">umbral {router.umbral}</span>}
            </>
          )}
          {ruta && (
            <>
              <span className="agente-traza-etiqueta">Ruta</span>
              <span className="tc-pastilla tc-primario">{ETIQUETA_RUTA[ruta]}</span>
            </>
          )}
        </div>
        {router.motivo && <p className="agente-traza-nota">{router.motivo}</p>}
      </section>

      {pasos && pasos.length > 0 && (
        <section className="agente-traza-seccion" aria-label="Pasos">
          <h3>Pasos</h3>
          <ol className="agente-traza-pasos">
            {pasos.map(paso => {
              const Icono = ICONOS[paso.estado];
              return (
                <li key={paso.numero}>
                  <div className="agente-traza-fila">
                    <span className="tc-pastilla tc-recta tc-secundario tc-mono">{paso.herramienta}</span>
                    <span className={`tc-pastilla ${TONO_ESTADO[paso.estado]}`} aria-label={`Estado: ${paso.estado}`}>
                      <Icono /> {paso.estado}
                    </span>
                  </div>
                  <code className="agente-traza-argumentos">{argumentosTexto(paso.argumentos)}</code>
                  <p className="agente-traza-resumen">
                    {paso.resumen ?? 'No se ejecutó: límite de llamadas por paso.'}
                  </p>
                </li>
              );
            })}
          </ol>
        </section>
      )}

      {pasos && cierre && (
        <section className="agente-traza-seccion" aria-label="Cierre">
          <h3>Cierre</h3>
          <div className="agente-traza-fila">
            <span className={`tc-pastilla ${cierre.completa ? 'tc-exito' : 'tc-aviso'}`}>
              {cierre.completa ? 'Respuesta completa' : 'Respuesta incompleta'}
            </span>
            <span className="tc-pastilla tc-secundario tc-mono">{cierre.llamadas} llamadas al modelo</span>
            <span className={`tc-pastilla tc-mono ${cierre.llamadas_omitidas ? 'tc-aviso' : 'tc-secundario'}`}>
              {cierre.llamadas_omitidas} omitidas
            </span>
          </div>
        </section>
      )}
    </details>
  );
}
