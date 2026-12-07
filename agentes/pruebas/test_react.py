"""Pruebas sin red del agente ReAct con ClienteGuion y un repositorio falso."""

from __future__ import annotations

from google.genai import types

from agentes.asistente_consultas.react import AgenteReAct, Paso
from agentes.asistente_consultas.tool_use import crear_registro
from agentes.comun.pruebas import ClienteGuion, respuesta_herramienta, respuesta_texto
from agentes.comun.traza import Traza


class RepositorioFalso:
    """Repositorio mínimo en memoria que cumple `RepositorioIncidentes`."""

    def contar_tickets(self, estado, ubicacion, desde, hasta) -> int:
        return 7

    def listar_dispositivos(self, ubicacion, tipo, limite=20) -> list[dict]:
        return [{"id": 1, "nombre": "SW-CORE-01", "tipo": "Switch", "ubicacion": "Lima"}]

    def tickets_de_dispositivo(self, nombre_dispositivo, limite=10) -> list[dict]:
        return []

    def consultar_logs(self, ruta, severidad, desde, hasta, limite=50) -> list[dict]:
        return []


def crear_agente(cliente: ClienteGuion, max_pasos: int = 8) -> AgenteReAct:
    return AgenteReAct(cliente, crear_registro(RepositorioFalso()), Traza(activa=False), max_pasos=max_pasos)


def test_termina_cuando_el_modelo_responde():
    cliente = ClienteGuion([
        respuesta_herramienta("contar_tickets", {"estado": "RESUELTO"}, "c1", pensamiento="Cuento resueltos."),
        respuesta_texto("## Respuesta\nHay 7 tickets resueltos."),
    ])

    resultado = crear_agente(cliente).investigar("¿Cuántos tickets resueltos hay?")

    assert resultado.completa is True
    assert resultado.respuesta.startswith("## Respuesta")
    assert len(resultado.pasos) == 1
    paso = resultado.pasos[0]
    assert paso.pensamiento == "Cuento resueltos."
    assert paso.acciones == [{"herramienta": "contar_tickets", "entrada": {"estado": "RESUELTO"}}]
    assert '"cantidad": 7' in paso.observaciones[0]["texto"]
    # Cada llamada recibió el historial que había en ese momento.
    primera = cliente.llamadas[0]["mensajes"]
    assert [c.role for c in primera] == ["user"]
    historial = cliente.llamadas[1]["mensajes"]
    assert [c.role for c in historial] == ["user", "model", "user"]
    llamadas_modelo = [p.function_call.name for p in historial[1].parts if p.function_call]
    assert llamadas_modelo == ["contar_tickets"]
    assert historial[2].parts[0].function_response.name == "contar_tickets"


def test_llega_al_tope_y_cierra_incompleta():
    def responder(tipo, mensajes, opciones):
        if opciones.get("herramientas"):
            return respuesta_herramienta("listar_dispositivos", {"ubicacion": "Lima"})
        return respuesta_texto("## Respuesta\nParcial.")

    cliente = ClienteGuion(responder=responder)

    resultado = crear_agente(cliente, max_pasos=3).investigar("¿Qué equipos fallan en Lima?")

    assert resultado.completa is False
    assert len(resultado.pasos) == 3
    assert "tope de 3 pasos" in resultado.respuesta
    # 3 pasos con herramientas + 1 cierre sin herramientas.
    assert len(cliente.llamadas) == 4
    assert "herramientas" not in cliente.llamadas[-1]
    assert "SW-CORE-01" in cliente.llamadas[-1]["mensajes"]  # la bitácora va al cierre


def test_paso_a_markdown_incluye_herramienta_y_observacion():
    paso = Paso(
        numero=2,
        pensamiento="",
        acciones=[{"herramienta": "consultar_logs", "entrada": {"severidad": "ERROR"}}],
        observaciones=[{"texto": "3 errores en /api/v1/tickets", "es_error": False}],
    )

    texto = paso.a_markdown()

    assert "### Paso 2" in texto
    assert "(sin resumen)" in texto
    assert "consultar_logs" in texto
    assert "3 errores en /api/v1/tickets" in texto
