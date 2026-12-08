import { BloqueRespuesta, FragmentoRespuesta, SeccionesRespuesta } from '../types/agente.types';

/**
 * Lector de Markdown mínimo para las respuestas del agente.
 * Produce datos (no HTML), así que el texto del modelo nunca se inyecta como marcado.
 */

/** Negrita -> destacado, `código` -> codigo, #123 -> referencia; *cursiva* pierde la marca. */
export const fragmentosEnLinea = (texto: string): FragmentoRespuesta[] => {
  const fragmentos: FragmentoRespuesta[] = [];
  const patron = /\*\*(.+?)\*\*|__(.+?)__|`([^`]+)`|(#\d+)\b|\*([^*\s][^*]*?)\*/g;
  let desde = 0;
  const agregarTexto = (valor: string) => {
    if (!valor) return;
    const ultimo = fragmentos[fragmentos.length - 1];
    if (ultimo?.tipo === 'texto') ultimo.valor += valor;
    else fragmentos.push({ tipo: 'texto', valor });
  };
  for (const c of texto.matchAll(patron)) {
    const inicio = c.index ?? 0;
    agregarTexto(texto.slice(desde, inicio));
    if (c[1] !== undefined || c[2] !== undefined) fragmentos.push({ tipo: 'destacado', valor: c[1] ?? c[2] });
    else if (c[3] !== undefined) fragmentos.push({ tipo: 'codigo', valor: c[3] });
    else if (c[4] !== undefined) fragmentos.push({ tipo: 'referencia', valor: c[4] });
    else agregarTexto(c[5]);
    desde = inicio + c[0].length;
  }
  agregarTexto(texto.slice(desde));
  return fragmentos;
};

const ES_SEPARADOR_TABLA = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;
const ES_VINETA = /^\s*([-*+]|\d+[.)])\s+/;
const ES_TITULO = /^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$/;
const ES_LINEA_HORIZONTAL = /^\s{0,3}([-*_])(\s*\1){2,}\s*$/;

const celdas = (linea: string): string[] =>
  linea.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(celda => celda.trim());

/** Convierte Markdown en bloques: títulos, párrafos, listas, tablas y avisos (citas). */
export const bloquesDesdeMarkdown = (markdown: string): BloqueRespuesta[] => {
  const lineas = markdown.replace(/\r\n/g, '\n').split('\n');
  const bloques: BloqueRespuesta[] = [];
  let i = 0;

  while (i < lineas.length) {
    const linea = lineas[i];
    if (!linea.trim() || ES_LINEA_HORIZONTAL.test(linea)) { i++; continue; }

    const titulo = linea.match(ES_TITULO);
    if (titulo) {
      bloques.push({ tipo: 'titulo', fragmentos: fragmentosEnLinea(titulo[2]) });
      i++;
      continue;
    }

    // Tabla: fila de cabecera seguida de |---|---|
    if (linea.includes('|') && i + 1 < lineas.length && ES_SEPARADOR_TABLA.test(lineas[i + 1])) {
      const cabecera = celdas(linea);
      const filas: string[][] = [];
      i += 2;
      while (i < lineas.length && lineas[i].includes('|') && lineas[i].trim()) {
        filas.push(celdas(lineas[i]));
        i++;
      }
      const columnas = cabecera.length;
      // Columnas numéricas se alinean a la derecha
      const numericas = cabecera.map((_, col) =>
        filas.length > 0 && filas.every(fila => /^-?[\d.,\s%]+$/.test(fila[col] ?? '')));
      bloques.push({
        tipo: 'tabla',
        cabecera: cabecera.map(fragmentosEnLinea),
        filas: filas.map(fila => Array.from({ length: columnas }, (_, col) => fragmentosEnLinea(fila[col] ?? ''))),
        numericas,
      });
      continue;
    }

    if (/^\s*>/.test(linea)) {
      const partes: string[] = [];
      while (i < lineas.length && /^\s*>/.test(lineas[i])) {
        partes.push(lineas[i].replace(/^\s*>\s?/, ''));
        i++;
      }
      bloques.push({ tipo: 'aviso', fragmentos: fragmentosEnLinea(partes.join(' ').trim()) });
      continue;
    }

    if (ES_VINETA.test(linea)) {
      const ordenada = /^\s*\d+[.)]/.test(linea);
      const items: string[] = [];
      while (i < lineas.length && lineas[i].trim()) {
        if (ES_VINETA.test(lineas[i])) items.push(lineas[i].replace(ES_VINETA, ''));
        else if (/^\s+/.test(lineas[i]) && items.length) items[items.length - 1] += ' ' + lineas[i].trim();
        else break;
        i++;
      }
      bloques.push({ tipo: 'lista', ordenada, items: items.map(fragmentosEnLinea) });
      continue;
    }

    // Párrafo: líneas seguidas hasta una vacía o el inicio de otro bloque
    const partes: string[] = [];
    while (
      i < lineas.length && lineas[i].trim() && !ES_TITULO.test(lineas[i]) && !ES_VINETA.test(lineas[i])
      && !/^\s*>/.test(lineas[i]) && !ES_LINEA_HORIZONTAL.test(lineas[i])
      && !(lineas[i].includes('|') && i + 1 < lineas.length && ES_SEPARADOR_TABLA.test(lineas[i + 1]))
    ) {
      partes.push(lineas[i].trim());
      i++;
    }
    bloques.push({ tipo: 'parrafo', fragmentos: fragmentosEnLinea(partes.join(' ')) });
  }
  return bloques;
};

const normalizar = (texto: string) =>
  texto.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').trim();

/**
 * Separa las secciones que pide el agente (## Respuesta, ## Datos usados, ## Limitaciones).
 * Lo que no esté bajo esos títulos se queda en la respuesta principal.
 */
export const seccionesDesdeMarkdown = (markdown: string): SeccionesRespuesta => {
  const secciones: SeccionesRespuesta = { cuerpo: [], datosUsados: [], limitaciones: [] };
  let destino: keyof SeccionesRespuesta = 'cuerpo';
  for (const bloque of bloquesDesdeMarkdown(markdown)) {
    if (bloque.tipo === 'titulo') {
      const texto = normalizar(bloque.fragmentos.map(f => f.valor).join(''));
      if (texto.startsWith('respuesta')) { destino = 'cuerpo'; continue; }
      if (texto.startsWith('datos usados')) { destino = 'datosUsados'; continue; }
      if (texto.startsWith('limitaciones')) { destino = 'limitaciones'; continue; }
    }
    secciones[destino].push(bloque);
  }
  return secciones;
};
