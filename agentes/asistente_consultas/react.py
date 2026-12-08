"""Agente ReAct: alterna Pensamiento -> Acción -> Observación hasta poder responder.

Con Gemini el ciclo es nativo: el pensamiento son las partes `thought` (si el
modelo las muestra), la acción son las partes `function_call` y la observación
son las `function_response` que devolvemos. No hay plan fijo: cada observación
entra al historial y el modelo decide con ella el paso siguiente.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from google.genai import types

from agentes.comun.cliente import llamadas_de, pensamientos_de, texto_de
from agentes.comun.config import MAX_LLAMADAS_POR_PASO
from agentes.comun.herramientas import RegistroHerramientas, resultado_herramienta
from agentes.comun.traza import Traza

SISTEMA = """Eres el asistente de consultas de una mesa de ayuda de redes. Respondes preguntas sobre
tickets (incidentes), dispositivos de red y registros de auditoría. Trabaja en español.
Solo puedes leer datos mediante las herramientas; no puedes crear, cambiar ni borrar nada.
Avanza de a poco: consulta, lee lo que observaste y decide la siguiente consulta a partir de eso.
Básate solo en lo observado: no afirmes ningún dato que no haya salido de una herramienta.
Si una herramienta devuelve un error, léelo y corrige los argumentos antes de rendirte.
Cuando tengas lo necesario, responde sin usar más herramientas, en Markdown, con estas secciones:
## Respuesta
## Datos usados (cada dato con la herramienta de la que salió)
## Limitaciones (filtros que no se pudieron aplicar, datos que faltan o supuestos)"""

SISTEMA_CIERRE = """Eres el asistente de consultas de una mesa de ayuda de redes. La consulta se detuvo
por alcanzar el tope de pasos. Con la bitácora que recibes (y nada más), escribe en Markdown:
## Respuesta (parcial; indica qué parte no está confirmada)
## Datos usados (cada dato con la herramienta de la que salió)
## Limitaciones (qué faltó consultar)
No inventes datos que no aparezcan en la bitácora."""

MENSAJE_LIMITE_LLAMADAS = (
    "Límite de llamadas por paso alcanzado. Vuelve a pedir esta herramienta en el siguiente paso si la necesitas."
)


@dataclass
class Paso:
    """Un ciclo ReAct: lo que el modelo pensó, las acciones que pidió y lo que observó."""

    numero: int
    pensamiento: str  # puede venir vacío: Gemini no siempre muestra su razonamiento
    acciones: list[dict] = field(default_factory=list)  # {"herramienta": str, "entrada": dict}
    observaciones: list[dict] = field(default_factory=list)  # {"texto": str, "es_error": bool}
    omitidas: list[dict] = field(default_factory=list)  # llamadas que superaron el tope: {"herramienta", "entrada"}

    def a_markdown(self) -> str:
        """Texto del paso para la bitácora (y para el cierre cuando se acaba el tope)."""
        partes = [f"### Paso {self.numero}", f"**Pensamiento:** {self.pensamiento or '(sin resumen)'}"]
        for accion, observacion in zip(self.acciones, self.observaciones):
            etiqueta = "Observación (error)" if observacion["es_error"] else "Observación"
            partes.append(f"**Acción:** `{accion['herramienta']}({accion['entrada']})`")
            partes.append(f"**{etiqueta}:**\n```\n{observacion['texto']}\n```")
        for omitida in self.omitidas:
            partes.append(f"**Acción no ejecutada (límite por paso):** `{omitida['herramienta']}({omitida['entrada']})`")
        return "\n\n".join(partes)


@dataclass
class Resultado:
    """Lo que entrega una consulta: la respuesta, los pasos y si terminó por sí sola."""

    respuesta: str
    pasos: list[Paso]
    completa: bool
    llamadas_omitidas: int = 0  # llamadas a herramientas que no se ejecutaron por el tope por paso


def _contenido_del_modelo(respuesta: Any) -> types.Content:
    """Turno del modelo tal cual (conserva las firmas de pensamiento que Gemini exige)."""
    candidatos = getattr(respuesta, "candidates", None) or []
    if candidatos and candidatos[0].content is not None:
        return candidatos[0].content
    return types.Content(role="model", parts=[])


class AgenteReAct:
    """Responde una pregunta en un bucle Pensamiento -> Acción -> Observación con tope de pasos."""

    def __init__(
        self,
        cliente: Any,
        registro: RegistroHerramientas,
        traza: Traza,
        max_pasos: int = 8,
        sistema: str = SISTEMA,
        max_llamadas_por_paso: int | None = None,
    ) -> None:
        """Recibe el cliente LLM, las herramientas, la traza, el tope de pasos y el prompt de sistema.

        `max_llamadas_por_paso`: herramientas que se ejecutan como máximo en un mismo turno. Si no
        se indica, se toma de `cliente.config` (MAX_LLAMADAS_POR_PASO en agentes/.env) o vale 3.
        """
        self.cliente = cliente
        self.registro = registro
        self.traza = traza
        self.max_pasos = max_pasos
        self.sistema = sistema
        if max_llamadas_por_paso is None:
            config = getattr(cliente, "config", None)
            max_llamadas_por_paso = getattr(config, "max_llamadas_por_paso", MAX_LLAMADAS_POR_PASO)
        self.max_llamadas_por_paso = max_llamadas_por_paso

    def investigar(self, pregunta: str, contexto: str | None = None) -> Resultado:
        """Corre el bucle ReAct hasta que el modelo responda o se alcance `max_pasos`.

        `contexto` (opcional) se agrega al primer mensaje: por ejemplo, el resultado
        del clasificador que el especialista debe usar como punto de partida.
        """
        self.traza.entrada(pregunta)
        texto = pregunta if not contexto else f"{pregunta}\n\n{contexto}"
        mensajes: list[types.Content] = [types.Content(role="user", parts=[types.Part(text=texto)])]
        pasos: list[Paso] = []
        omitidas = 0

        for numero in range(1, self.max_pasos + 1):
            self.traza.seccion(f"Paso {numero}")
            respuesta = self.cliente.completar(mensajes, sistema=self.sistema, herramientas=self.registro.a_api())
            # El historial solo crece: el turno del modelo va tal cual.
            mensajes.append(_contenido_del_modelo(respuesta))

            # 1. Pensamiento
            pensamiento = "\n".join(pensamientos_de(respuesta))
            self.traza.pensamiento(pensamiento)

            # Criterio de parada: el modelo ya no pide acciones, entonces esto es su respuesta.
            llamadas = llamadas_de(respuesta)
            if not llamadas:
                return Resultado(texto_de(respuesta), pasos, completa=True, llamadas_omitidas=omitidas)

            # 2. Acción y 3. Observación (todas las del turno vuelven en un solo mensaje user).
            # Solo se ejecutan las primeras N; el resto recibe igual su function_response (Gemini
            # exige una por cada function_call) con un error controlado.
            ejecutar, excedentes = llamadas[:self.max_llamadas_por_paso], llamadas[self.max_llamadas_por_paso:]
            paso = Paso(numero, pensamiento)
            resultados: list[types.Part] = []
            for llamada in ejecutar:
                entrada = dict(llamada.args or {})
                self.traza.accion(llamada.name, entrada)
                ejecucion = self.registro.ejecutar_detallado(llamada.name, entrada)
                parte = resultado_herramienta(llamada.name, ejecucion.texto, ejecucion.es_error,
                                              getattr(llamada, "id", None))
                es_error, texto = ejecucion.es_error, ejecucion.texto
                self.traza.observacion(texto, es_error)
                # Paso estructurado para la traza de la respuesta (lo escribe el código, no el modelo).
                self.traza.evento("paso_herramienta", turno=numero, herramienta=llamada.name,
                                  argumentos=ejecucion.argumentos, estado="error" if es_error else "ok",
                                  resumen=ejecucion.resumen)
                paso.acciones.append({"herramienta": llamada.name, "entrada": entrada})
                paso.observaciones.append({"texto": texto, "es_error": es_error})
                resultados.append(parte)
            for llamada in excedentes:
                entrada = dict(llamada.args or {})
                self.traza.evento("llamada_omitida", nombre=llamada.name, argumentos=entrada,
                                  limite=self.max_llamadas_por_paso)
                paso.omitidas.append({"herramienta": llamada.name, "entrada": entrada})
                self.traza.evento("paso_herramienta", turno=numero, herramienta=llamada.name,
                                  argumentos=self.registro.argumentos_validados(llamada.name, entrada),
                                  estado="omitida")
                resultados.append(resultado_herramienta(
                    llamada.name, MENSAJE_LIMITE_LLAMADAS, es_error=True, id_llamada=getattr(llamada, "id", None)))
            omitidas += len(excedentes)
            mensajes.append(types.Content(role="user", parts=resultados))
            pasos.append(paso)

        # Tope alcanzado sin respuesta: cerrar con lo averiguado, sin más herramientas.
        resultado = self._cerrar_incompleta(pregunta, pasos)
        resultado.llamadas_omitidas = omitidas
        return resultado

    def _cerrar_incompleta(self, pregunta: str, pasos: list[Paso]) -> Resultado:
        """Pide un resumen honesto a partir de la bitácora cuando el bucle llega al tope."""
        self.traza.seccion("Tope de pasos alcanzado")
        self.traza.nota("⏹", f"Se alcanzaron {self.max_pasos} pasos sin respuesta; se cierra con lo averiguado.", "red")
        bitacora = "\n\n".join(paso.a_markdown() for paso in pasos)
        mensaje = f"Pregunta original: {pregunta}\n\nBitácora de la consulta:\n\n{bitacora}"
        # El original pasa esfuerzo="low"; ClienteLLM (Gemini) no tiene ese parámetro.
        respuesta = self.cliente.completar(mensaje, sistema=SISTEMA_CIERRE)
        aviso = f"> Consulta incompleta: se alcanzó el tope de {self.max_pasos} pasos.\n\n"
        return Resultado(aviso + texto_de(respuesta), pasos, completa=False)
