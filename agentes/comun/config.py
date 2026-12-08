"""Configuración compartida por los agentes.

Lee la llave y los modelos desde archivos .env. Orden de prioridad:

1. Variables de entorno ya definidas en la terminal.
2. El .env de la carpeta del agente que se está ejecutando (si se indica).
3. El .env de la carpeta `agentes/`.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

# Carpeta `agentes/` (este archivo está en agentes/comun/config.py).
RAIZ = Path(__file__).resolve().parent.parent

# Modelo Flash con cuota gratuita para ambos usos. Los valores reales se leen de .env.
MODELO_POR_DEFECTO = "gemini-3.7-flash"  # VERIFICAR en AI Studio que tiene cuota gratuita
MODELO_RAPIDO_POR_DEFECTO = "gemini-3.7-flash"  # VERIFICAR en AI Studio que tiene cuota gratuita

# Herramientas que el agente ReAct ejecuta como máximo en un mismo paso (variable MAX_LLAMADAS_POR_PASO).
MAX_LLAMADAS_POR_PASO = 3
_RANGO_LLAMADAS_POR_PASO = (1, 10)

logger = logging.getLogger(__name__)


def leer_max_llamadas_por_paso(valor: str | int | None) -> int:
    """Entero entre 1 y 10; si falta usa MAX_LLAMADAS_POR_PASO y, si es inválido, además avisa en el log."""
    if valor is None or str(valor).strip() == "":
        return MAX_LLAMADAS_POR_PASO
    minimo, maximo = _RANGO_LLAMADAS_POR_PASO
    try:
        numero = int(str(valor).strip())
    except ValueError:
        numero = None
    if numero is None or not minimo <= numero <= maximo:
        logger.warning(
            "MAX_LLAMADAS_POR_PASO=%r no es un entero entre %d y %d; se usa %d.",
            valor, minimo, maximo, MAX_LLAMADAS_POR_PASO,
        )
        return MAX_LLAMADAS_POR_PASO
    return numero


@dataclass(frozen=True)
class Config:
    """Valores que necesita cualquier agente para hablar con Gemini."""

    api_key: str
    modelo: str
    modelo_rapido: str
    pensamientos: bool = False  # PENSAMIENTOS=1 activa include_thoughts
    max_llamadas_por_paso: int = MAX_LLAMADAS_POR_PASO  # herramientas por paso del agente ReAct


def _leer_env(ruta: Path) -> dict[str, str]:
    """Devuelve las variables no vacías de un archivo .env (o {} si no existe)."""
    if not ruta.exists():
        return {}
    return {clave: valor for clave, valor in dotenv_values(ruta).items() if valor}


def cargar_config(carpeta_proyecto: str | Path | None = None) -> Config:
    """Combina los .env y las variables de entorno en un objeto Config.

    Termina el programa con un mensaje claro si no encuentra la llave.
    """
    valores: dict[str, str] = {}
    valores.update(_leer_env(RAIZ / ".env"))
    if carpeta_proyecto is not None:
        valores.update(_leer_env(Path(carpeta_proyecto) / ".env"))
    valores.update({clave: valor for clave, valor in os.environ.items() if valor})

    api_key = valores.get("GEMINI_API_KEY", "")
    if not api_key:
        raise SystemExit(
            "Falta la llave de Gemini.\n"
            f"Crea el archivo {RAIZ / '.env'} y agrega la línea:\n"
            "    GEMINI_API_KEY=tu_llave\n"
            "Puedes obtener una llave en Google AI Studio (https://aistudio.google.com/apikey)."
        )

    return Config(
        api_key=api_key,
        modelo=valores.get("MODELO", MODELO_POR_DEFECTO),
        modelo_rapido=valores.get("MODELO_RAPIDO", MODELO_RAPIDO_POR_DEFECTO),
        pensamientos=valores.get("PENSAMIENTOS", "0").strip() == "1",
        max_llamadas_por_paso=leer_max_llamadas_por_paso(valores.get("MAX_LLAMADAS_POR_PASO")),
    )
