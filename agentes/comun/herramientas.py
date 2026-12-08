"""Herramientas: funciones de Python que el modelo puede pedir ejecutar.

Una herramienta tiene tres partes que el modelo lee (nombre, descripción y
esquema de parámetros) y una que solo usa nuestro código (la función).
El modelo nunca ejecuta nada: devuelve una parte `function_call` con el nombre
y los argumentos, y es nuestro programa el que llama a la función.

Adaptado a Gemini (SDK google-genai): las definiciones se envían como
declaraciones de función y los resultados vuelven como `function_response`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Callable

from google.genai import types

LIMITE_RESUMEN = 200  # caracteres máximos del resumen de un resultado en la traza


def recortar(texto: str, limite: int = LIMITE_RESUMEN) -> str:
    """Corta `texto` a `limite` caracteres como máximo (con «…» si se cortó)."""
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def argumentos_para_traza(argumentos: dict) -> dict:
    """Argumentos listos para JSON: fechas en ISO y sin los filtros vacíos."""
    return {
        clave: (valor.isoformat() if isinstance(valor, (date, datetime)) else valor)
        for clave, valor in argumentos.items()
        if valor is not None
    }


def _resumen_generico(valor: Any) -> str:
    if isinstance(valor, (list, tuple)):
        return f"{len(valor)} registros"
    if isinstance(valor, dict):
        return f"Resultado con {len(valor)} campos"
    return str(valor)


def _resumen_error(error: Exception) -> str:
    """Los errores de argumentos (ValueError) se explican; el resto solo muestra el tipo."""
    return str(error) if isinstance(error, ValueError) else f"Error: {type(error).__name__}"


@dataclass
class EjecucionHerramienta:
    """Lo que pasó al ejecutar una herramienta: texto para el modelo y datos para la traza."""

    texto: str  # lo que recibe el modelo
    es_error: bool
    argumentos: dict  # validados si la validación pasó; si no, los que envió el modelo
    resumen: str  # resumen corto escrito por el código (máximo LIMITE_RESUMEN caracteres)


@dataclass
class Herramienta:
    """Una función de Python descrita para que el modelo sepa cuándo usarla."""

    nombre: str
    descripcion: str
    funcion: Callable[..., Any]
    parametros: dict[str, dict] = field(default_factory=dict)
    requeridos: list[str] | None = None
    # Opcional: convierte los argumentos del modelo en los que recibe `funcion` (lanza si son inválidos).
    validar: Callable[..., dict] | None = None
    # Opcional: resumen corto del resultado para la traza (no lo lee el modelo).
    resumir: Callable[[Any], str] | None = None

    def a_api(self) -> dict:
        """Declaración de función en el formato de Gemini (`types.FunctionDeclaration`).

        Se usa `parameters_json_schema` (JSON Schema estándar, tipos en minúscula)
        en lugar de `parameters` (subconjunto OpenAPI con tipos en mayúscula).
        """
        requeridos = self.requeridos if self.requeridos is not None else list(self.parametros)
        return {
            "name": self.nombre,
            "description": self.descripcion,
            "parameters_json_schema": {
                "type": "object",
                "properties": self.parametros,
                "required": requeridos,
                "additionalProperties": False,
            },
        }

    def argumentos(self, entrada: dict) -> dict:
        """Argumentos validados (los del modelo si la herramienta no define `validar`)."""
        return self.validar(**entrada) if self.validar is not None else dict(entrada)

    def ejecutar(self, entrada: dict) -> str:
        """Valida los argumentos del modelo, llama a la función y devuelve texto."""
        return self._texto(self.funcion(**self.argumentos(entrada)))

    @staticmethod
    def _texto(resultado: Any) -> str:
        if isinstance(resultado, str):
            return resultado
        return json.dumps(resultado, ensure_ascii=False, default=str)


class RegistroHerramientas:
    """Catálogo de herramientas disponibles para un agente."""

    def __init__(self, herramientas: list[Herramienta]) -> None:
        self._por_nombre = {h.nombre: h for h in herramientas}

    def __contains__(self, nombre: str) -> bool:
        return nombre in self._por_nombre

    def nombres(self) -> list[str]:
        """Nombres de las herramientas registradas."""
        return list(self._por_nombre)

    def a_api(self) -> list[dict]:
        """Lista de declaraciones de función.

        `ClienteLLM.completar` las envuelve en `types.Tool(function_declarations=...)`.
        """
        return [h.a_api() for h in self._por_nombre.values()]

    def ejecutar(self, nombre: str, entrada: dict) -> tuple[str, bool]:
        """Ejecuta una herramienta. Devuelve (texto, es_error).

        Los errores no detienen al agente: se devuelven como texto para que el
        modelo los lea y decida qué hacer (corregir argumentos, probar otra vía).
        """
        ejecucion = self.ejecutar_detallado(nombre, entrada)
        return ejecucion.texto, ejecucion.es_error

    def argumentos_validados(self, nombre: str, entrada: dict) -> dict:
        """Argumentos validados para la traza, sin ejecutar nada; los originales si no validan."""
        herramienta = self._por_nombre.get(nombre)
        try:
            argumentos = herramienta.argumentos(entrada) if herramienta is not None else dict(entrada)
        except Exception:
            argumentos = dict(entrada)
        return argumentos_para_traza(argumentos)

    def ejecutar_detallado(self, nombre: str, entrada: dict) -> EjecucionHerramienta:
        """Como `ejecutar`, pero devuelve además los argumentos validados y un resumen del resultado."""
        herramienta = self._por_nombre.get(nombre)
        if herramienta is None:
            disponibles = ", ".join(self._por_nombre)
            return EjecucionHerramienta(f"La herramienta '{nombre}' no existe. Disponibles: {disponibles}.",
                                        True, argumentos_para_traza(dict(entrada)), "Herramienta no disponible.")
        argumentos = dict(entrada)
        try:  # el modelo debe enterarse de cualquier fallo
            argumentos = herramienta.argumentos(entrada)
            valor = herramienta.funcion(**argumentos)
        except Exception as error:
            return EjecucionHerramienta(f"Error al ejecutar {nombre}: {type(error).__name__}: {error}", True,
                                        argumentos_para_traza(argumentos), recortar(_resumen_error(error)))
        resumen = herramienta.resumir(valor) if herramienta.resumir is not None else _resumen_generico(valor)
        return EjecucionHerramienta(herramienta._texto(valor), False, argumentos_para_traza(argumentos),
                                    recortar(resumen))

    def resolver(self, llamada: Any) -> types.Part:
        """Ejecuta una `function_call` de Gemini y arma su `function_response`.

        `llamada` es un `types.FunctionCall` (campos `name`, `args`, `id`).
        La respuesta lleva el mismo nombre y, si Gemini envió `id`, el mismo id.
        """
        contenido, es_error = self.ejecutar(llamada.name, dict(llamada.args or {}))
        return resultado_herramienta(llamada.name, contenido, es_error, getattr(llamada, "id", None))


def resultado_herramienta(
    nombre: str,
    contenido: str,
    es_error: bool = False,
    id_llamada: str | None = None,
) -> types.Part:
    """Parte `function_response` que responde a la `function_call` del mismo nombre.

    Gemini usa la clave "output" para el resultado y "error" para los fallos.
    Las partes se devuelven al modelo dentro de `types.Content(role="user", ...)`.
    """
    respuesta = {"error": contenido} if es_error else {"output": contenido}
    return types.Part.from_function_response(name=nombre, response=respuesta, id=id_llamada)
