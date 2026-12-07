"""Doble de prueba de `ClienteLLM`: respuestas guionizadas, sin red ni llave.

Sirve para probar la lógica de cada patrón (el bucle, el enrutado, la
aprobación humana...) sin gastar tokens. Las respuestas son objetos reales de
Gemini (`types.GenerateContentResponse`), así que `texto_de`, `llamadas_de`,
`pensamientos_de` y `RegistroHerramientas.resolver` funcionan igual que con
el cliente de verdad:

    cliente = ClienteGuion([
        respuesta_herramienta("consultar_clima", {"ciudad": "La Paz"}),
        respuesta_texto("En La Paz hace 12 °C."),
    ])
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable

from google.genai import types

from .cliente import Uso


def _respuesta(partes: list[types.Part]) -> types.GenerateContentResponse:
    return types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(role="model", parts=partes),
                finish_reason=types.FinishReason.STOP,
            )
        ],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=0, candidates_token_count=0
        ),
    )


def _pensamiento(texto: str | None) -> list[types.Part]:
    return [types.Part(text=texto, thought=True)] if texto else []


def respuesta_texto(texto: str, pensamiento: str | None = None) -> types.GenerateContentResponse:
    """Respuesta final del modelo, solo con texto."""
    return _respuesta(_pensamiento(pensamiento) + [types.Part(text=texto)])


def respuesta_herramienta(
    nombre: str,
    entrada: dict,
    id_llamada: str = "llamada_prueba",
    pensamiento: str | None = None,
) -> types.GenerateContentResponse:
    """Respuesta en la que el modelo pide ejecutar una función."""
    return respuesta_herramientas([(nombre, entrada, id_llamada)], pensamiento)


def respuesta_herramientas(
    llamadas: list[tuple[str, dict, str]], pensamiento: str | None = None
) -> types.GenerateContentResponse:
    """Respuesta con varias llamadas a funciones en el mismo turno."""
    partes = _pensamiento(pensamiento)
    for nombre, entrada, id_llamada in llamadas:
        partes.append(
            types.Part(function_call=types.FunctionCall(name=nombre, args=entrada, id=id_llamada))
        )
    return _respuesta(partes)


class ClienteGuion:
    """Imita la interfaz de `ClienteLLM` devolviendo respuestas preparadas.

    Acepta una lista (se consume en orden) o una función `responder` que
    recibe (tipo, mensajes, opciones) y devuelve la respuesta; la función es
    útil cuando las llamadas ocurren en paralelo y el orden no es fijo.
    """

    def __init__(
        self,
        respuestas: list | None = None,
        responder: Callable[[str, Any, dict], Any] | None = None,
    ) -> None:
        self._respuestas = list(respuestas or [])
        self._responder = responder
        self.llamadas: list[dict] = []
        self.uso = Uso()
        self.config = SimpleNamespace(
            modelo="modelo-de-prueba", modelo_rapido="modelo-rapido-de-prueba", pensamientos=False
        )

    def _siguiente(self, tipo: str, mensajes: Any, opciones: dict) -> Any:
        # Copia de la lista: registra el historial tal como se envió en esta llamada,
        # aunque el agente le siga agregando turnos después. Basta una copia
        # superficial porque los agentes agregan Content nuevos, no modifican los anteriores.
        enviados = list(mensajes) if isinstance(mensajes, list) else mensajes
        self.llamadas.append({"tipo": tipo, "mensajes": enviados, **opciones})
        self.uso.llamadas += 1
        if self._responder is not None:
            return self._responder(tipo, mensajes, opciones)
        if not self._respuestas:
            raise AssertionError("ClienteGuion se quedó sin respuestas preparadas.")
        return self._respuestas.pop(0)

    def completar(self, mensajes: Any, **opciones: Any) -> Any:
        return self._siguiente("completar", mensajes, opciones)

    def estructurado(self, esquema: type, mensajes: Any, **opciones: Any) -> Any:
        respuesta = self._siguiente("estructurado", mensajes, {"esquema": esquema, **opciones})
        return respuesta if isinstance(respuesta, esquema) else esquema.model_validate(respuesta)

    async def acompletar(self, mensajes: Any, **opciones: Any) -> Any:
        return self.completar(mensajes, **opciones)

    async def aestructurado(self, esquema: type, mensajes: Any, **opciones: Any) -> Any:
        return self.estructurado(esquema, mensajes, **opciones)
