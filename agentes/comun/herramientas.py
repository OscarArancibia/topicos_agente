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
from typing import Any, Callable

from google.genai import types


@dataclass
class Herramienta:
    """Una función de Python descrita para que el modelo sepa cuándo usarla."""

    nombre: str
    descripcion: str
    funcion: Callable[..., Any]
    parametros: dict[str, dict] = field(default_factory=dict)
    requeridos: list[str] | None = None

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

    def ejecutar(self, entrada: dict) -> str:
        """Llama a la función con los argumentos del modelo y devuelve texto."""
        resultado = self.funcion(**entrada)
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
        herramienta = self._por_nombre.get(nombre)
        if herramienta is None:
            disponibles = ", ".join(self._por_nombre)
            return f"La herramienta '{nombre}' no existe. Disponibles: {disponibles}.", True
        try:
            return herramienta.ejecutar(entrada), False
        except Exception as error:  # el modelo debe enterarse de cualquier fallo
            return f"Error al ejecutar {nombre}: {type(error).__name__}: {error}", True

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
