import { ComparacionModelos, EvaluacionModelo, MetricasCategoria } from '../types/nlp.types';

export const porcentaje = (valor: number) => `${(valor * 100).toLocaleString('es', { maximumFractionDigits: 1 })} %`;
export const nombreModelo = (nombre: string) => ({ regresion_logistica: 'Regresión logística', naive_bayes: 'Naive Bayes' }[nombre] || nombre);
export const nombreCategoria = (nombre: string) => nombre.replace(/_/g, ' ');
export const nombreMetodo = (metodo?: string) =>
  metodo === 'stemming' ? 'Stemming' : metodo === 'lematizacion' ? 'Lematización' : 'Stemming / lematización';

export function promedio(evaluacion: EvaluacionModelo): MetricasCategoria {
  return evaluacion.reporte['macro avg'] as MetricasCategoria;
}

/** Encabezados cortos para las columnas de la matriz; el nombre completo va en title. */
const ABREVIATURAS: Record<string, string> = {
  CONGESTION_WIFI: 'WIFI',
  FALLO_DHCP: 'DHCP',
  FUNCIONAMIENTO_NORMAL: 'NORM',
  LATENCIA_ALTA: 'LAT',
  RIESGO_SEGURIDAD_DNS: 'DNS',
  SENAL_DEBIL: 'SEÑAL',
};
export const abreviatura = (categoria: string) =>
  ABREVIATURAS[categoria] ?? categoria.split('_').pop()!.slice(0, 5);

/** Aciertos = suma de la diagonal de la matriz de confusión. */
export function aciertos(evaluacion: EvaluacionModelo) {
  const total = evaluacion.matriz_confusion.flat().reduce((suma, valor) => suma + valor, 0);
  const correctos = evaluacion.matriz_confusion.reduce((suma, fila, i) => suma + (fila[i] ?? 0), 0);
  return { correctos, total };
}

/** Color del valor según su nivel: verde perfecto, azul alto, ámbar medio, rojo bajo. */
export function tonoMetrica(valor: number) {
  if (valor >= 0.999) return 'nlp-valor-exito';
  if (valor >= 0.75) return 'nlp-valor-primario';
  if (valor >= 0.5) return 'nlp-valor-aviso';
  return 'nlp-valor-error';
}

/** Método de preprocesamiento del modelo elegido, leído del archivo de resultados. */
export function metodoElegido(datos: ComparacionModelos) {
  const valor = datos.modelos[datos.modelo_elegido]?.mejores_parametros['preprocesamiento__metodo'];
  return typeof valor === 'string' ? valor : undefined;
}

/** Modelo elegido primero; el resto en el orden del archivo. */
export function modelosOrdenados(datos: ComparacionModelos) {
  return Object.entries(datos.modelos).sort(([a], [b]) =>
    Number(b === datos.modelo_elegido) - Number(a === datos.modelo_elegido));
}
