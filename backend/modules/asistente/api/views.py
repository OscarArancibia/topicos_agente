"""Endpoints del asistente: conecta el agente de agentes/ con el ORM y el clasificador NLP.

La llave de Gemini se lee de agentes/.env (agentes.comun.config.cargar_config).
Nunca se devuelve al cliente ni se escribe en los logs ni en el registro de
ejecuciones: los errores se guardan solo con el tipo de excepción y su código HTTP.
"""
from __future__ import annotations

import logging
import sys
from dataclasses import asdict
from time import perf_counter
from typing import Any

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.asistente.adaptador import (
    ClasificadorDjango,
    RepositorioDjango,
    RepositorioRegistrado,
    puede_consultar_logs,
)
from modules.asistente.models import EjecucionAgente

# El paquete `agentes/` vive junto a backend/, en la carpeta padre de BASE_DIR.
_RAIZ_PROYECTO = str(settings.BASE_DIR.parent)
if _RAIZ_PROYECTO not in sys.path:
    sys.path.insert(0, _RAIZ_PROYECTO)

from agentes.asistente_consultas.agente import AsistenteConsultas  # noqa: E402
from agentes.asistente_consultas.tool_use import crear_registro  # noqa: E402
from agentes.comun.cliente import ClienteLLM, RespuestaRechazada  # noqa: E402
from agentes.comun.config import RAIZ as RAIZ_AGENTES, cargar_config  # noqa: E402
from agentes.comun.traza import Traza  # noqa: E402
from modules.asistente.traza import calcular_ruta, construir_traza  # noqa: E402  (usa agentes/, ya en sys.path)

logger = logging.getLogger(__name__)

LONGITUD_MAXIMA = 1000
MAXIMO_LISTADO = 100

# Temas que ofrece la aclaración del enrutador (INDICACION_ACLARAR en agentes/asistente_consultas/agente.py).
TEMAS_ACLARACION = ('incidencia', 'tickets', 'equipos', 'accesos')


def combinar_aclaracion(pregunta: str, aclaracion: str, detalle: str | None = None) -> str:
    """Único lugar donde se une la pregunta original con el tema elegido (y la respuesta del
    usuario a la pregunta específica de ese tema, si la hay)."""
    texto = f'Pregunta original: {pregunta}. Tema elegido por el usuario: {aclaracion}.'
    return f'{texto} Detalle del usuario: {detalle}.' if detalle else texto


def _errores_modelo() -> tuple[type[BaseException], ...]:
    """Excepciones que significan «el modelo rechazó la respuesta» o «falló la red»."""
    import requests
    from google.genai import errors as errores_genai
    from pydantic import ValidationError

    errores: list[type[BaseException]] = [
        RespuestaRechazada,
        errores_genai.APIError,
        requests.RequestException,
        ValidationError,  # el modelo devolvió una salida estructurada inválida
        OSError,  # ConnectionError, TimeoutError...
    ]
    try:
        import httpx2
        errores.append(httpx2.HTTPError)
    except ImportError:
        pass
    return tuple(errores)


class AsistenteNoConfigurado(RuntimeError):
    """Falta la llave de Gemini en agentes/.env."""


def crear_cliente() -> Any:
    """Cliente de Gemini con la configuración de agentes/.env (las pruebas lo reemplazan)."""
    try:
        config = cargar_config(RAIZ_AGENTES)
    except SystemExit as exc:  # cargar_config termina el programa si no hay llave
        raise AsistenteNoConfigurado() from exc
    return ClienteLLM(config)


def crear_clasificador() -> Any:
    """Servicio de predicción del primer parcial (las pruebas lo reemplazan)."""
    return ClasificadorDjango()


def _error(codigo: str, mensaje: str, estado: int, detalles: dict | None = None, **extra: Any) -> Response:
    cuerpo: dict[str, Any] = {'code': codigo, 'message': mensaje}
    if detalles:
        cuerpo['details'] = detalles
    return Response({'success': False, 'error': cuerpo, **extra}, status=estado)


def _es_admin(usuario) -> bool:
    perfil = getattr(usuario, 'profile', None)
    return bool(usuario.is_superuser or (perfil and perfil.role == 'ADMIN'))


def _modelos(cliente: Any) -> dict:
    config = getattr(cliente, 'config', None)
    return {'modelo': getattr(config, 'modelo', ''), 'modelo_rapido': getattr(config, 'modelo_rapido', '')}


class ConsultaAsistenteView(APIView):
    """POST {"pregunta": "..."} -> {"success": true, "data": Atencion, "meta": {...}}.

    Para responder una aclaración: {"pregunta": "<pregunta original>", "aclaracion": "tickets"};
    el backend las une con `combinar_aclaracion` antes de llamar al agente.

    `data` es la `Atencion` del agente (respuesta, tipo, ruta, clasificación real,
    registro de eventos...). `meta` agrega la confianza del enrutador, las
    herramientas usadas y el id de la ejecución guardada en `asistente_ejecuciones`.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        pregunta = request.data.get('pregunta') if hasattr(request.data, 'get') else None
        pregunta = pregunta.strip() if isinstance(pregunta, str) else ''
        if not pregunta:
            return _error('PREGUNTA_VACIA', 'Escribe una pregunta para el asistente.',
                          status.HTTP_400_BAD_REQUEST, {'pregunta': ['Este campo no puede estar vacío.']})
        if len(pregunta) > LONGITUD_MAXIMA:
            return _error('PREGUNTA_LARGA', f'La pregunta no puede superar {LONGITUD_MAXIMA} caracteres.',
                          status.HTTP_400_BAD_REQUEST)

        # Respuesta a una aclaración. Dos formas:
        # - {"pregunta": <original>, "aclaracion": <tema>}: el usuario eligió el tema.
        # - {"pregunta": <respuesta>, "aclaracion": <tema>, "pregunta_original": <original>}: el usuario
        #   respondió a la pregunta específica de ese tema; el tema sigue fijado.
        datos = request.data if hasattr(request.data, 'get') else {}
        aclaracion = datos.get('aclaracion')
        original = datos.get('pregunta_original')
        tema, texto_incidencia, seguimiento = None, None, False
        if original is not None and aclaracion is None:
            return _error('ACLARACION_INVALIDA', 'Falta el tema de la aclaración.', status.HTTP_400_BAD_REQUEST)
        if aclaracion is not None:
            tema = aclaracion.strip().lower() if isinstance(aclaracion, str) else ''
            if tema not in TEMAS_ACLARACION:
                return _error('ACLARACION_INVALIDA', 'El tema de la aclaración no es válido.',
                              status.HTTP_400_BAD_REQUEST, {'aclaracion': [f"Valores válidos: {', '.join(TEMAS_ACLARACION)}."]})
            if original is not None:
                original = original.strip() if isinstance(original, str) else ''
                if not original or len(original) > LONGITUD_MAXIMA:
                    return _error('PREGUNTA_ORIGINAL_INVALIDA', 'La pregunta original no es válida.',
                                  status.HTTP_400_BAD_REQUEST)
                texto_incidencia, seguimiento = f'{original}. {pregunta}', True
                pregunta = combinar_aclaracion(original, tema, pregunta)
            else:
                texto_incidencia = pregunta
                pregunta = combinar_aclaracion(pregunta, tema)

        inicio = perf_counter()
        ejecucion = EjecucionAgente(usuario=request.user.get_username(), pregunta=pregunta)

        def guardar(**campos: Any) -> EjecucionAgente:
            for campo, valor in campos.items():
                setattr(ejecucion, campo, valor)
            ejecucion.duracion_ms = round((perf_counter() - inicio) * 1000)
            ejecucion.save()
            return ejecucion

        try:
            cliente = crear_cliente()
        except AsistenteNoConfigurado:
            logger.error('Asistente: falta GEMINI_API_KEY en agentes/.env')
            guardar(estado=EjecucionAgente.Estado.SIN_CONFIGURAR, error='AsistenteNoConfigurado')
            return _error('ASISTENTE_NO_CONFIGURADO', 'El asistente no está configurado en el servidor.',
                          status.HTTP_503_SERVICE_UNAVAILABLE)

        traza = Traza(activa=False)
        # Misma comprobación que /api/v1/logs/: sin ADMIN no se registra consultar_logs.
        incluir_logs = puede_consultar_logs(request.user)
        repositorio = RepositorioRegistrado(RepositorioDjango(request.user))
        asistente = AsistenteConsultas(cliente, repositorio, traza, crear_clasificador(),
                                       incluir_logs=incluir_logs)

        try:
            atencion = asistente.responder(pregunta, tema=tema, texto_incidencia=texto_incidencia,
                                           seguimiento=seguimiento)
        except _errores_modelo() as exc:
            # Solo el tipo y el código HTTP: el texto podría incluir datos de la petición.
            codigo_http = getattr(exc, 'code', None)
            descripcion = f'{type(exc).__name__} {codigo_http or ""}'.strip()
            logger.warning('Asistente: el modelo no respondió (%s)', descripcion)
            traza.evento('error_modelo', tipo=type(exc).__name__, codigo=codigo_http)
            ruta = next((e for e in traza.eventos if e['evento'] == 'ruta'), {})
            guardar(estado=EjecucionAgente.Estado.ERROR_MODELO, error=descripcion, eventos=traza.eventos,
                    modelos=_modelos(cliente), ruta=ruta.get('tipo', ''), confianza=ruta.get('confianza'),
                    llamadas=cliente.uso.llamadas, costo_total=cliente.uso.costo_usd)
            extra = {'meta': {'ejecucion_id': ejecucion.pk}}
            if codigo_http == 429:
                return _error('CUOTA_AGOTADA',
                              'Se agotó la cuota gratuita del modelo de Gemini. Espera unos minutos '
                              'o cambia MODELO en agentes/.env.',
                              status.HTTP_502_BAD_GATEWAY, **extra)
            return _error('MODELO_NO_DISPONIBLE',
                          'El asistente no pudo responder en este momento. Inténtalo de nuevo en unos minutos.',
                          status.HTTP_502_BAD_GATEWAY, **extra)

        # Traza y ruta salen del registro de ejecución, filtrados por rol (no del texto del modelo).
        traza_respuesta = construir_traza(atencion.registro, es_admin=incluir_logs)
        ruta_ejecucion = calcular_ruta(traza_respuesta)
        herramientas = [p['herramienta'] for p in traza_respuesta if p['tipo'] == 'herramienta']
        guardar(ruta=atencion.ruta, tipo=atencion.tipo, confianza=atencion.confianza,
                clasificacion=atencion.clasificacion, respuesta=atencion.respuesta, completa=atencion.completa,
                aclaracion=atencion.aclaracion, llamadas=atencion.llamadas, costo_total=atencion.costo_total,
                modelos=_modelos(cliente), eventos=atencion.registro)

        return Response({
            'success': True,
            'data': asdict(atencion),
            'meta': {
                'confianza': atencion.confianza,
                'herramientas': list(dict.fromkeys(herramientas)),
                'ejecucion_id': ejecucion.pk,
                'duracion_ms': ejecucion.duracion_ms,
            },
            'ruta': ruta_ejecucion,
            'traza': traza_respuesta,
        }, status=status.HTTP_200_OK)


class HerramientasAsistenteView(APIView):
    """GET: nombres de las herramientas que el asistente registra para el usuario actual.

    Se calculan con el mismo `crear_registro` y la misma regla de rol que la consulta,
    así la vista solo muestra `consultar_logs` a los administradores.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        registro = crear_registro(RepositorioDjango(request.user), ClasificadorDjango(),
                                  incluir_logs=puede_consultar_logs(request.user))
        return Response({'success': True, 'data': registro.nombres()})


def _resumen(ejecucion: EjecucionAgente) -> dict:
    return {
        'id': ejecucion.pk, 'fecha': ejecucion.fecha.isoformat(), 'usuario': ejecucion.usuario,
        'pregunta': ejecucion.pregunta, 'estado': ejecucion.estado, 'ruta': ejecucion.ruta,
        'tipo': ejecucion.tipo, 'confianza': ejecucion.confianza, 'clasificacion': ejecucion.clasificacion,
        'completa': ejecucion.completa, 'aclaracion': ejecucion.aclaracion, 'llamadas': ejecucion.llamadas,
        'costo_total': ejecucion.costo_total, 'duracion_ms': ejecucion.duracion_ms, 'error': ejecucion.error,
    }


class EjecucionesAsistenteView(APIView):
    """GET: últimas ejecuciones (las propias; un ADMIN ve todas). Filtros: ruta, estado, limite."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        consulta = EjecucionAgente.objects.all()
        if not _es_admin(request.user):
            consulta = consulta.filter(usuario=request.user.get_username())
        for campo in ('ruta', 'estado'):
            if request.query_params.get(campo):
                consulta = consulta.filter(**{campo: request.query_params[campo]})
        try:
            limite = max(1, min(int(request.query_params.get('limite', 50)), MAXIMO_LISTADO))
        except ValueError:
            limite = 50
        return Response({'success': True, 'data': [_resumen(e) for e in consulta[:limite]]})


class DetalleEjecucionAsistenteView(APIView):
    """GET: una ejecución completa, con la respuesta y todos sus eventos."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk: int):
        consulta = EjecucionAgente.objects.all()
        if not _es_admin(request.user):
            consulta = consulta.filter(usuario=request.user.get_username())
        ejecucion = get_object_or_404(consulta, pk=pk)
        return Response({'success': True, 'data': {
            **_resumen(ejecucion), 'respuesta': ejecucion.respuesta, 'modelos': ejecucion.modelos,
            'eventos': ejecucion.eventos,
        }})
