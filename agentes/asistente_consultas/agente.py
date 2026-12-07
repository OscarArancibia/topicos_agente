"""El asistente de consultas: clasificar -> decidir -> investigar.

Es el patrón completo en un método: el enrutador clasifica la pregunta, el
asistente aplica el umbral de confianza (si no alcanza, pide una aclaración en
vez de adivinar) y el agente ReAct responde consultando las herramientas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agentes.asistente_consultas.react import AgenteReAct
from agentes.asistente_consultas.router import Enrutador
from agentes.asistente_consultas.tool_use import crear_registro
from agentes.comun.repositorio import RepositorioIncidentes
from agentes.comun.traza import Traza

INDICACION_ACLARAR = (
    "No pude identificar de qué trata tu pregunta. ¿Podrías precisar si es sobre "
    "**tickets** (incidentes reportados, su estado o prioridad), **equipos** "
    "(dispositivos de red y su historial) o **accesos** (registros de auditoría del sistema)?"
)


@dataclass
class Atencion:
    """Resultado de atender una pregunta: tipo, respuesta, si pidió aclaración y cuánto costó."""

    pregunta: str
    tipo: str
    respuesta: str
    completa: bool
    aclaracion: bool  # True si la confianza no alcanzó el umbral y se pidió precisar
    llamadas: int
    costo_total: float


class AsistenteConsultas:
    """Coordina el enrutador y el agente ReAct para responder cada pregunta."""

    def __init__(self, cliente: Any, repositorio: RepositorioIncidentes, traza: Traza) -> None:
        """Arma el enrutador, el registro de herramientas y el agente ReAct sobre un mismo cliente."""
        self.cliente = cliente
        self.traza = traza
        self.enrutador = Enrutador(cliente, traza=traza)
        self.registro = crear_registro(repositorio)
        self.agente = AgenteReAct(cliente, self.registro, traza)

    def responder(self, pregunta: str) -> Atencion:
        """Clasifica la pregunta y, si la clasificación es confiable, la investiga con ReAct."""
        uso = self.cliente.uso  # contador compartido: sirve para medir esta atención
        llamadas_antes, costo_antes = uso.llamadas, uso.costo_usd

        # 1. Clasificar: una llamada barata con el modelo rápido (la traza muestra la ruta).
        # La pregunta la imprime AgenteReAct.investigar; aquí no se repite.
        self.traza.seccion("Clasificación")
        ruta = self.enrutador.clasificar(pregunta)

        # 2. Decidir: con poca confianza no se adivina ni se consultan datos.
        if not self.enrutador.es_confiable(ruta):
            self.traza.nota(
                "Derivación:",
                f"confianza {ruta.confianza:.2f} bajo el umbral {self.enrutador.umbral} -> se pide aclaración",
                estilo="red",
            )
            self.traza.respuesta(INDICACION_ACLARAR, titulo="Aclaración")
            return Atencion(
                pregunta=pregunta,
                tipo=ruta.tipo,
                respuesta=INDICACION_ACLARAR,
                completa=False,
                aclaracion=True,
                llamadas=uso.llamadas - llamadas_antes,
                costo_total=uso.costo_usd - costo_antes,
            )

        # 3. Investigar: el agente ReAct consulta las herramientas y responde.
        resultado = self.agente.investigar(pregunta)
        self.traza.respuesta(resultado.respuesta)
        self.traza.uso(uso)

        return Atencion(
            pregunta=pregunta,
            tipo=ruta.tipo,
            respuesta=resultado.respuesta,
            completa=resultado.completa,
            aclaracion=False,
            llamadas=uso.llamadas - llamadas_antes,
            costo_total=uso.costo_usd - costo_antes,
        )
