"""Pruebas sin red de las rutas nuevas: incidencia (clasificador), fuera de alcance, saludo y fallo del servicio."""

from __future__ import annotations

import json

from agentes.asistente_consultas.agente import (
    RESPUESTA_FUERA_DE_ALCANCE,
    RESPUESTA_GENERAL,
    RESPUESTA_SERVICIO_NO_DISPONIBLE,
    AsistenteConsultas,
    Decision,
)
from agentes.asistente_consultas.router import Ruta
from agentes.asistente_consultas.tool_use import crear_registro
from agentes.comun.pruebas import ClienteGuion, respuesta_herramienta, respuesta_texto
from agentes.comun.repositorio import ServicioNoDisponible
from agentes.comun.traza import Traza
from agentes.pruebas.test_agente import RepositorioFalso

CLASIFICACION_DHCP = {
    "categoria": "FALLO_DHCP",
    "probabilidad": 0.81,
    "tiempo_inferencia_ms": 4,
    "relevancia": {"nivel": "adecuada", "terminos_reconocidos": 5, "mensaje": None},
}


class ClasificadorFalso:
    """Doble del servicio de predicción: devuelve un resultado fijo o falla."""

    def __init__(self, resultado: dict | None = None, falla: bool = False) -> None:
        self.resultado = resultado or CLASIFICACION_DHCP
        self.falla = falla
        self.textos: list[str] = []

    def clasificar_incidencia(self, texto: str) -> dict:
        self.textos.append(texto)
        if self.falla:
            raise ServicioNoDisponible("El modelo no está disponible.")
        return self.resultado


def asistente(cliente: ClienteGuion, clasificador: ClasificadorFalso | None = None) -> AsistenteConsultas:
    return AsistenteConsultas(cliente, RepositorioFalso(), Traza(activa=False), clasificador)


def eventos(atencion, tipo: str) -> list[dict]:
    return [e for e in atencion.registro if e["evento"] == tipo]


def test_incidencia_usa_el_clasificador_y_recomienda_el_procedimiento():
    clasificador = ClasificadorFalso()
    cliente = ClienteGuion([
        Ruta(tipo="incidencia", confianza=0.9, motivo="falla de red"),
        Decision(accion="responder", motivo="síntoma claro", pregunta_al_usuario=""),
        respuesta_herramienta("procedimiento_recomendado", {"categoria": "FALLO_DHCP"}),
        respuesta_texto("## Respuesta\nCategoría **FALLO_DHCP** (81 %). Sigue PR-02."),
    ])

    atencion = asistente(cliente, clasificador).responder("Los equipos del laboratorio no obtienen IP")

    assert atencion.ruta == "incidencia"
    assert atencion.clasificacion == CLASIFICACION_DHCP
    assert clasificador.textos == ["Los equipos del laboratorio no obtienen IP"]
    assert atencion.completa is True and atencion.aclaracion is False
    # La categoría real llegó al especialista y este consultó el manual.
    primer_mensaje = cliente.llamadas[2]["mensajes"][0].parts[0].text
    assert "FALLO_DHCP" in primer_mensaje
    resultado_manual = cliente.llamadas[3]["mensajes"][-1].parts[0].function_response.response["output"]
    assert "PR-02" in resultado_manual
    # Registro reproducible: ruta, herramientas con argumentos, resultados y decisión.
    assert eventos(atencion, "ruta")[0]["tipo"] == "incidencia"
    assert [e["nombre"] for e in eventos(atencion, "herramienta")] == ["clasificar_incidencia", "procedimiento_recomendado"]
    assert eventos(atencion, "decision")[0]["accion"] == "responder"
    assert json.loads(eventos(atencion, "resultado")[0]["texto"])["categoria"] == "FALLO_DHCP"


def test_incidencia_poco_concluyente_pide_informacion():
    clasificador = ClasificadorFalso({**CLASIFICACION_DHCP, "probabilidad": 0.26,
                                      "relevancia": {"nivel": "sin_relacion", "terminos_reconocidos": 0,
                                                     "mensaje": "sin términos"}})
    cliente = ClienteGuion([
        Ruta(tipo="incidencia", confianza=0.8, motivo="reporta un problema"),
        Decision(accion="pedir_informacion", motivo="sin términos de red",
                 pregunta_al_usuario="¿Qué síntoma observas y en qué equipo?"),
    ])

    atencion = asistente(cliente, clasificador).responder("algo anda mal en la oficina")

    assert atencion.aclaracion is True and atencion.completa is False
    assert atencion.respuesta == "¿Qué síntoma observas y en qué equipo?"
    assert atencion.llamadas == 2  # enrutador + decisión: no se investigó nada
    assert eventos(atencion, "decision")[0]["accion"] == "pedir_informacion"


def test_fallo_del_servicio_de_prediccion_da_mensaje_claro():
    cliente = ClienteGuion([Ruta(tipo="incidencia", confianza=0.9, motivo="falla de red")])

    atencion = asistente(cliente, ClasificadorFalso(falla=True)).responder("no hay internet en el laboratorio")

    assert atencion.ruta == "servicio_no_disponible"
    assert atencion.respuesta == RESPUESTA_SERVICIO_NO_DISPONIBLE
    assert atencion.completa is False
    assert atencion.llamadas == 1  # sin clasificación no se llama al modelo para adivinar
    assert "ServicioNoDisponible" in eventos(atencion, "error_herramienta")[0]["texto"]


def test_fuera_de_alcance_no_usa_herramientas():
    cliente = ClienteGuion([Ruta(tipo="fuera_de_alcance", confianza=0.95, motivo="receta de cocina")])
    clasificador = ClasificadorFalso()

    atencion = asistente(cliente, clasificador).responder("dame una receta de pan")

    assert atencion.ruta == "fuera_de_alcance"
    assert atencion.respuesta == RESPUESTA_FUERA_DE_ALCANCE
    assert atencion.llamadas == 1
    assert clasificador.textos == [] and eventos(atencion, "herramienta") == []


def test_saludo_responde_la_presentacion():
    cliente = ClienteGuion([Ruta(tipo="general", confianza=0.9, motivo="saludo")])
    atencion = asistente(cliente).responder("hola")
    assert atencion.ruta == "general" and atencion.respuesta == RESPUESTA_GENERAL


def test_herramientas_nuevas_validan_sus_argumentos():
    registro = crear_registro(RepositorioFalso(), ClasificadorFalso())
    assert "clasificar_incidencia" in registro and "procedimiento_recomendado" in registro

    texto, es_error = registro.ejecutar("procedimiento_recomendado", {"categoria": "senal debil"})
    assert not es_error and "PR-06" in texto
    _, es_error = registro.ejecutar("procedimiento_recomendado", {"categoria": "INVENTADA"})
    assert es_error
    _, es_error = registro.ejecutar("clasificar_incidencia", {"texto": " "})
    assert es_error
    # Sin clasificador la herramienta no se ofrece al modelo.
    assert "clasificar_incidencia" not in crear_registro(RepositorioFalso())
