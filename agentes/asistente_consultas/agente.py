"""El asistente de la mesa de ayuda: enrutar -> (clasificar -> decidir) -> investigar.

Patrones que intervienen (ver agentes/README.md):

- Router y especialistas: el enrutador elige la ruta según la intención. Las
  incidencias van al especialista técnico; las consultas de datos, al agente de
  consultas; lo ajeno a la mesa de ayuda recibe una respuesta fija.
- Tool use: el especialista ejecuta el clasificador del primer parcial
  (`clasificar_incidencia`) y lee el manual (`procedimiento_recomendado`).
- Decisión estructurada: tras el clasificador, una llamada decide si pedir
  información o responder, y esa decisión y la categoría entran a la llamada
  que redacta la recomendación.
- ReAct: tanto el especialista como el agente de consultas alternan
  decisión -> herramienta -> observación con un tope de pasos.

Todo queda en `Traza.eventos` (ruta, decisiones, herramientas con argumentos y
resultados, errores) y se devuelve en `Atencion.registro` para reproducir la demo.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, Field

from agentes.asistente_consultas.react import SISTEMA as SISTEMA_CONSULTAS, AgenteReAct
from agentes.asistente_consultas.router import Enrutador, Ruta
from agentes.asistente_consultas.tool_use import (
    ErrorArgumento,
    crear_registro,
    resumir_clasificacion,
    validar_texto_incidencia,
)
from agentes.comun.herramientas import recortar
from agentes.comun.repositorio import ClasificadorIncidencias, RepositorioIncidentes, ServicioNoDisponible
from agentes.comun.traza import Traza

INDICACION_ACLARAR = (
    "No pude identificar de qué trata tu pregunta. ¿Podrías precisar si quieres **reportar una "
    "incidencia** (describe el síntoma de la red), consultar **tickets** (incidentes reportados, su "
    "estado o prioridad), **equipos** (dispositivos de red y su historial) o **accesos** (registros "
    "de auditoría del sistema)?"
)

RESPUESTA_FUERA_DE_ALCANCE = (
    "Esa solicitud está fuera de lo que puedo atender. Soy el asistente de la mesa de ayuda de "
    "redes: puedo **clasificar una incidencia** que describas y recomendar el procedimiento, o "
    "**consultar** tickets, equipos y registros de auditoría. Solo leo datos: no creo, modifico "
    "ni borro nada."
)

RESPUESTA_GENERAL = (
    "Hola, soy el asistente de la mesa de ayuda de redes. Puedes:\n\n"
    "- **Describir una incidencia** (por ejemplo «el laboratorio se quedó sin internet») y la "
    "clasifico con el modelo de la aplicación para recomendarte el procedimiento.\n"
    "- **Consultar datos**: tickets por estado o ubicación, inventario de equipos y registros de acceso."
)

RESPUESTA_SERVICIO_NO_DISPONIBLE = (
    "El **servicio de clasificación de incidencias no está disponible** en este momento, así que no "
    "puedo diagnosticar tu reporte con el modelo de la aplicación. No se hizo ninguna recomendación "
    "para no adivinar. Puedes registrar el ticket desde la vista **Tickets** para que un técnico lo "
    "revise, o volver a intentarlo en unos minutos."
)

PEDIR_DETALLES = (
    "Necesito más detalles para clasificar tu incidencia. ¿Qué síntoma observas exactamente "
    "(sin conexión, lentitud, cortes del wifi, no obtiene IP…), en qué equipo o ubicación y desde cuándo?"
)

SISTEMA_DECISION = """Eres el coordinador de la mesa de ayuda de redes. Recibes la descripción de una
incidencia y el resultado del clasificador entrenado de la aplicación. Decide el siguiente paso:

- pedir_informacion: si la relevancia del clasificador es «sin_relacion» o «baja_confianza», o si
  la descripción no dice qué síntoma ocurre. Escribe en pregunta_al_usuario UNA pregunta concreta
  en español que pida lo que falta (síntoma, equipo o ubicación, desde cuándo).
- responder: si la relevancia es «adecuada» y el síntoma está descrito. Deja pregunta_al_usuario vacía.

No inventes datos ni cambies la categoría del clasificador."""

SISTEMA_INCIDENCIA = """Eres el especialista técnico de una mesa de ayuda de redes. Trabaja en español.
Recibes la incidencia del usuario y el resultado REAL del clasificador de la aplicación.
Solo puedes leer datos mediante las herramientas; no puedes crear, cambiar ni borrar nada.

Pasos:
1. Llama a procedimiento_recomendado con la categoría devuelta por el clasificador.
2. Si el usuario menciona un equipo o una ubicación, puedes buscarlo con listar_dispositivos y
   revisar su historial con tickets_de_dispositivo. No es obligatorio.
3. Responde sin usar más herramientas, en Markdown, con estas secciones:
## Respuesta
Empieza con la categoría detectada y su probabilidad. Luego los pasos recomendados como lista
numerada, citando la sección del manual (por ejemplo «PR-02 · Fallo de asignación…»), cuándo
escalar y la prioridad sugerida.
## Datos usados (cada dato con la herramienta de la que salió)
## Limitaciones (supuestos, datos que faltan)

Básate solo en lo observado: no afirmes nada que no venga del clasificador o de una herramienta."""


SIN_ACCESO_LOGS = """

Este usuario no tiene permiso para consultar los registros de auditoría (no hay herramienta para
ello). Si los pide, explica que esa consulta está reservada a administradores y no inventes datos."""


# Pregunta específica de cada tema: se usa cuando el usuario ya eligió el tema pero faltan datos.
# Nunca se repite la aclaración de tema (Incidencia / Tickets / Equipos / Accesos).
PREGUNTAS_TEMA = {
    "incidencia": "¿Qué síntoma ves? Por ejemplo: sin internet, lentitud, no conecta el WiFi. ¿En qué lugar o equipo?",
    "tickets": "¿Buscas tickets por estado, por equipo o por fecha?",
    "equipos": "¿De qué ubicación o tipo de equipo?",
    "accesos": "¿De qué usuario o en qué rango de fechas?",
}
TEMAS_ELEGIBLES = tuple(PREGUNTAS_TEMA)
MOTIVO_TEMA_ELEGIDO = "elegido por el usuario"

# Panorama general por tema, para responder algo útil aunque la pregunta no traiga filtros.
PANORAMA_TEMA = {
    "tickets": "da el total de tickets y el desglose por estado (contar_tickets sin filtros y con cada estado)",
    "equipos": "lista los dispositivos registrados y resume cuántos hay por ubicación y por tipo (listar_dispositivos)",
    "accesos": "resume los registros de auditoría más recientes con severidad ERROR o CRITICAL (consultar_logs)",
}


def _indicacion_tema(tema: str) -> str:
    return f"""

El usuario ya eligió el tema «{tema}»: no le pidas que elija un tema. Si la pregunta no trae filtros
o datos suficientes, {PANORAMA_TEMA[tema]}. Si aun así no puedes dar ninguna respuesta útil,
responde exactamente con esta pregunta y nada más: {PREGUNTAS_TEMA[tema]}"""


class Decision(BaseModel):
    """Lo que decide el coordinador tras ver el resultado del clasificador."""

    accion: Literal["pedir_informacion", "responder"] = Field(
        description="pedir_informacion si falta información o el texto no es una incidencia clara; si no, responder."
    )
    motivo: str = Field(description="Por qué se tomó la decisión, en pocas palabras.")
    pregunta_al_usuario: str = Field(
        description="Pregunta concreta para el usuario si accion es pedir_informacion; vacía si no."
    )


def _es_pregunta_tema(respuesta: str, tema: str) -> bool:
    """El agente respondió solo con la pregunta específica del tema (no pudo dar un panorama)."""
    limpia = respuesta.strip().strip("«»\"'").strip()
    return limpia == PREGUNTAS_TEMA[tema]


@dataclass
class Atencion:
    """Resultado de atender una pregunta: tipo, respuesta, si pidió aclaración y cuánto costó."""

    pregunta: str
    tipo: str
    respuesta: str
    completa: bool
    aclaracion: bool  # True si se pidió precisar (confianza baja o falta información)
    llamadas: int
    costo_total: float
    # aclaracion | aclaracion_tema | consulta | incidencia | fuera_de_alcance | general | servicio_no_disponible
    # (aclaracion_tema: pregunta específica del tema elegido, sin botones de tema)
    ruta: str = "consulta"
    confianza: float | None = None  # confianza del enrutador
    clasificacion: dict | None = None  # resultado real del clasificador (ruta incidencia)
    registro: list[dict] = field(default_factory=list)  # eventos para reproducir la ejecución
    llamadas_omitidas: int = 0  # llamadas a herramientas descartadas por MAX_LLAMADAS_POR_PASO


class AsistenteConsultas:
    """Coordina el enrutador, el clasificador y los agentes ReAct para responder cada pregunta."""

    def __init__(
        self,
        cliente: Any,
        repositorio: RepositorioIncidentes,
        traza: Traza,
        clasificador: ClasificadorIncidencias | None = None,
        incluir_logs: bool = True,
    ) -> None:
        """Arma el enrutador, el registro de herramientas y los dos agentes ReAct sobre un mismo cliente.

        `incluir_logs=False` deja fuera `consultar_logs` (usuarios sin rol ADMIN).
        """
        self.cliente = cliente
        self.traza = traza
        self.clasificador = clasificador
        self.enrutador = Enrutador(cliente, traza=traza)
        self.registro = crear_registro(repositorio, clasificador, incluir_logs=incluir_logs)
        self.sistema_consultas = SISTEMA_CONSULTAS if incluir_logs else SISTEMA_CONSULTAS + SIN_ACCESO_LOGS
        self.agente = AgenteReAct(cliente, self.registro, traza, sistema=self.sistema_consultas)
        self.especialista = AgenteReAct(cliente, self.registro, traza, max_pasos=6, sistema=SISTEMA_INCIDENCIA)

    def responder(
        self,
        pregunta: str,
        tema: str | None = None,
        texto_incidencia: str | None = None,
        seguimiento: bool = False,
    ) -> Atencion:
        """Enruta la pregunta y la atiende con el flujo que corresponde a su intención.

        Con `tema` (elegido por el usuario en una aclaración) no se llama al enrutador: el tema
        manda, con confianza 1.0, y nunca se vuelve a pedir la aclaración de tema. Si faltan datos
        se hace la pregunta específica del tema (PREGUNTAS_TEMA). `texto_incidencia` es lo que se
        clasifica en una incidencia (la pregunta original, sin el texto de la aclaración) y
        `seguimiento` indica que el usuario ya respondió a esa pregunta específica.
        """
        if tema is not None and tema not in TEMAS_ELEGIBLES:
            raise ValueError(f"Tema no elegible: {tema!r}")
        uso = self.cliente.uso  # contador compartido: sirve para medir esta atención
        llamadas_antes, costo_antes = uso.llamadas, uso.costo_usd
        eventos_antes = len(self.traza.eventos)

        def atencion(**datos: Any) -> Atencion:
            return Atencion(
                pregunta=pregunta,
                llamadas=uso.llamadas - llamadas_antes,
                costo_total=uso.costo_usd - costo_antes,
                registro=self.traza.eventos[eventos_antes:],
                **datos,
            )

        # 1. Enrutar: una llamada barata con el modelo rápido.
        self.traza.seccion("Clasificación")
        self.traza.evento("pregunta", texto=pregunta)
        if tema is not None:
            # El tema elegido por el usuario manda: no se gasta otra llamada en el enrutador.
            ruta = Ruta(tipo=tema, confianza=1.0, motivo=MOTIVO_TEMA_ELEGIDO)
            self.traza.nota("🧭 Ruta:", f"{tema} (elegido por el usuario)")
        else:
            ruta = self.enrutador.clasificar(pregunta)
        self.traza.evento(
            "ruta", tipo=ruta.tipo, confianza=ruta.confianza, motivo=ruta.motivo, umbral=self.enrutador.umbral,
            elegido_por_usuario=tema is not None,
        )
        base = {"tipo": ruta.tipo, "confianza": ruta.confianza}

        # 2. Con poca confianza no se adivina ni se consultan datos (nunca con un tema elegido).
        if tema is None and not self.enrutador.es_confiable(ruta):
            self.traza.nota(
                "Derivación:",
                f"confianza {ruta.confianza:.2f} bajo el umbral {self.enrutador.umbral} -> se pide aclaración",
                estilo="red",
            )
            self.traza.respuesta(INDICACION_ACLARAR, titulo="Aclaración")
            return atencion(respuesta=INDICACION_ACLARAR, completa=False, aclaracion=True, ruta="aclaracion", **base)

        # 3. Rutas sin herramientas: fuera de alcance y saludos.
        if ruta.tipo == "fuera_de_alcance":
            self.traza.respuesta(RESPUESTA_FUERA_DE_ALCANCE, titulo="Fuera de alcance")
            return atencion(respuesta=RESPUESTA_FUERA_DE_ALCANCE, completa=True, aclaracion=False,
                            ruta="fuera_de_alcance", **base)
        if ruta.tipo == "general":
            self.traza.respuesta(RESPUESTA_GENERAL, titulo="Presentación")
            return atencion(respuesta=RESPUESTA_GENERAL, completa=True, aclaracion=False, ruta="general", **base)

        # 4. Incidencias: especialista con el clasificador del primer parcial.
        if ruta.tipo == "incidencia":
            return self._atender_incidencia(pregunta, atencion, base, texto_incidencia or pregunta,
                                            tema_elegido=tema is not None, seguimiento=seguimiento)

        # 5. Consultas de datos: agente ReAct con las herramientas de solo lectura.
        agente = self.agente
        if tema is not None:
            # Con el tema fijado, el agente da un panorama general en vez de pedir otra aclaración.
            agente = AgenteReAct(self.cliente, self.registro, self.traza, max_pasos=self.agente.max_pasos,
                                 sistema=self.sistema_consultas + _indicacion_tema(tema),
                                 max_llamadas_por_paso=self.agente.max_llamadas_por_paso)
        resultado = agente.investigar(pregunta)
        self.traza.respuesta(resultado.respuesta)
        self.traza.uso(uso)
        if tema is not None and _es_pregunta_tema(resultado.respuesta, tema):
            return atencion(respuesta=PREGUNTAS_TEMA[tema], completa=False, aclaracion=True, ruta="aclaracion_tema",
                            llamadas_omitidas=resultado.llamadas_omitidas, **base)
        return atencion(respuesta=resultado.respuesta, completa=resultado.completa, aclaracion=False,
                        ruta="consulta", llamadas_omitidas=resultado.llamadas_omitidas, **base)

    def _atender_incidencia(
        self,
        pregunta: str,
        atencion: Any,
        base: dict,
        texto_clasificar: str,
        tema_elegido: bool = False,
        seguimiento: bool = False,
    ) -> Atencion:
        """Clasifica con el modelo real, decide si falta información y recomienda el procedimiento.

        Con el tema elegido por el usuario (y antes de que responda a la pregunta específica), si el
        clasificador no reconoce un síntoma de red se hace la pregunta de síntoma del tema.
        """
        self.traza.seccion("Especialista en incidencias")
        preguntar_sintoma = tema_elegido and not seguimiento

        def pregunta_tema(**extra: Any) -> Atencion:
            self.traza.respuesta(PREGUNTAS_TEMA["incidencia"], titulo="Se pide el síntoma")
            return atencion(respuesta=PREGUNTAS_TEMA["incidencia"], completa=False, aclaracion=True,
                            ruta="aclaracion_tema", **extra, **base)

        # Tool use: el servicio de predicción del primer parcial, siempre en el flujo principal.
        self.traza.accion("clasificar_incidencia", {"texto": texto_clasificar})

        def paso(estado: str, resumen: str, texto: str = texto_clasificar) -> None:
            # Turno 0: el clasificador corre antes del bucle ReAct, siempre en el flujo principal.
            self.traza.evento("paso_herramienta", turno=0, herramienta="clasificar_incidencia",
                              argumentos={"texto": texto}, estado=estado, resumen=recortar(resumen))

        texto = texto_clasificar
        try:
            if self.clasificador is None:
                raise ServicioNoDisponible("No hay clasificador configurado.")
            texto = validar_texto_incidencia(texto_clasificar)
            clasificacion = self.clasificador.clasificar_incidencia(texto)
        except ErrorArgumento as error:
            self.traza.observacion(str(error), es_error=True)
            paso("error", str(error))
            if preguntar_sintoma:
                return pregunta_tema()
            return atencion(respuesta=PEDIR_DETALLES, completa=False, aclaracion=True, ruta="incidencia", **base)
        except ServicioNoDisponible as error:
            self.traza.observacion(f"ServicioNoDisponible: {error}", es_error=True)
            paso("error", "Servicio de clasificación no disponible.", texto)
            self.traza.respuesta(RESPUESTA_SERVICIO_NO_DISPONIBLE, titulo="Servicio no disponible")
            return atencion(respuesta=RESPUESTA_SERVICIO_NO_DISPONIBLE, completa=False, aclaracion=False,
                            ruta="servicio_no_disponible", **base)
        resumen = json.dumps(clasificacion, ensure_ascii=False)
        self.traza.observacion(resumen)
        paso("ok", resumir_clasificacion(clasificacion), texto)

        # Tema elegido pero el texto no describe un síntoma de red: pregunta de síntoma (sin botones).
        nivel = (clasificacion.get("relevancia") or {}).get("nivel", "adecuada")
        if preguntar_sintoma and nivel != "adecuada":
            return pregunta_tema(clasificacion=clasificacion)

        # Con el resultado del clasificador, el modelo decide el paso siguiente.
        decision = self.cliente.estructurado(
            Decision,
            f"Incidencia del usuario:\n{pregunta}\n\nResultado del clasificador:\n{resumen}",
            sistema=SISTEMA_DECISION,
            modelo=self.cliente.config.modelo_rapido,
        )
        self.traza.evento("decision", accion=decision.accion, motivo=decision.motivo)
        self.traza.nota("🧩 Decisión:", f"{decision.accion} · {decision.motivo}")

        if decision.accion == "pedir_informacion":
            pregunta_usuario = decision.pregunta_al_usuario.strip() or PEDIR_DETALLES
            self.traza.respuesta(pregunta_usuario, titulo="Se pide información")
            return atencion(respuesta=pregunta_usuario, completa=False, aclaracion=True, ruta="incidencia",
                            clasificacion=clasificacion, **base)

        # La categoría entra al especialista, que consulta el manual (ReAct).
        contexto = f"Resultado del clasificador de la aplicación (dato real):\n{resumen}"
        resultado = self.especialista.investigar(pregunta, contexto=contexto)
        self.traza.respuesta(resultado.respuesta)
        self.traza.uso(self.cliente.uso)
        return atencion(respuesta=resultado.respuesta, completa=resultado.completa, aclaracion=False,
                        ruta="incidencia", clasificacion=clasificacion,
                        llamadas_omitidas=resultado.llamadas_omitidas, **base)
