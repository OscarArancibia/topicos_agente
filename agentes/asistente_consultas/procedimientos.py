"""Manual de procedimientos de la mesa de ayuda, uno por categoría del clasificador.

Es la fuente documentada que cita el agente al recomendar qué hacer con una
incidencia: la recomendación sale de aquí (verificable), no de lo que el modelo
de lenguaje "sepa" de redes. Las claves coinciden con las clases del modelo
entrenado en el primer parcial (artifacts/pipeline.joblib).
"""

from __future__ import annotations

PROCEDIMIENTOS: dict[str, dict] = {
    "CONGESTION_WIFI": {
        "seccion": "PR-01 · Congestión de la red inalámbrica",
        "pasos": [
            "Comprobar cuántos clientes están conectados al access point afectado.",
            "Verificar el uso del canal y cambiar a un canal menos saturado (preferir 5 GHz).",
            "Revisar si hay descargas o transmisiones que consuman el ancho de banda.",
            "Si el problema es recurrente en horas punta, evaluar un access point adicional.",
        ],
        "escalar_si": "Más de un access point muestra saturación o el problema persiste tras cambiar de canal.",
        "prioridad_sugerida": "Media",
    },
    "FALLO_DHCP": {
        "seccion": "PR-02 · Fallo de asignación de direcciones (DHCP)",
        "pasos": [
            "Confirmar si el equipo recibió una dirección 169.254.x.x (APIPA) o ninguna.",
            "Verificar que el servicio DHCP esté activo en el servidor o router responsable.",
            "Revisar si el ámbito (pool) de direcciones está agotado y liberar concesiones vencidas.",
            "Comprobar la VLAN del puerto y, si aplica, el relay (ip helper-address).",
        ],
        "escalar_si": "Varios equipos de la misma VLAN no obtienen dirección o el servidor DHCP no responde.",
        "prioridad_sugerida": "Alta",
    },
    "FUNCIONAMIENTO_NORMAL": {
        "seccion": "PR-03 · Verificación de funcionamiento normal",
        "pasos": [
            "Confirmar con el usuario si el síntoma sigue presente o fue puntual.",
            "Registrar la observación en el ticket y cerrar si no hay afectación.",
        ],
        "escalar_si": "El usuario describe un síntoma concreto que el texto no reflejaba.",
        "prioridad_sugerida": "Baja",
    },
    "LATENCIA_ALTA": {
        "seccion": "PR-04 · Latencia alta",
        "pasos": [
            "Medir la latencia con ping y traceroute hacia la puerta de enlace y hacia Internet.",
            "Identificar en qué salto aumenta el tiempo de respuesta.",
            "Revisar la utilización de los enlaces troncales y del enlace de salida.",
            "Comprobar errores o duplex incorrecto en las interfaces del switch.",
        ],
        "escalar_si": "La latencia aparece en el enlace del proveedor o afecta a toda la sede.",
        "prioridad_sugerida": "Media",
    },
    "RIESGO_SEGURIDAD_DNS": {
        "seccion": "PR-05 · Riesgo de seguridad o anomalía de DNS",
        "pasos": [
            "Aislar el equipo afectado de la red si hay redirecciones sospechosas.",
            "Verificar qué servidores DNS usa el equipo y compararlos con los autorizados.",
            "Revisar los registros del servidor DNS y del firewall en busca de consultas anómalas.",
            "Notificar al responsable de seguridad antes de restablecer el servicio.",
        ],
        "escalar_si": "Siempre: notificar al responsable de seguridad.",
        "prioridad_sugerida": "Alta",
    },
    "SENAL_DEBIL": {
        "seccion": "PR-06 · Señal inalámbrica débil",
        "pasos": [
            "Medir la intensidad de señal (RSSI) en el punto donde trabaja el usuario.",
            "Comprobar obstáculos físicos o interferencias cercanas al access point.",
            "Ajustar la potencia de transmisión o reubicar el access point.",
            "Evaluar un access point adicional si la zona queda sin cobertura.",
        ],
        "escalar_si": "La zona no tiene cobertura aunque el access point funcione correctamente.",
        "prioridad_sugerida": "Media",
    },
}


def procedimiento_de(categoria: str) -> dict | None:
    """Devuelve el procedimiento de una categoría (o None si no existe)."""
    return PROCEDIMIENTOS.get(categoria.strip().upper()) if categoria else None
