# Agente de la mesa de ayuda de redes

Asistente integrado en la aplicación web del primer parcial (vista **Agente**). Atiende dos tareas:

1. **Incidencias**: el usuario describe una falla de red. El agente la clasifica con el **modelo
   entrenado del primer parcial**, decide si falta información y, si no falta, recomienda el
   procedimiento documentado del manual (`procedimientos.py`), citando su sección.
2. **Consultas**: preguntas sobre tickets, equipos y registros de auditoría, respondidas con
   herramientas de solo lectura sobre la base de datos.

`comun/` está adaptado del repositorio patrones-agenticos del profesor Kenji Kawaida.
El informe, el diagrama y la matriz de pruebas están en [docs/agente/informe_agente.md](../docs/agente/informe_agente.md).

## Estructura

```text
agentes/
├── asistente_consultas/
│   ├── agente.py          # Orquestador: router -> especialista de incidencias / agente de consultas
│   ├── router.py          # Router (patrón 7): elige la ruta según la intención
│   ├── react.py           # Bucle ReAct (patrón 3) con tope de pasos
│   ├── tool_use.py        # Herramientas y validación de argumentos (patrón 1)
│   └── procedimientos.py  # Manual de procedimientos por categoría del clasificador
├── comun/
│   ├── cliente.py         # Cliente de Gemini (google-genai) con conteo de tokens y costo
│   ├── config.py          # Lee agentes/.env
│   ├── repositorio.py     # Contratos: RepositorioIncidentes y ClasificadorIncidencias
│   ├── traza.py           # Traza en consola + registro estructurado de eventos
│   └── pruebas.py         # ClienteGuion: cliente falso para pruebas sin red
└── pruebas/               # Pruebas con pytest (sin llamadas reales)
```

La integración con Django está en `backend/modules/asistente/`:

- `adaptador.py`: implementa los contratos con el ORM y con el clasificador NLP real
  (`modules/nlp`, `artifacts/pipeline.joblib`).
- `models.py`: tabla `asistente_ejecuciones`, con el registro de cada ejecución.
- `api/views.py`: los endpoints.

## Instalación

Desde la raíz del proyecto, con el entorno virtual del backend:

```bash
python -m venv .venv
.venv\Scripts\activate                     # Windows (en Linux/macOS: source .venv/bin/activate)
python -m pip install -r backend/requirements.txt   # incluye google-genai, rich y pydantic
python -m pip install pytest==9.2.0                 # solo para las pruebas
cd backend && python manage.py migrate              # crea la tabla asistente_ejecuciones
```

## Configuración

1. Copia `agentes/.env.example` como `agentes/.env`. Git lo ignora.
2. Completa las variables:

| Variable | Valor |
|---|---|
| `GEMINI_API_KEY` | Clave de Google AI Studio (https://aistudio.google.com/apikey). Nunca se envía al frontend ni se escribe en logs. |
| `MODELO` | Modelo del agente ReAct. Probado: `gemini-3.5-flash-lite`. |
| `MODELO_RAPIDO` | Modelo del router y de la decisión. Probado: `gemini-3.5-flash-lite`. |
| `PENSAMIENTOS` | `1` para pedir resúmenes de razonamiento a Gemini; `0` por defecto. |

Si un modelo devuelve 429 (cuota gratuita agotada) o 503 (saturado), cambia `MODELO` o `MODELO_RAPIDO`.
La configuración se lee en cada consulta, así que no hace falta reiniciar el backend.

Para demostrar el fallo del servicio de predicción, inicia el backend con un pipeline inexistente:
`NLP_PIPELINE_PATH=C:/no-existe/pipeline.joblib python manage.py runserver`.

## Ejecución

1. Backend: `cd backend && python manage.py runserver 8000`
2. Frontend: `cd frontend && pnpm install --frozen-lockfile && pnpm run dev`
3. Abre la aplicación, inicia sesión y entra a la vista **Agente**.

Endpoints, todos con sesión JWT:

| Método y ruta | Uso |
|---|---|
| `POST /api/v1/asistente/consultar/` | `{"pregunta": "..."}` → respuesta, ruta, clasificación y registro. |
| `GET /api/v1/asistente/ejecuciones/` | Historial de ejecuciones (filtros: `ruta`, `estado`, `limite`). Un ADMIN ve todas. |
| `GET /api/v1/asistente/ejecuciones/<id>/` | Una ejecución completa, con todos sus eventos. |

Para exportar evidencia: `python manage.py exportar_ejecuciones --ids 1 2 3 --salida ../docs/agente/evidencias/ejecuciones.json`.

## Pruebas

```bash
python -m pytest agentes/pruebas                       # agente, sin red (ClienteGuion)
cd backend && python manage.py test modules.asistente  # integración con Django y el clasificador real
```

## Límites

- **Entrada**: la pregunta no puede estar vacía y tiene un máximo de 1000 caracteres (HTTP 400). Cada
  argumento de herramienta se valida (fechas, estados, severidades, categorías, texto de 3 a 1000 caracteres).
- **Herramientas**: el ReAct de consultas tiene un tope de 8 pasos y el especialista, de 6. Cada consulta
  devuelve como máximo 100 filas. Todas las herramientas son de solo lectura.
- **Errores**: si falla Gemini, la API responde 502 con un mensaje en español (429 indica cuota agotada).
  Si falla el clasificador, la ruta es `servicio_no_disponible` y la respuesta es fija, sin adivinar.
