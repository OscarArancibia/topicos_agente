"""Pruebas de las herramientas sin llamar al modelo ni a Django."""

from __future__ import annotations

import json
from datetime import date, datetime

from google.genai import types

from agentes.asistente_consultas.tool_use import crear_registro
from agentes.comun.herramientas import Herramienta, RegistroHerramientas


class RepositorioFalso:
    """Repositorio en memoria que cumple `RepositorioIncidentes`."""

    def __init__(self) -> None:
        self.tickets = [
            {"id": 1, "estado": "PENDIENTE_DIAGNOSTICO", "ubicacion": "Lima", "fecha": date(2026, 11, 3)},
            {"id": 2, "estado": "PENDIENTE_DIAGNOSTICO", "ubicacion": "Lima", "fecha": date(2026, 12, 1)},
            {"id": 3, "estado": "RESUELTO", "ubicacion": "Lima", "fecha": date(2026, 12, 2)},
            {"id": 4, "estado": "PENDIENTE_DIAGNOSTICO", "ubicacion": "Cusco", "fecha": date(2026, 12, 2)},
        ]
        self.llamadas: list[tuple[str, dict]] = []

    def contar_tickets(self, estado, ubicacion, desde, hasta) -> int:
        self.llamadas.append(("contar_tickets", {"estado": estado, "ubicacion": ubicacion, "desde": desde, "hasta": hasta}))
        return sum(
            1
            for t in self.tickets
            if (estado is None or t["estado"] == estado)
            and (ubicacion is None or t["ubicacion"] == ubicacion)
            and (desde is None or t["fecha"] >= desde)
            and (hasta is None or t["fecha"] <= hasta)
        )

    def listar_dispositivos(self, ubicacion, tipo, limite=20) -> list[dict]:
        return []

    def tickets_de_dispositivo(self, nombre_dispositivo, limite=10) -> list[dict]:
        return []

    def consultar_logs(self, ruta, severidad, desde, hasta, limite=50) -> list[dict]:
        self.llamadas.append(("consultar_logs", {"desde": desde, "limite": limite}))
        return []


def test_ejecuta_una_herramienta_simple():
    sumar = Herramienta(
        nombre="sumar",
        descripcion="Suma dos números enteros.",
        funcion=lambda a, b: a + b,
        parametros={"a": {"type": "integer"}, "b": {"type": "integer"}},
    )
    texto, es_error = RegistroHerramientas([sumar]).ejecutar("sumar", {"a": 2, "b": 3})

    assert es_error is False
    assert texto == "5"


def test_contar_tickets_devuelve_el_numero_esperado():
    repositorio = RepositorioFalso()
    registro = crear_registro(repositorio)

    texto, es_error = registro.ejecutar(
        "contar_tickets",
        {"estado": "pendiente_diagnostico", "ubicacion": "Lima", "desde": "2026-12-01"},
    )

    assert es_error is False
    assert json.loads(texto)["cantidad"] == 1
    # Los textos del modelo llegan al repositorio como tipos reales.
    _, argumentos = repositorio.llamadas[0]
    assert argumentos == {
        "estado": "PENDIENTE_DIAGNOSTICO",
        "ubicacion": "Lima",
        "desde": date(2026, 12, 1),
        "hasta": None,
    }


def test_fecha_mal_escrita_devuelve_texto_de_error():
    repositorio = RepositorioFalso()
    registro = crear_registro(repositorio)

    texto, es_error = registro.ejecutar("contar_tickets", {"desde": "1 de diciembre"})

    assert es_error is True
    assert isinstance(texto, str)
    assert "1 de diciembre" in texto and "AAAA-MM-DD" in texto
    assert repositorio.llamadas == []  # no se llegó a consultar


def test_otros_errores_de_conversion_traen_es_error():
    registro = crear_registro(RepositorioFalso())

    casos = [
        ("listar_dispositivos", {"limite": "muchos"}, "entero"),
        ("contar_tickets", {"estado": "CERRADO"}, "PENDIENTE_DIAGNOSTICO"),
        ("consultar_logs", {"severidad": "GRAVE"}, "CRITICAL"),
    ]
    for nombre, argumentos, pista in casos:
        texto, es_error = registro.ejecutar(nombre, argumentos)
        assert es_error is True, nombre
        assert pista in texto, nombre


def test_error_de_conversion_viaja_a_gemini_con_clave_error():
    registro = crear_registro(RepositorioFalso())
    llamada = types.FunctionCall(name="contar_tickets", args={"hasta": "ayer"}, id="c1")

    respuesta = registro.resolver(llamada).function_response

    assert respuesta.name == "contar_tickets" and respuesta.id == "c1"
    assert set(respuesta.response) == {"error"}
    assert "AAAA-MM-DD" in respuesta.response["error"]


def test_consultar_logs_convierte_fecha_hora_y_limite():
    repositorio = RepositorioFalso()
    registro = crear_registro(repositorio)

    registro.ejecutar("consultar_logs", {"desde": "2026-12-01T08:30", "limite": "500"})

    _, argumentos = repositorio.llamadas[0]
    assert argumentos == {"desde": datetime(2026, 12, 1, 8, 30), "limite": 100}


def test_herramienta_inexistente_devuelve_error_como_texto():
    registro = crear_registro(RepositorioFalso())

    texto, es_error = registro.ejecutar("borrar_tickets", {})

    assert es_error is True
    assert "borrar_tickets" in texto and "no existe" in texto
    assert "contar_tickets" in texto  # el modelo ve qué herramientas sí hay
