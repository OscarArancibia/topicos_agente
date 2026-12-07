"""Cliente mínimo sobre el SDK oficial de Google (google-genai).

Todos los agentes hablan con Gemini a través de `ClienteLLM`. Así cada patrón
muestra solo su lógica y los detalles de la API quedan en un único lugar:

- `completar`      -> una llamada normal (texto y, si se pasan, herramientas).
- `estructurado`   -> una llamada que devuelve un objeto Pydantic validado.
- `acompletar` / `aestructurado` -> las mismas, asíncronas (para paralelizar).

Además acumula el uso de tokens para mostrar cuánto costó cada ejecución.

Notas sobre el historial con herramientas: cuando el modelo pide una función,
hay que agregar al historial el `respuesta.candidates[0].content` completo
(conserva las firmas de pensamiento) y luego un `types.Content(role="user",
parts=[...])` con las partes de `RegistroHerramientas.resolver`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from .config import Config

T = TypeVar("T", bound=BaseModel)

# Precio en dólares por millón de tokens (entrada, salida), nivel pagado estándar,
# según https://aistudio.google.com/docs/pricing (diciembre de 2026). Solo para estimar.
PRECIOS: dict[str, tuple[float, float]] = {
    "gemini-4-carbon": (4.00, 20.00),
    "gemini-4-neon": (3.00, 15.00),
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-3.8-flash": (0.75, 3.75),  # sube a (1.50, 7.50) desde el 1 de enero de 2027
    "gemini-3.6-flash": (0.75, 3.75),  # sube a (1.50, 7.50) desde el 1 de enero de 2027
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
}

# Motivos de término que indican que la respuesta se bloqueó por seguridad.
MOTIVOS_BLOQUEO = {
    types.FinishReason.SAFETY,
    types.FinishReason.PROHIBITED_CONTENT,
    types.FinishReason.BLOCKLIST,
    types.FinishReason.SPII,
    types.FinishReason.IMAGE_SAFETY,
    types.FinishReason.IMAGE_PROHIBITED_CONTENT,
    types.FinishReason.MODEL_ARMOR,
}

Mensajes = str | list[Any]


class RespuestaRechazada(RuntimeError):
    """La respuesta se bloqueó por seguridad (finish_reason o prompt_feedback)."""


@dataclass
class Uso:
    """Contador de llamadas y tokens de una ejecución."""

    llamadas: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    costo_usd: float = 0.0
    por_modelo: dict[str, int] = field(default_factory=dict)

    def registrar(self, modelo: str, usage_metadata: Any) -> None:
        """Suma el uso de una respuesta (`respuesta.usage_metadata`).

        Los tokens de pensamiento se cobran como salida, así que se suman a ella.
        """
        entrada = getattr(usage_metadata, "prompt_token_count", 0) or 0
        salida = (getattr(usage_metadata, "candidates_token_count", 0) or 0) + (
            getattr(usage_metadata, "thoughts_token_count", 0) or 0
        )
        precio_entrada, precio_salida = PRECIOS.get(modelo, (0.0, 0.0))
        self.llamadas += 1
        self.tokens_entrada += entrada
        self.tokens_salida += salida
        self.costo_usd += (entrada * precio_entrada + salida * precio_salida) / 1_000_000
        self.por_modelo[modelo] = self.por_modelo.get(modelo, 0) + 1


class ClienteLLM:
    """Envoltura delgada del SDK: una sola forma de llamar a Gemini."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.uso = Uso()
        self._cliente = genai.Client(api_key=config.api_key)

    # ------------------------------------------------------------------ #
    # Armado de la petición
    # ------------------------------------------------------------------ #
    def _parametros(
        self,
        mensajes: Mensajes,
        sistema: str | None,
        herramientas: list[dict] | None,
        modelo: str | None,
        max_tokens: int,
        esquema: type[BaseModel] | None = None,
    ) -> dict[str, Any]:
        """Traduce los argumentos en español al formato de `generate_content`.

        `mensajes` puede ser un texto o una lista de `types.Content` (o dicts
        equivalentes con `role` "user"/"model" y `parts`).
        """
        if isinstance(mensajes, str):
            mensajes = [types.Content(role="user", parts=[types.Part(text=mensajes)])]

        opciones: dict[str, Any] = {"max_output_tokens": max_tokens}
        if getattr(self.config, "pensamientos", False):
            # PENSAMIENTOS=1: pide resúmenes del razonamiento para mostrarlos en la traza.
            opciones["thinking_config"] = types.ThinkingConfig(include_thoughts=True)
        if sistema:
            opciones["system_instruction"] = sistema
        if herramientas:
            opciones["tools"] = [types.Tool(function_declarations=herramientas)]
            # Nuestro código ejecuta las funciones; el SDK no debe hacerlo solo.
            opciones["automatic_function_calling"] = types.AutomaticFunctionCallingConfig(disable=True)
        if esquema is not None:
            opciones["response_mime_type"] = "application/json"
            opciones["response_schema"] = esquema

        return {
            "model": modelo or self.config.modelo,
            "contents": mensajes,
            "config": types.GenerateContentConfig(**opciones),
        }

    def _revisar(self, modelo: str, respuesta: Any) -> Any:
        """Registra el uso y convierte un bloqueo de seguridad en una excepción clara."""
        self.uso.registrar(modelo, respuesta.usage_metadata)

        retro = getattr(respuesta, "prompt_feedback", None)
        if retro is not None and retro.block_reason:
            raise RespuestaRechazada(f"Gemini bloqueó la petición ({retro.block_reason}).")

        candidatos = respuesta.candidates or []
        if candidatos and candidatos[0].finish_reason in MOTIVOS_BLOQUEO:
            raise RespuestaRechazada(f"Gemini bloqueó la respuesta ({candidatos[0].finish_reason}).")
        return respuesta

    @staticmethod
    def _parsear(esquema: type[T], respuesta: Any) -> T:
        """Devuelve el objeto Pydantic; si el SDK no lo armó, valida el JSON del texto."""
        if isinstance(respuesta.parsed, esquema):
            return respuesta.parsed
        return esquema.model_validate_json(respuesta.text or "")

    # ------------------------------------------------------------------ #
    # Llamadas síncronas
    # ------------------------------------------------------------------ #
    def completar(
        self,
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        herramientas: list[dict] | None = None,
        modelo: str | None = None,
        max_tokens: int = 16000,
    ) -> Any:
        """Hace una llamada a Gemini y devuelve la respuesta completa.

        La respuesta trae `candidates[0].content.parts` (texto, pensamientos y
        llamadas a funciones) y `candidates[0].finish_reason`.
        """
        p = self._parametros(mensajes, sistema, herramientas, modelo, max_tokens)
        respuesta = self._cliente.models.generate_content(**p)
        return self._revisar(p["model"], respuesta)

    def estructurado(
        self,
        esquema: type[T],
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        modelo: str | None = None,
        max_tokens: int = 16000,
    ) -> T:
        """Hace una llamada y devuelve la respuesta como objeto `esquema` (Pydantic)."""
        p = self._parametros(mensajes, sistema, None, modelo, max_tokens, esquema)
        respuesta = self._cliente.models.generate_content(**p)
        return self._parsear(esquema, self._revisar(p["model"], respuesta))

    # ------------------------------------------------------------------ #
    # Llamadas asíncronas (mismas firmas)
    # ------------------------------------------------------------------ #
    async def acompletar(
        self,
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        herramientas: list[dict] | None = None,
        modelo: str | None = None,
        max_tokens: int = 16000,
    ) -> Any:
        """Versión asíncrona de `completar`."""
        p = self._parametros(mensajes, sistema, herramientas, modelo, max_tokens)
        respuesta = await self._cliente.aio.models.generate_content(**p)
        return self._revisar(p["model"], respuesta)

    async def aestructurado(
        self,
        esquema: type[T],
        mensajes: Mensajes,
        *,
        sistema: str | None = None,
        modelo: str | None = None,
        max_tokens: int = 16000,
    ) -> T:
        """Versión asíncrona de `estructurado`."""
        p = self._parametros(mensajes, sistema, None, modelo, max_tokens, esquema)
        respuesta = await self._cliente.aio.models.generate_content(**p)
        return self._parsear(esquema, self._revisar(p["model"], respuesta))


# ---------------------------------------------------------------------- #
# Lectura de una respuesta
# ---------------------------------------------------------------------- #
def _partes(respuesta: Any) -> list[Any]:
    """Partes del primer candidato (lista vacía si no hay)."""
    candidatos = getattr(respuesta, "candidates", None) or []
    if not candidatos or candidatos[0].content is None:
        return []
    return list(candidatos[0].content.parts or [])


def texto_de(respuesta: Any) -> str:
    """Une todas las partes de texto de la respuesta (sin los pensamientos)."""
    return "\n".join(p.text for p in _partes(respuesta) if p.text and not p.thought).strip()


def pensamientos_de(respuesta: Any) -> list[str]:
    """Resúmenes del razonamiento del modelo (pueden venir vacíos)."""
    return [p.text.strip() for p in _partes(respuesta) if p.thought and p.text and p.text.strip()]


def llamadas_de(respuesta: Any) -> list[Any]:
    """Llamadas a funciones (`types.FunctionCall`) que el modelo pidió ejecutar."""
    return [p.function_call for p in _partes(respuesta) if p.function_call is not None]
