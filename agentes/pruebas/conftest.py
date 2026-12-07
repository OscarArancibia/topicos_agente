"""Pone la carpeta `topicos/` en sys.path para que las pruebas importen `agentes.comun`."""

import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))
