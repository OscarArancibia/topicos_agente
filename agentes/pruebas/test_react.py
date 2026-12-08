"""Pruebas sin red del agente ReAct con ClienteGuion y un repositorio falso."""

from __future__ import annotations

import logging

import pytest
from google.genai import types

from agentes.asistente_consultas.agente import AsistenteConsultas
from agentes.asistente_consultas.react import MENSAJE_LIMITE_LLAMADAS, AgenteReAct, Paso
from agentes.asistente_consultas.router import Ruta
from agentes.asistente_consultas.tool_use import crear_registro
from agentes.comun.config import MAX_LLAMADAS_POR_PASO, cargar_config, leer_max_llamadas_por_paso
from agentes.comun.pruebas import ClienteGuion, respuesta_herramienta, respuesta_herramientas, respuesta_texto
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


def crear_agente(cliente: ClienteGuion, max_pasos: int = 8, max_llamadas_por_paso: int | None = None) -> AgenteReAct:
    return AgenteReAct(cliente, crear_registro(RepositorioFalso()), Traza(activa=False), max_pasos=max_pasos,
                       max_llamadas_por_paso=max_llamadas_por_paso)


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


# ---------------------------------------------------------------------- #
# Tope de llamadas a herramientas por paso (MAX_LLAMADAS_POR_PASO)
# ---------------------------------------------------------------------- #
CINCO_LLAMADAS = [
    ("contar_tickets", {"estado": "RESUELTO"}, "c1"),
    ("listar_dispositivos", {"ubicacion": "Lima"}, "c2"),
    ("tickets_de_dispositivo", {"nombre_dispositivo": "SW-CORE-01"}, "c3"),
    ("consultar_logs", {"severidad": "ERROR"}, "c4"),
    ("contar_tickets", {"estado": "PENDIENTE_DIAGNOSTICO"}, "c5"),
]


def respuestas_enviadas(cliente: ClienteGuion) -> list:
    """function_response que el agente devolvió al modelo tras el primer turno."""
    return [p.function_response for p in cliente.llamadas[1]["mensajes"][-1].parts]


def test_cinco_llamadas_con_tope_tres_ejecuta_tres_y_responde_las_cinco():
    cliente = ClienteGuion([respuesta_herramientas(CINCO_LLAMADAS), respuesta_texto("## Respuesta\nListo.")])

    resultado = crear_agente(cliente, max_llamadas_por_paso=3).investigar("Resumen general")

    paso = resultado.pasos[0]
    assert [a["herramienta"] for a in paso.acciones] == ["contar_tickets", "listar_dispositivos", "tickets_de_dispositivo"]
    assert [o["herramienta"] for o in paso.omitidas] == ["consultar_logs", "contar_tickets"]
    assert resultado.llamadas_omitidas == 2
    assert resultado.completa is True

    respuestas = respuestas_enviadas(cliente)
    assert len(respuestas) == 5
    # Mismo orden, nombre e id que las llamadas del modelo.
    assert [(r.name, r.id) for r in respuestas] == [(n, i) for n, _, i in CINCO_LLAMADAS]
    assert all("output" in r.response for r in respuestas[:3])
    assert [r.response for r in respuestas[3:]] == [{"error": MENSAJE_LIMITE_LLAMADAS}] * 2


def test_tope_uno_ejecuta_una_sola():
    cliente = ClienteGuion([respuesta_herramientas(CINCO_LLAMADAS[:3]), respuesta_texto("Listo.")])

    resultado = crear_agente(cliente, max_llamadas_por_paso=1).investigar("Resumen general")

    assert [a["herramienta"] for a in resultado.pasos[0].acciones] == ["contar_tickets"]
    assert resultado.llamadas_omitidas == 2
    respuestas = respuestas_enviadas(cliente)
    assert len(respuestas) == 3
    assert "output" in respuestas[0].response
    assert all(r.response == {"error": MENSAJE_LIMITE_LLAMADAS} for r in respuestas[1:])


def test_una_llamada_por_turno_no_cambia():
    cliente = ClienteGuion([
        respuesta_herramienta("contar_tickets", {"estado": "RESUELTO"}, "c1"),
        respuesta_herramienta("listar_dispositivos", {"ubicacion": "Lima"}, "c2"),
        respuesta_texto("Listo."),
    ])

    resultado = crear_agente(cliente).investigar("¿Cuántos resueltos y qué equipos hay en Lima?")

    assert resultado.llamadas_omitidas == 0
    assert [p.omitidas for p in resultado.pasos] == [[], []]
    assert [p.acciones[0]["herramienta"] for p in resultado.pasos] == ["contar_tickets", "listar_dispositivos"]
    assert '"cantidad": 7' in resultado.pasos[0].observaciones[0]["texto"]


def test_validacion_de_argumentos_sigue_igual_dentro_del_tope():
    llamadas = [("contar_tickets", {"estado": "INVENTADO"}, "c1"), ("contar_tickets", {}, "c2")]
    cliente = ClienteGuion([respuesta_herramientas(llamadas), respuesta_texto("Listo.")])

    resultado = crear_agente(cliente, max_llamadas_por_paso=3).investigar("Tickets")

    error, correcto = resultado.pasos[0].observaciones
    assert error["es_error"] is True and "no admite 'INVENTADO'" in error["texto"]
    assert correcto["es_error"] is False
    assert resultado.llamadas_omitidas == 0


def test_tope_por_defecto_sale_de_la_config_del_cliente():
    assert MAX_LLAMADAS_POR_PASO == 3
    assert crear_agente(ClienteGuion()).max_llamadas_por_paso == 3  # ClienteGuion no lo define
    cliente = ClienteGuion()
    cliente.config.max_llamadas_por_paso = 2
    assert crear_agente(cliente).max_llamadas_por_paso == 2


@pytest.mark.parametrize("valor", ["0", "11", "abc", "-1", "2.5"])
def test_valor_de_entorno_invalido_usa_tres(valor, caplog):
    with caplog.at_level(logging.WARNING, logger="agentes.comun.config"):
        assert leer_max_llamadas_por_paso(valor) == 3
    assert "MAX_LLAMADAS_POR_PASO" in caplog.text


@pytest.mark.parametrize("valor, esperado", [(None, 3), ("", 3), ("1", 1), (" 5 ", 5), ("10", 10)])
def test_valor_de_entorno_valido(valor, esperado):
    assert leer_max_llamadas_por_paso(valor) == esperado


@pytest.mark.parametrize("valor, esperado", [("0", 3), ("11", 3), ("abc", 3), ("4", 4)])
def test_cargar_config_lee_la_variable_de_entorno(monkeypatch, valor, esperado):
    monkeypatch.setenv("GEMINI_API_KEY", "llave-de-prueba")
    monkeypatch.setenv("MAX_LLAMADAS_POR_PASO", valor)
    assert cargar_config().max_llamadas_por_paso == esperado


def test_atencion_incluye_llamadas_omitidas():
    cliente = ClienteGuion([
        Ruta(tipo="tickets", confianza=0.9, motivo="resumen"),
        respuesta_herramientas(CINCO_LLAMADAS),
        respuesta_texto("## Respuesta\nListo."),
    ])

    atencion = AsistenteConsultas(cliente, RepositorioFalso(), Traza(activa=False)).responder("Resumen general")

    assert atencion.llamadas_omitidas == 2
    assert atencion.llamadas == 3  # llamadas al modelo: enrutador + 2 turnos ReAct
    omitidas = [e for e in atencion.registro if e["evento"] == "llamada_omitida"]
    assert [e["nombre"] for e in omitidas] == ["consultar_logs", "contar_tickets"]
    assert len([e for e in atencion.registro if e["evento"] == "herramienta"]) == 3
