"""Repositorio de incidentes: la única puerta de los agentes hacia los datos.

Los agentes no conocen Django ni la base de datos. Dependen de este contrato
(`Protocol`), que devuelve solo tipos simples (int, list, dict, str), y el
backend aporta la implementación real. En las pruebas se usa un doble en memoria.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Protocol


class RepositorioIncidentes(Protocol):
    """Consultas de solo lectura sobre tickets, dispositivos y logs de auditoría.

    Las claves de los dicts usan los nombres reales de los campos del backend
    (tablas `tickets`, `dispositivos` y el modelo `AuditLog`). Las fechas se
    devuelven como texto ISO 8601 para que el modelo pueda leerlas.
    """

    def contar_tickets(
        self,
        estado: str | None,
        ubicacion: str | None,
        desde: date | None,
        hasta: date | None,
    ) -> int:
        """Devuelve cuántos tickets cumplen los filtros (None = sin filtro).

        - `estado`: PENDIENTE_DIAGNOSTICO, DIAGNOSTICADO, EN_PROCESO o RESUELTO.
        - `ubicacion`: filtra por `Dispositivo.ubicacion` del dispositivo
          asociado al ticket.
        - `desde` / `hasta`: rango inclusivo sobre `fecha_creacion`.
        """
        ...

    def listar_dispositivos(
        self,
        ubicacion: str | None,
        tipo: str | None,
        limite: int = 20,
    ) -> list[dict]:
        """Devuelve hasta `limite` dispositivos que cumplen los filtros.

        Cada dict tiene las claves `id`, `nombre`, `tipo` y `ubicacion`.
        `ubicacion` filtra por `Dispositivo.ubicacion`; `tipo` por `Dispositivo.tipo`.
        """
        ...

    def tickets_de_dispositivo(
        self,
        nombre_dispositivo: str,
        limite: int = 10,
    ) -> list[dict]:
        """Devuelve los tickets más recientes del dispositivo con ese `nombre`.

        Cada dict tiene las claves `id`, `titulo`, `estado`, `prioridad`,
        `categoria_predecida`, `usuario_asignado` y `fecha_creacion`.
        Devuelve una lista vacía si el dispositivo no existe o no tiene tickets.
        """
        ...

    def consultar_logs(
        self,
        ruta: str | None,
        severidad: str | None,
        desde: datetime | None,
        hasta: datetime | None,
        limite: int = 50,
    ) -> list[dict]:
        """Devuelve hasta `limite` registros de auditoría, del más reciente al más antiguo.

        - `ruta`: se compara con `path` (por ejemplo "/api/v1/tickets").
        - `severidad`: se compara con `severity` (INFO, WARNING, ERROR o CRITICAL).
        - `desde` / `hasta`: rango sobre `timestamp`.

        Cada dict tiene las claves `timestamp`, `user_identifier`, `method`,
        `path`, `status_code`, `duration_ms`, `severity` y `message`.
        """
        ...


class ServicioNoDisponible(RuntimeError):
    """El servicio de predicción (clasificador del primer parcial) no pudo responder."""


class ClasificadorIncidencias(Protocol):
    """El servicio de predicción del primer parcial: clasifica la descripción de una incidencia.

    El backend lo implementa con el pipeline entrenado (scikit-learn) del módulo NLP.
    """

    def clasificar_incidencia(self, texto: str) -> dict:
        """Clasifica el texto con el modelo real y devuelve un dict con las claves:

        - `categoria`: una de CONGESTION_WIFI, FALLO_DHCP, FUNCIONAMIENTO_NORMAL,
          LATENCIA_ALTA, RIESGO_SEGURIDAD_DNS o SENAL_DEBIL.
        - `probabilidad`: probabilidad de esa categoría (0 a 1).
        - `tiempo_inferencia_ms`: duración de la predicción.
        - `relevancia`: {`nivel`: adecuada | baja_confianza | sin_relacion,
          `terminos_reconocidos`: int, `mensaje`: str | None}.

        Lanza `ServicioNoDisponible` si el modelo no se puede cargar o falla.
        """
        ...


# Las implementaciones reales viven en backend/modules/asistente/adaptador.py.
