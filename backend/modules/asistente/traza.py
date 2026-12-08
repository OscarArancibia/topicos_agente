"""Traza por pregunta y ruta de ejecución: cómo llegó el asistente a su respuesta.

Sale solo del registro de ejecución que escribe el código (`Atencion.registro`):
- El evento `ruta` del enrutador: tema, confianza, motivo y umbral (primer paso de la traza).
- Los eventos `paso_herramienta` que escriben el agente ReAct y el especialista: herramienta,
  argumentos ya validados, estado ok/error/omitida y resumen del resultado (máx. 200 caracteres).

Nunca se lee el texto de la respuesta del modelo. Las herramientas reservadas a ADMIN
(`consultar_logs`) se quitan de la traza de cualquier otro usuario, con sus argumentos.

La ruta (aclaracion, tool_use, react, sin_herramientas) no la decide el enrutador: se calcula
después, con lo que el agente ejecutó de verdad (`calcular_ruta`).
"""
from __future__ import annotations

from typing import Any

from agentes.comun.herramientas import recortar

HERRAMIENTAS_SOLO_ADMIN = frozenset({'consultar_logs'})
ESTADOS_PASO = ('ok', 'error', 'omitida')
UMBRAL_POR_DEFECTO = 0.6  # el del Enrutador; se usa solo si el evento no trae su umbral

RUTAS = ('aclaracion', 'tool_use', 'react', 'sin_herramientas')


def _paso_router(evento: dict) -> dict:
    tema, confianza = evento.get('tipo'), evento.get('confianza')
    umbral = evento.get('umbral', UMBRAL_POR_DEFECTO)
    texto_confianza = f'{confianza:.2f}' if isinstance(confianza, (int, float)) else '—'
    elegido = bool(evento.get('elegido_por_usuario'))
    resumen = (f'Tema {tema} elegido por el usuario (no se llamó al router)' if elegido
               else f'Tema {tema} · confianza {texto_confianza} (umbral {umbral})')
    return {
        'numero': 1, 'tipo': 'router', 'herramienta': None, 'argumentos': {}, 'estado': 'ok',
        'resumen': recortar(resumen), 'tema': tema, 'confianza': confianza,
        'motivo': recortar(evento.get('motivo') or ''), 'umbral': umbral, 'elegido_por_usuario': elegido,
    }


def construir_traza(eventos: list[dict], *, es_admin: bool) -> list[dict[str, Any]]:
    """Lista ordenada de pasos reales: primero el router, luego cada llamada a herramienta."""
    traza: list[dict[str, Any]] = []
    ruta = next((e for e in eventos if e.get('evento') == 'ruta'), None)
    if ruta is not None:
        traza.append(_paso_router(ruta))
    for evento in eventos:
        if evento.get('evento') != 'paso_herramienta' or evento.get('estado') not in ESTADOS_PASO:
            continue
        if not es_admin and evento.get('herramienta') in HERRAMIENTAS_SOLO_ADMIN:
            continue
        omitida = evento['estado'] == 'omitida'
        traza.append({
            'numero': len(traza) + 1,
            'tipo': 'omitida' if omitida else 'herramienta',
            'herramienta': evento.get('herramienta'),
            'argumentos': evento.get('argumentos') or {},
            'estado': evento['estado'],
            'resumen': None if omitida else recortar(evento.get('resumen') or ''),
            'turno': evento.get('turno'),
        })
    return traza


def calcular_ruta(traza: list[dict]) -> str:
    """Ruta según lo ejecutado (no según el texto de la respuesta).

    - aclaracion: el router quedó bajo el umbral y no se ejecutó ninguna herramienta.
    - sin_herramientas: el modelo respondió sin consultar datos.
    - tool_use: se ejecutó exactamente una llamada a herramienta.
    - react: se ejecutaron dos o más llamadas, en uno o varios pasos.

    Cuenta como ejecutada toda llamada que llegó a correr (estado ok o error); las omitidas por
    el tope por paso no cuentan. Se calcula sobre la traza ya filtrada por rol.
    """
    router = next((p for p in traza if p['tipo'] == 'router'), None)
    ejecutadas = sum(1 for p in traza if p['tipo'] == 'herramienta')
    if ejecutadas == 0:
        if router is not None and isinstance(router.get('confianza'), (int, float)) \
                and router['confianza'] < (router.get('umbral') or UMBRAL_POR_DEFECTO):
            return 'aclaracion'
        return 'sin_herramientas'
    return 'tool_use' if ejecutadas == 1 else 'react'
