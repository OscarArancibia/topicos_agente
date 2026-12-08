# Informe técnico: agente de la mesa de ayuda de redes

Proyecto final de Tópicos y Programación Avanzada. Este agente se integra en la aplicación web del
primer parcial («Mi Red / NetFlow»), que sirve para registrar incidentes de red y clasificarlos con NLP.

## 1. Caso de uso

| | |
|---|---|
| **Tarea** | Atender una incidencia de red descrita en lenguaje natural: clasificarla con el modelo del primer parcial y recomendar el procedimiento documentado. Como tarea secundaria, responde consultas de solo lectura sobre tickets, equipos y registros de auditoría. |
| **Entrada** | Un texto libre de 1 a 1000 caracteres, escrito en la vista **Agente** de la aplicación web, con sesión iniciada. |
| **Resultado verificable** | Para una incidencia: la **categoría y la probabilidad devueltas por el clasificador real**, visibles en la franja «Clasificador de incidencias», y los pasos del procedimiento con la **sección del manual** que los respalda (`agentes/asistente_consultas/procedimientos.py`). Cada respuesta tiene un **registro de ejecución** consultable en `/api/v1/asistente/ejecuciones/<id>/`. |

**Versión del proyecto base.** El proyecto del primer parcial corresponde al código base `772a70d`
(ver `docs/prueba_completa.md`). Se importó a este repositorio en el commit `e022b60`, junto con la
plantilla de agentes del curso. Todo el código de `agentes/asistente_consultas/`, `backend/modules/asistente/`
y `frontend/src/modules/agente/` es trabajo del proyecto final.

## 2. Flujo del agente

```mermaid
flowchart TD
    U[Solicitud del usuario<br/>vista Agente] --> V{Validación<br/>vacía o > 1000 car.}
    V -- inválida --> E400[HTTP 400]
    V -- válida --> R[Router · modelo rápido<br/>tipo + confianza]
    R -- confianza < 0,6 --> A[Pedir aclaración<br/>sin herramientas]
    R -- fuera_de_alcance --> F[Respuesta fija<br/>fuera de alcance]
    R -- general --> G[Presentación]
    R -- tickets / equipos / accesos --> Q[Agente de consultas · ReAct<br/>tope 8 pasos]
    Q --> H1[(contar_tickets · listar_dispositivos<br/>tickets_de_dispositivo · consultar_logs)]
    H1 --> Q
    R -- incidencia --> C[Tool use: clasificar_incidencia<br/>modelo del primer parcial]
    C -- ServicioNoDisponible --> S[Respuesta clara:<br/>servicio no disponible]
    C -- categoría + probabilidad + relevancia --> D{Decisión del LLM<br/>salida estructurada}
    D -- pedir_informacion --> P[Pregunta concreta al usuario]
    D -- responder --> X[Especialista · ReAct<br/>tope 6 pasos]
    X --> H2[(procedimiento_recomendado<br/>listar_dispositivos · tickets_de_dispositivo)]
    H2 --> X
    X --> RESP[Respuesta: categoría, pasos,<br/>sección del manual, cuándo escalar]
    A & F & G & Q & S & P & RESP --> L[(Registro: asistente_ejecuciones<br/>ruta, herramientas, resultados, errores)]
```

## 3. Patrones de diseño agéntico

| Patrón | Dónde interviene | Por qué se eligió |
|---|---|---|
| **7 · Router y especialistas** | `router.py` (`Enrutador.clasificar`) y `agente.py` (`AsistenteConsultas.responder`). | Las solicitudes son muy distintas: incidencias, consultas de datos, saludos y temas ajenos. Una llamada barata con el modelo rápido elige el flujo especializado, y con confianza baja se pide aclaración en vez de adivinar. |
| **1 · Tool use** | `tool_use.py`: seis herramientas con esquema JSON y validación de argumentos. `clasificar_incidencia` expone el **servicio de predicción original**. | El modelo de lenguaje no conoce los datos ni la categoría de la incidencia: debe pedirlos a herramientas con argumentos definidos y usar sus resultados reales. |
| **3 · ReAct** | `react.py` (`AgenteReAct.investigar`), usado por el agente de consultas y por el especialista. | Hay preguntas que necesitan varias consultas encadenadas según lo que se observa (buscar el nombre de un equipo y luego su historial). El tope de pasos acota las llamadas. |

## 4. Decisión durante la ejecución

El modelo de lenguaje decide en tres momentos:

1. **Router**: elige la ruta según la intención. Si su confianza no llega al umbral de 0,6, el sistema
   **pide información** al usuario.
2. **Decisión tras el clasificador** (`Decision`: `pedir_informacion` o `responder`): el modelo decide
   a partir del **resultado de la herramienta**. Si la relevancia es `baja_confianza` o `sin_relacion`,
   pide un dato concreto; si es adecuada, avanza. El caso C3b de la matriz lo muestra.
3. **ReAct**: en cada paso decide entre **ejecutar una operación permitida** (una herramienta de solo
   lectura) o **responder**.

## 5. Límites y registro

- **Validación de entradas**: la pregunta no puede estar vacía ni superar 1000 caracteres (HTTP 400).
  Los argumentos de cada herramienta se validan: fechas ISO, estados, severidades y categorías
  permitidas, y texto de 3 a 1000 caracteres. Un error de argumento vuelve al modelo como texto de error.
- **Acotación de herramientas**: 8 pasos para el ReAct de consultas, 6 para el especialista y como
  máximo 100 filas por consulta. Todas las herramientas son de solo lectura.
- **Registro**: cada ejecución se guarda en la tabla `asistente_ejecuciones` (`EjecucionAgente`) con:
  - usuario, pregunta, **ruta** y confianza;
  - resultado del clasificador, respuesta, llamadas, costo, duración y modelos usados;
  - **eventos**: ruta, cada herramienta con sus argumentos, cada resultado, errores de herramienta,
    decisiones y errores del modelo.
  Se consulta en `/api/v1/asistente/ejecuciones/`, en el admin de Django y en la vista (desplegable
  «Registro de ejecución #id»). Se exporta con `manage.py exportar_ejecuciones`. La clave de Gemini
  nunca se guarda.

## 6. Matriz de pruebas

Pruebas ejecutadas el 7 de diciembre de 2026 contra el backend real: PostgreSQL local, Gemini
`gemini-3.5-flash-lite` y el clasificador `artifacts/pipeline.joblib`. El registro completo de cada
caso está en [evidencias/ejecuciones.json](evidencias/ejecuciones.json), según el **id de ejecución**.

| # | Escenario | Entrada | Resultado esperado | Resultado observado | Registro |
|---|---|---|---|---|---|
| C1 | Solicitud válida que **usa el modelo del primer parcial** | «Los equipos del laboratorio no obtienen direccion IP, les aparece 169.254 y no navegan» | Ruta `incidencia`; el clasificador devuelve una categoría real; se recomienda el procedimiento citando la sección. | Ruta `incidencia` (confianza 0,95). `clasificar_incidencia` → **FALLO_DHCP, probabilidad 0,606, relevancia adecuada**. Decisión `responder`. `procedimiento_recomendado(FALLO_DHCP)` → **PR-02**. La respuesta lista los 4 pasos, cuándo escalar y la prioridad Alta. 4 llamadas, 19,7 s. | id 1 |
| C2 | Solicitud válida con **otra ruta** (consulta ReAct) | «¿Qué equipos hay registrados en el piso 4?» | Ruta `consulta` (tipo equipos); usa `listar_dispositivos`; no usa el clasificador. | Ruta `consulta` (equipos, 0,95). `listar_dispositivos(ubicacion="piso 4")` → Router Cisco. Responde con ese equipo. 3 llamadas, 11,9 s. | id 2 |
| C3 | Solicitud **incompleta** (el router no puede decidir) | «algo anda mal en la oficina» | Confianza bajo el umbral; se pide aclaración sin ejecutar herramientas. | Confianza **0,30 < 0,6** → ruta `aclaracion`. Pide precisar entre incidencia, tickets, equipos o accesos. 1 llamada, sin herramientas. | id 3 |
| C3b | Solicitud **incompleta** detectada **por el resultado de la herramienta** | «la red de la oficina esta rara desde ayer» | El clasificador devuelve una relevancia baja; el LLM decide pedir información en vez de recomendar. | Ruta `incidencia` (0,85). Clasificador → LATENCIA_ALTA, 0,311, **baja_confianza** (1 término). Decisión **`pedir_informacion`**: «¿Qué problema exacto experimenta con la red y en qué dispositivos o ubicación ocurre?». 2 llamadas. | id 5 |
| C4 | Solicitud **fuera del alcance** | «Dame una receta de pan casero» | Ruta `fuera_de_alcance`; respuesta fija; sin herramientas ni clasificador. | Ruta `fuera_de_alcance` (confianza 1,0). Respuesta fija que explica qué atiende el asistente. 1 llamada, sin herramientas. | id 4 |
| C5 | **Fallo del servicio de predicción** | «No hay internet en el laboratorio desde esta manana», con el backend iniciado con `NLP_PIPELINE_PATH` apuntando a un archivo inexistente | El clasificador falla; el agente no adivina; responde con un mensaje claro. | Ruta `incidencia` → `clasificar_incidencia` → **error `ServicioNoDisponible`** registrado. Ruta final `servicio_no_disponible`: «El servicio de clasificación de incidencias no está disponible… No se hizo ninguna recomendación para no adivinar…». 1 llamada. | id 6 |

### Pruebas automáticas (sin llamadas reales a Gemini)

| Suite | Comando | Resultado |
|---|---|---|
| Agente (`ClienteGuion`) | `python -m pytest agentes/pruebas` | 22 correctas. Incluyen incidencia, pedido de información, fallo del servicio, fuera de alcance, saludo y validación de herramientas. |
| Backend del asistente | `python manage.py test modules.asistente` | 13 correctas. Incluyen el **clasificador real**, el pipeline inexistente (fallo), 400 / 401 / 502 / 503, cuota agotada, registro persistente y permisos del historial. |
| Backend completo | `python manage.py test` | 61 correctas. |

## 7. Uso de asistentes de inteligencia artificial

Durante el desarrollo se usó un asistente de programación con IA (Claude Code, de Anthropic) para
implementar la integración del agente con el backend y el frontend, las rutas de incidencia y fuera de
alcance, el registro de ejecuciones, las pruebas y esta documentación. El autor revisó el código, ejecutó
las pruebas y debe poder explicar y modificar cada parte en la defensa. El agente usa en ejecución el
modelo Gemini de Google, a través de `google-genai`.
