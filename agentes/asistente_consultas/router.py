"""El enrutador: una llamada barata que clasifica la pregunta y elige el tipo de consulta.

No responde al usuario ni usa herramientas; solo decide qué clase de datos hacen
falta (tickets, equipos o accesos). Por eso puede ir en el modelo rápido y se
puede evaluar como cualquier clasificador.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from agentes.comun.traza import Traza

# Los tipos válidos de consulta. Al ser un Literal, la salida estructurada
# obliga al enrutador a elegir uno de estos y nada más.
Tipo = Literal["incidencia", "tickets", "equipos", "accesos", "general", "fuera_de_alcance"]

SISTEMA_ENRUTADOR = """Eres el enrutador del asistente de consultas de una mesa de ayuda de redes.
Lee la pregunta del usuario y elige qué tipo de consulta es. No respondas la pregunta.

Tipos:
- incidencia: el usuario DESCRIBE una falla o síntoma de red que está ocurriendo y quiere saber
  qué es o qué hacer («el laboratorio se quedó sin internet», «el wifi se corta cada rato»,
  «no me asigna IP»). Va al especialista que usa el clasificador de incidencias.
- tickets: incidentes reportados. Cuántos hay, en qué estado (pendiente de diagnóstico,
  diagnosticado, en proceso, resuelto), su prioridad, categoría o técnico asignado,
  filtrados por fechas o por la ubicación del equipo afectado.
- equipos: dispositivos de red (routers, switches, access points...). Inventario por
  tipo o ubicación, y el historial de tickets de un dispositivo concreto.
- accesos: registros de auditoría del sistema. Peticiones a una ruta, errores,
  severidad (INFO, WARNING, ERROR, CRITICAL), usuarios y tiempos de respuesta.
- general: saludos y preguntas sobre el propio sistema o el asistente.
- fuera_de_alcance: temas ajenos a la mesa de ayuda de redes (recetas, deportes, tareas
  escolares, programación general...) o pedidos de crear, modificar o borrar datos.

Reglas:
- motivo: la categoría detectada en pocas palabras (por ejemplo «tickets pendientes por ubicación»).
- confianza: número entre 0 y 1. Usa menos de 0,5 si la pregunta no dice de qué trata
  (por ejemplo «tengo un problema» o «ayuda»).
- Elige general para saludos y preguntas sobre el sistema, no como comodín.
- Si el usuario cuenta un problema de red, es incidencia aunque mencione un equipo o ubicación.
- Si el tema es claramente ajeno a redes, usa fuera_de_alcance con confianza alta."""


class Ruta(BaseModel):
    """Decisión del enrutador: qué tipo de consulta es, con cuánta seguridad y por qué."""

    tipo: Tipo = Field(description="Tipo: incidencia, tickets, equipos, accesos, general o fuera_de_alcance.")
    confianza: float = Field(description="Entre 0 y 1: qué tan claro es el tema de la pregunta.")
    motivo: str = Field(description="Categoría detectada en pocas palabras.")


class Enrutador:
    """Clasifica cada pregunta con el modelo rápido."""

    def __init__(self, cliente: Any, umbral: float = 0.6, *, traza: Traza | None = None) -> None:
        """Recibe el cliente LLM, el umbral de confianza y, opcionalmente, la traza."""
        self.cliente = cliente
        self.umbral = umbral
        self.modelo = cliente.config.modelo_rapido
        self.traza = traza or Traza(activa=False)

    def clasificar(self, pregunta: str) -> Ruta:
        """Devuelve la ruta elegida para una pregunta (una sola llamada estructurada)."""
        # El original pasa esfuerzo="low"; ClienteLLM (Gemini) no tiene ese parámetro.
        ruta = self.cliente.estructurado(
            Ruta,
            f"Pregunta del usuario:\n{pregunta}",
            sistema=SISTEMA_ENRUTADOR,
            modelo=self.modelo,
        )
        self.traza.nota("🧭 Ruta:", f"{ruta.tipo} (confianza {ruta.confianza:.2f}) · {ruta.motivo}")
        return ruta

    def es_confiable(self, ruta: Ruta) -> bool:
        """Dice si la confianza alcanza el umbral; si no, el asistente no debe adivinar."""
        return ruta.confianza >= self.umbral
