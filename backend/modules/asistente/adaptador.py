"""Implementación real de `RepositorioIncidentes` (agentes/comun/repositorio.py) con el ORM.

Solo lectura: ninguna consulta crea, modifica ni borra filas. Devuelve tipos
simples (int, list, dict, str) y traduce los valores del backend a los que
espera el agente:

- Estados de ticket: PENDIENTE_DIAGNOSTICO, DIAGNOSTICADO, EN_PROCESO, RESUELTO.
- Severidad de logs: WARNING (nunca la forma corta WARN).
- Fechas: texto ISO 8601.
"""
from __future__ import annotations

from datetime import date, datetime, time
from types import SimpleNamespace
from typing import Any

from django.core.exceptions import PermissionDenied
from django.utils import timezone

from core.permissions import IsAdminRole
from modules.logs.models import AuditLog
from modules.tickets.models import Dispositivo, Ticket

ESTADOS_AGENTE = ('PENDIENTE_DIAGNOSTICO', 'DIAGNOSTICADO', 'EN_PROCESO', 'RESUELTO')

# Variantes que pueden existir en la base (datos antiguos o cargados a mano).
_ALIAS_ESTADO = {
    'PENDIENTE': 'PENDIENTE_DIAGNOSTICO',
    'ABIERTO': 'PENDIENTE_DIAGNOSTICO',
    'NUEVO': 'PENDIENTE_DIAGNOSTICO',
    'EN PROCESO': 'EN_PROCESO',
    'EN_CURSO': 'EN_PROCESO',
    'CERRADO': 'RESUELTO',
}
_ALIAS_SEVERIDAD = {'WARN': 'WARNING', 'FATAL': 'CRITICAL'}


def normalizar_estado(valor: Any) -> str | None:
    """Convierte el estado guardado en la base al valor que conoce el agente."""
    if valor is None:
        return None
    texto = str(valor).strip().upper()
    return _ALIAS_ESTADO.get(texto, texto.replace(' ', '_'))


def normalizar_severidad(valor: Any) -> str | None:
    """WARN -> WARNING; el resto pasa a mayúsculas sin cambios."""
    if valor is None:
        return None
    texto = str(valor).strip().upper()
    return _ALIAS_SEVERIDAD.get(texto, texto)


def _variantes(valor: str, alias: dict[str, str]) -> list[str]:
    """Valores de la base que equivalen a `valor` (el propio y sus alias)."""
    return [valor, *(clave for clave, destino in alias.items() if destino == valor)]


def _iso(valor: datetime | date | None) -> str | None:
    return valor.isoformat() if valor is not None else None


def _con_zona(valor: datetime) -> datetime:
    """El agente envía fechas sin zona: se interpretan en la zona del proyecto."""
    return timezone.make_aware(valor) if timezone.is_naive(valor) else valor


def puede_consultar_logs(usuario: Any) -> bool:
    """La misma regla que protege /api/v1/logs/: `IsAdminRole` de core/permissions.py."""
    if usuario is None:
        return False
    return IsAdminRole().has_permission(SimpleNamespace(user=usuario), None)


class RepositorioDjango:
    """Consultas de solo lectura sobre tickets, dispositivos y logs de auditoría.

    `usuario` es quien hace la consulta. Los logs de auditoría solo se devuelven si
    tiene rol ADMIN; sin usuario, `consultar_logs` siempre se rechaza.
    """

    def __init__(self, usuario: Any = None) -> None:
        self.usuario = usuario

    def contar_tickets(
        self,
        estado: str | None,
        ubicacion: str | None,
        desde: date | None,
        hasta: date | None,
    ) -> int:
        consulta = Ticket.objects.all()
        if estado:
            consulta = consulta.filter(estado__in=_variantes(normalizar_estado(estado), _ALIAS_ESTADO))
        if ubicacion:
            consulta = consulta.filter(dispositivo__ubicacion__icontains=ubicacion.strip())
        if desde:
            consulta = consulta.filter(fecha_creacion__gte=_con_zona(datetime.combine(desde, time.min)))
        if hasta:
            consulta = consulta.filter(fecha_creacion__lte=_con_zona(datetime.combine(hasta, time.max)))
        return consulta.count()

    def listar_dispositivos(
        self,
        ubicacion: str | None,
        tipo: str | None,
        limite: int = 20,
    ) -> list[dict]:
        consulta = Dispositivo.objects.order_by('nombre', 'id')
        if ubicacion:
            consulta = consulta.filter(ubicacion__icontains=ubicacion.strip())
        if tipo:
            consulta = consulta.filter(tipo__icontains=tipo.strip())
        return list(consulta.values('id', 'nombre', 'tipo', 'ubicacion')[:max(limite, 0)])

    def tickets_de_dispositivo(
        self,
        nombre_dispositivo: str,
        limite: int = 10,
    ) -> list[dict]:
        filas = (
            Ticket.objects.filter(dispositivo__nombre__iexact=nombre_dispositivo.strip())
            .order_by('-fecha_creacion', '-id')
            .values('id', 'titulo', 'estado', 'prioridad', 'categoria_predecida',
                    'usuario_asignado', 'fecha_creacion')[:max(limite, 0)]
        )
        return [
            {**fila, 'estado': normalizar_estado(fila['estado']), 'fecha_creacion': _iso(fila['fecha_creacion'])}
            for fila in filas
        ]

    def consultar_logs(
        self,
        ruta: str | None,
        severidad: str | None,
        desde: datetime | None,
        hasta: datetime | None,
        limite: int = 50,
    ) -> list[dict]:
        # Defensa adicional: la vista ya no registra la herramienta para quien no es ADMIN.
        if not puede_consultar_logs(self.usuario):
            raise PermissionDenied('Los registros de auditoría solo están disponibles para administradores.')
        consulta = AuditLog.objects.order_by('-timestamp', '-id')
        if ruta:
            consulta = consulta.filter(path__icontains=ruta.strip())
        if severidad:
            consulta = consulta.filter(
                severity__in=_variantes(normalizar_severidad(severidad), _ALIAS_SEVERIDAD))
        if desde:
            consulta = consulta.filter(timestamp__gte=_con_zona(desde))
        if hasta:
            consulta = consulta.filter(timestamp__lte=_con_zona(hasta))
        filas = consulta.values('timestamp', 'user_identifier', 'method', 'path', 'status_code',
                                'duration_ms', 'severity', 'message')[:max(limite, 0)]
        return [
            {**fila, 'timestamp': _iso(fila['timestamp']), 'severity': normalizar_severidad(fila['severity'])}
            for fila in filas
        ]


class RepositorioRegistrado:
    """Envoltura que anota qué consultas usó el agente (para los «Datos usados» de la vista).

    Los nombres de los métodos coinciden con los de las herramientas del agente.
    """

    METODOS = ('contar_tickets', 'listar_dispositivos', 'tickets_de_dispositivo', 'consultar_logs')

    def __init__(self, repositorio: Any) -> None:
        self._repositorio = repositorio
        self.usadas: list[str] = []

    def __getattr__(self, nombre: str) -> Any:
        atributo = getattr(self._repositorio, nombre)
        if nombre not in self.METODOS:
            return atributo

        def registrar(*args: Any, **kwargs: Any) -> Any:
            if nombre not in self.usadas:
                self.usadas.append(nombre)
            return atributo(*args, **kwargs)

        return registrar


class ClasificadorDjango:
    """El servicio de predicción del primer parcial, expuesto al agente (ClasificadorIncidencias).

    Usa el mismo pipeline entrenado y la misma evaluación de relevancia que la vista NLP
    (`POST /api/v1/nlp/predecir/`), así el agente ve exactamente el resultado real del modelo.
    """

    def clasificar_incidencia(self, texto: str) -> dict:
        from django.conf import settings

        from agentes.comun.repositorio import ServicioNoDisponible
        from modules.nlp.adapters.modelo_entrenado import ModeloNoDisponible, cargar_pipeline, predecir_diagnostico
        from modules.nlp.services.relevancia import evaluar_relevancia
        from src.nlp.explicacion import explicar_pipeline_entrenado

        try:
            pipeline = cargar_pipeline(str(settings.NLP_PIPELINE_PATH))
            diagnostico = predecir_diagnostico(texto, pipeline)
            caracteristicas = explicar_pipeline_entrenado(pipeline, texto).get('caracteristicas_tfidf', [])
        except ModeloNoDisponible as error:
            raise ServicioNoDisponible(str(error.detail)) from error
        except Exception as error:  # cualquier otro fallo del modelo cuenta como servicio caído
            raise ServicioNoDisponible(f'Fallo del clasificador ({type(error).__name__}).') from error

        relevancia = evaluar_relevancia(diagnostico['probabilidad'], caracteristicas)
        return {
            'categoria': diagnostico['categoria_predecida'],
            'probabilidad': diagnostico['probabilidad'],
            'tiempo_inferencia_ms': diagnostico['tiempo_inferencia_ms'],
            'relevancia': relevancia,
        }
