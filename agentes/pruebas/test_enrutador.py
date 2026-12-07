"""Pruebas del enrutador con respuestas guionizadas (sin llamar al modelo)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agentes.asistente_consultas.router import Enrutador, Ruta
from agentes.comun.pruebas import ClienteGuion


def test_pregunta_clara_devuelve_la_ruta_y_es_confiable():
    ruta_preparada = Ruta(tipo="tickets", confianza=0.92, motivo="tickets pendientes")
    cliente = ClienteGuion([ruta_preparada])
    enrutador = Enrutador(cliente)

    ruta = enrutador.clasificar("¿Cuántos tickets pendientes hay en Lima?")

    assert ruta == ruta_preparada
    assert enrutador.es_confiable(ruta) is True
    # Usa el modelo rápido y no envía parámetros que ClienteLLM no acepta.
    llamada = cliente.llamadas[0]
    assert llamada["tipo"] == "estructurado"
    assert llamada["modelo"] == "modelo-rapido-de-prueba"
    assert "esfuerzo" not in llamada


def test_confianza_baja_no_es_confiable():
    cliente = ClienteGuion([{"tipo": "general", "confianza": 0.3, "motivo": "sin tema claro"}])
    enrutador = Enrutador(cliente)

    ruta = enrutador.clasificar("ayuda")

    assert ruta.confianza == 0.3
    assert enrutador.es_confiable(ruta) is False


def test_tipo_fuera_de_la_lista_no_pasa_la_validacion():
    cliente = ClienteGuion([{"tipo": "ventas", "confianza": 0.9, "motivo": "precio"}])
    enrutador = Enrutador(cliente)

    with pytest.raises(ValidationError):
        enrutador.clasificar("¿Cuánto cuesta un router?")
