"""Pruebas sin red del asistente completo: enrutador + ReAct con ClienteGuion."""

from __future__ import annotations

from agentes.asistente_consultas.agente import INDICACION_ACLARAR, AsistenteConsultas
from agentes.asistente_consultas.router import Ruta
from agentes.comun.pruebas import ClienteGuion, respuesta_herramienta, respuesta_texto
from agentes.comun.traza import Traza


class RepositorioFalso:
    """Repositorio en memoria que anota cada consulta recibida."""

    def __init__(self) -> None:
        self.consultas: list[str] = []

    def contar_tickets(self, estado, ubicacion, desde, hasta) -> int:
        self.consultas.append("contar_tickets")
        return 4

    def listar_dispositivos(self, ubicacion, tipo, limite=20) -> list[dict]:
        self.consultas.append("listar_dispositivos")
        return []

    def tickets_de_dispositivo(self, nombre_dispositivo, limite=10) -> list[dict]:
        self.consultas.append("tickets_de_dispositivo")
        return []

    def consultar_logs(self, ruta, severidad, desde, hasta, limite=50) -> list[dict]:
        self.consultas.append("consultar_logs")
        return []


def crear_asistente(cliente: ClienteGuion, repositorio: RepositorioFalso) -> AsistenteConsultas:
    return AsistenteConsultas(cliente, repositorio, Traza(activa=False))


def guion_tickets() -> ClienteGuion:
    return ClienteGuion([
        Ruta(tipo="tickets", confianza=0.9, motivo="tickets pendientes"),
        respuesta_herramienta("contar_tickets", {"estado": "PENDIENTE_DIAGNOSTICO"}),
        respuesta_texto("## Respuesta\nHay 4 tickets pendientes de diagnóstico."),
    ])


def test_pregunta_clara_sobre_tickets():
    repositorio = RepositorioFalso()
    atencion = crear_asistente(guion_tickets(), repositorio).responder("¿Cuántos tickets pendientes hay?")

    assert atencion.tipo == "tickets"
    assert atencion.aclaracion is False
    assert atencion.completa is True
    assert "4 tickets pendientes" in atencion.respuesta
    assert repositorio.consultas == ["contar_tickets"]


def test_pregunta_ambigua_pide_aclaracion_sin_consultar_datos():
    repositorio = RepositorioFalso()
    cliente = ClienteGuion([Ruta(tipo="general", confianza=0.3, motivo="sin tema claro")])

    atencion = crear_asistente(cliente, repositorio).responder("tengo un problema")

    assert atencion.aclaracion is True
    assert atencion.completa is False
    assert atencion.respuesta == INDICACION_ACLARAR
    assert repositorio.consultas == []  # ninguna herramienta tocó el repositorio
    assert [llamada["tipo"] for llamada in cliente.llamadas] == ["estructurado"]  # solo el enrutador


def test_llamadas_coincide_con_las_registradas_en_el_cliente():
    cliente = guion_tickets()

    atencion = crear_asistente(cliente, RepositorioFalso()).responder("¿Cuántos tickets pendientes hay?")

    assert atencion.llamadas == len(cliente.llamadas) == 3  # enrutador + 2 pasos ReAct
    assert atencion.costo_total == 0.0  # ClienteGuion no registra tokens
