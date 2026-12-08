"""Las cuatro herramientas del asistente de consultas (patrón tool use).

Cada herramienta tiene dos caras: el contrato que lee el modelo (nombre,
descripción y esquema JSON, en `crear_registro`) y una función de adaptación
que convierte los argumentos del modelo (texto) a tipos reales antes de llamar
al `RepositorioIncidentes`. Los errores vuelven como texto (marcados como error)
para que el modelo los lea.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable

from agentes.comun.herramientas import Herramienta, RegistroHerramientas
from agentes.asistente_consultas.procedimientos import PROCEDIMIENTOS, procedimiento_de
from agentes.comun.repositorio import ClasificadorIncidencias, RepositorioIncidentes

ESTADOS = ["PENDIENTE_DIAGNOSTICO", "DIAGNOSTICADO", "EN_PROCESO", "RESUELTO"]
SEVERIDADES = ["INFO", "WARNING", "ERROR", "CRITICAL"]
CATEGORIAS = list(PROCEDIMIENTOS)
LIMITE_MAXIMO = 100  # tope de filas por consulta, aunque el modelo pida más
TEXTO_MINIMO, TEXTO_MAXIMO = 3, 1000  # límites del texto que se envía al clasificador


def validar_texto_incidencia(valor: Any) -> str:
    """Texto apto para el clasificador: sin espacios sobrantes y dentro de los límites."""
    texto = " ".join(str(valor or "").split())
    if len(texto) < TEXTO_MINIMO:
        raise ErrorArgumento("Falta 'texto': la descripción de la incidencia que se va a clasificar.")
    if len(texto) > TEXTO_MAXIMO:
        raise ErrorArgumento(f"'texto' no puede superar {TEXTO_MAXIMO} caracteres.")
    return texto


class ErrorArgumento(ValueError):
    """Un argumento del modelo no se pudo convertir; el mensaje explica el formato esperado.

    No hace falta atraparlo aquí: `RegistroHerramientas.ejecutar` lo convierte en
    texto con `es_error=True`, y `resolver` lo envía a Gemini con la clave "error".
    """


# ---------------------------------------------------------------------- #
# Conversión de argumentos: texto del modelo -> tipos reales
# ---------------------------------------------------------------------- #
def _texto(valor: Any) -> str | None:
    """Texto sin espacios sobrantes, o None si viene vacío."""
    if valor is None:
        return None
    texto = str(valor).strip()
    return texto or None


def _fecha(valor: Any, nombre: str) -> date | None:
    """Convierte 'AAAA-MM-DD' (o una fecha y hora ISO) en `date`."""
    texto = _texto(valor)
    if texto is None:
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(texto).date()
    except ValueError:
        raise ErrorArgumento(
            f"La fecha '{texto}' en '{nombre}' no es válida. "
            "Usa el formato AAAA-MM-DD, por ejemplo 2026-12-01."
        ) from None


def _fecha_hora(valor: Any, nombre: str) -> datetime | None:
    """Convierte 'AAAA-MM-DD' o 'AAAA-MM-DDTHH:MM[:SS]' en `datetime`."""
    texto = _texto(valor)
    if texto is None:
        return None
    try:
        return datetime.fromisoformat(texto)
    except ValueError:
        raise ErrorArgumento(
            f"La fecha y hora '{texto}' en '{nombre}' no es válida. "
            "Usa el formato AAAA-MM-DD o AAAA-MM-DDTHH:MM, por ejemplo 2026-12-01T14:30."
        ) from None


def _entero(valor: Any, nombre: str, por_defecto: int) -> int:
    """Convierte a `int` dentro de 1..LIMITE_MAXIMO; usa `por_defecto` si no viene."""
    if valor is None or _texto(valor) is None:
        return por_defecto
    try:
        numero = int(float(valor))
    except (TypeError, ValueError):
        raise ErrorArgumento(f"'{nombre}' debe ser un número entero; llegó '{valor}'.") from None
    return max(1, min(numero, LIMITE_MAXIMO))


def _opcion(valor: Any, nombre: str, validos: list[str]) -> str | None:
    """Pasa a mayúsculas y comprueba que el valor esté en `validos`."""
    texto = _texto(valor)
    if texto is None:
        return None
    texto = texto.upper().replace(" ", "_")
    if texto not in validos:
        raise ErrorArgumento(f"'{nombre}' no admite '{valor}'. Valores válidos: {', '.join(validos)}.")
    return texto


# ---------------------------------------------------------------------- #
# Contratos: lo que lee el modelo
# ---------------------------------------------------------------------- #
def crear_registro(
    repositorio: RepositorioIncidentes,
    clasificador: ClasificadorIncidencias | None = None,
    incluir_logs: bool = True,
) -> RegistroHerramientas:
    """Arma el catálogo de herramientas sobre un repositorio (real o de prueba).

    Si se pasa el clasificador del primer parcial, se agrega `clasificar_incidencia`.
    `procedimiento_recomendado` siempre está: lee el manual de procedimientos.
    Con `incluir_logs=False` no se registra `consultar_logs` (usuarios sin rol ADMIN):
    el modelo no la ve y, si la pide igual, el registro responde con un error controlado.
    """

    def contar_tickets(
        estado: Any = None, ubicacion: Any = None, desde: Any = None, hasta: Any = None
    ) -> dict:
        """Adapta los argumentos y cuenta tickets en el repositorio."""
        filtros = {
            "estado": _opcion(estado, "estado", ESTADOS),
            "ubicacion": _texto(ubicacion),
            "desde": _fecha(desde, "desde"),
            "hasta": _fecha(hasta, "hasta"),
        }
        cantidad = repositorio.contar_tickets(**filtros)
        return {"cantidad": cantidad, "filtros": {k: v for k, v in filtros.items() if v is not None}}

    def listar_dispositivos(ubicacion: Any = None, tipo: Any = None, limite: Any = None) -> list[dict]:
        """Adapta los argumentos y lista dispositivos del repositorio."""
        return repositorio.listar_dispositivos(
            ubicacion=_texto(ubicacion),
            tipo=_texto(tipo),
            limite=_entero(limite, "limite", 20),
        )

    def tickets_de_dispositivo(nombre_dispositivo: Any = None, limite: Any = None) -> list[dict] | str:
        """Adapta los argumentos y busca los tickets de un dispositivo."""
        nombre = _texto(nombre_dispositivo)
        if nombre is None:
            raise ErrorArgumento("Falta 'nombre_dispositivo', por ejemplo 'SW-CORE-01'.")
        tickets = repositorio.tickets_de_dispositivo(nombre, limite=_entero(limite, "limite", 10))
        return tickets or f"No hay tickets para el dispositivo '{nombre}' (o el dispositivo no existe)."

    def consultar_logs(
        ruta: Any = None,
        severidad: Any = None,
        desde: Any = None,
        hasta: Any = None,
        limite: Any = None,
    ) -> list[dict]:
        """Adapta los argumentos y consulta los logs de auditoría."""
        return repositorio.consultar_logs(
            ruta=_texto(ruta),
            severidad=_opcion(severidad, "severidad", SEVERIDADES),
            desde=_fecha_hora(desde, "desde"),
            hasta=_fecha_hora(hasta, "hasta"),
            limite=_entero(limite, "limite", 50),
        )

    def procedimiento_recomendado(categoria: Any = None) -> dict:
        """Busca el procedimiento documentado de una categoría."""
        valor = _opcion(categoria, "categoria", CATEGORIAS)
        if valor is None:
            raise ErrorArgumento(f"Falta 'categoria'. Valores válidos: {', '.join(CATEGORIAS)}.")
        return {"categoria": valor, **procedimiento_de(valor)}

    texto_limite = {
        "type": "integer",
        "description": f"Máximo de filas a devolver (1 a {LIMITE_MAXIMO}). Opcional.",
    }
    herramientas = [
            Herramienta(
                nombre="contar_tickets",
                descripcion=(
                    "Cuenta los tickets (incidentes de red) por estado, ubicación del equipo "
                    "y rango de fechas de creación. Úsala para preguntas de cantidad "
                    "(«¿cuántos tickets pendientes hay en Lima?»). Todos los filtros son "
                    "opcionales; sin filtros cuenta todos. Devuelve la cantidad y los filtros usados."
                ),
                funcion=contar_tickets,
                parametros={
                    "estado": {
                        "type": "string",
                        "enum": ESTADOS,
                        "description": "Estado del ticket.",
                    },
                    "ubicacion": {
                        "type": "string",
                        "description": "Ubicación del dispositivo afectado, por ejemplo 'Lima'.",
                    },
                    "desde": {
                        "type": "string",
                        "description": "Fecha inicial inclusiva, formato AAAA-MM-DD.",
                    },
                    "hasta": {
                        "type": "string",
                        "description": "Fecha final inclusiva, formato AAAA-MM-DD.",
                    },
                },
                requeridos=[],
            ),
            Herramienta(
                nombre="listar_dispositivos",
                descripcion=(
                    "Lista dispositivos de red (id, nombre, tipo y ubicación), filtrando por "
                    "ubicación o tipo. Úsala para preguntas de inventario («¿qué switches hay "
                    "en Arequipa?») o para encontrar el nombre exacto de un equipo."
                ),
                funcion=listar_dispositivos,
                parametros={
                    "ubicacion": {
                        "type": "string",
                        "description": "Ubicación del dispositivo, por ejemplo 'Lima'.",
                    },
                    "tipo": {
                        "type": "string",
                        "description": "Tipo de dispositivo, por ejemplo 'Router' o 'Switch'.",
                    },
                    "limite": texto_limite,
                },
                requeridos=[],
            ),
            Herramienta(
                nombre="tickets_de_dispositivo",
                descripcion=(
                    "Devuelve los tickets más recientes de un dispositivo por su nombre exacto "
                    "(id, título, estado, prioridad, categoría, técnico asignado y fecha). "
                    "Úsala para el historial de incidentes de un equipo concreto. Si no conoces "
                    "el nombre exacto, búscalo antes con listar_dispositivos."
                ),
                funcion=tickets_de_dispositivo,
                parametros={
                    "nombre_dispositivo": {
                        "type": "string",
                        "description": "Nombre exacto del dispositivo, por ejemplo 'SW-CORE-01'.",
                    },
                    "limite": texto_limite,
                },
                requeridos=["nombre_dispositivo"],
            ),
            Herramienta(
                nombre="consultar_logs",
                descripcion=(
                    "Consulta los registros de auditoría del sistema (fecha, usuario, método, "
                    "ruta, código HTTP, duración, severidad y mensaje), del más reciente al más "
                    "antiguo. Úsala para preguntas sobre accesos, errores o peticiones a una "
                    "ruta («¿qué errores hubo ayer en /api/v1/tickets?»)."
                ),
                funcion=consultar_logs,
                parametros={
                    "ruta": {
                        "type": "string",
                        "description": "Ruta HTTP, por ejemplo '/api/v1/tickets'.",
                    },
                    "severidad": {
                        "type": "string",
                        "enum": SEVERIDADES,
                        "description": "Severidad del registro.",
                    },
                    "desde": {
                        "type": "string",
                        "description": "Inicio, formato AAAA-MM-DD o AAAA-MM-DDTHH:MM.",
                    },
                    "hasta": {
                        "type": "string",
                        "description": "Fin, formato AAAA-MM-DD o AAAA-MM-DDTHH:MM.",
                    },
                    "limite": texto_limite,
                },
                requeridos=[],
            ),
            Herramienta(
                nombre="procedimiento_recomendado",
                descripcion=(
                    "Devuelve el procedimiento documentado del manual de la mesa de ayuda para una "
                    "categoría de incidencia (sección, pasos, cuándo escalar y prioridad sugerida). "
                    "Úsala después de clasificar una incidencia para recomendar qué hacer."
                ),
                funcion=procedimiento_recomendado,
                parametros={
                    "categoria": {
                        "type": "string",
                        "enum": CATEGORIAS,
                        "description": "Categoría devuelta por el clasificador.",
                    },
                },
                requeridos=["categoria"],
            ),
    ]

    if not incluir_logs:
        herramientas = [h for h in herramientas if h.nombre != "consultar_logs"]

    if clasificador is not None:
        def clasificar_incidencia(texto: Any = None) -> dict:
            """Valida el texto y lo clasifica con el modelo del primer parcial."""
            return clasificador.clasificar_incidencia(validar_texto_incidencia(texto))

        herramientas.append(
            Herramienta(
                nombre="clasificar_incidencia",
                descripcion=(
                    "Clasifica la descripción de una incidencia de red con el modelo entrenado de la "
                    "aplicación (regresión logística / Naive Bayes sobre TF-IDF). Devuelve la categoría, "
                    "su probabilidad y la relevancia del texto (si el modelo reconoce términos de redes)."
                ),
                funcion=clasificar_incidencia,
                parametros={
                    "texto": {
                        "type": "string",
                        "description": "Descripción del síntoma tal como la escribió el usuario.",
                    },
                },
                requeridos=["texto"],
            )
        )

    return RegistroHerramientas(herramientas)
