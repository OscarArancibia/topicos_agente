# NetFlow: agente de la mesa de ayuda de redes

Asistente que responde en lenguaje natural preguntas sobre tickets, equipos y registros de auditoría de NetFlow. Consulta la base operativa con herramientas de solo lectura y muestra qué datos usó en cada respuesta. Proyecto de la materia Tópicos Avanzados de Programación.

El agente está pensado para administradores de red sin formación especializada en TI. En lugar de armar filtros, escriben preguntas como «¿cuántos tickets pendientes hay?» o «¿qué equipos del piso 2 tienen tickets abiertos?».

Instalación y configuración del agente: `agentes/README.md`. Informe, diagrama y matriz de pruebas: `docs/agente/informe_agente.md`.

## Cómo funciona

El agente combina tres patrones de diseño agéntico:

| Patrón | Qué hace | Dónde está |
|---|---|---|
| Router | Clasifica la pregunta en un tema (tickets, equipos, accesos o general). Si la confianza es menor a 0.6, pide aclaración en lugar de adivinar. | `agentes/asistente_consultas/router.py` |
| Tool use | El modelo consulta la base mediante funciones de solo lectura con argumentos validados. No responde cifras de memoria. | `agentes/asistente_consultas/tool_use.py` |
| ReAct | Para preguntas que requieren varios datos, el agente consulta, observa el resultado y decide el siguiente paso. | `agentes/asistente_consultas/react.py` |

Recorrido de una pregunta:

```
Pregunta → Router ─┬─ confianza baja ──────────→ Aclaración
                   └─ tema identificado → Tool use / ReAct → Respuesta con datos usados
```

### Herramientas

| Herramienta | Uso |
|---|---|
| `contar_tickets` | Cuenta tickets por estado, ubicación o fechas |
| `listar_dispositivos` | Lista equipos por ubicación o tipo |
| `tickets_de_dispositivo` | Tickets asociados a un equipo |
| `consultar_logs` | Registros de auditoría (solo administradores) |
| `clasificar_incidencia` | Categoría sugerida por el clasificador NLP de la aplicación |
| `procedimiento_recomendado` | Procedimiento documentado para la categoría |

### Controles

- **Solo lectura.** Ninguna herramienta crea, modifica ni elimina datos.
- **Control de acceso.** `consultar_logs` solo se registra para usuarios con rol ADMIN, con la misma regla (`IsAdminRole`) que protege `/api/v1/logs/`. El adaptador vuelve a verificar el rol antes de consultar.
- **Límites.** Hasta 8 pasos por consulta y 3 llamadas a herramientas por paso (configurable con `MAX_LLAMADAS_POR_PASO`). Las llamadas que exceden el límite reciben un mensaje controlado.
- **Aclaraciones con contexto.** Cuando el usuario elige un tema, el backend recibe la pregunta original y el tema por separado, y los combina antes de llamar al modelo.
- **Trazabilidad.** Cada respuesta indica las herramientas usadas y permite ver el recorrido: decisión del router, pasos ejecutados y cierre.
- **Clave protegida.** La clave del modelo se lee desde `agentes/.env`. No llega al frontend ni aparece en los logs.

### Modelo de lenguaje

Gemini, mediante `google-genai`. El modelo se configura con la variable `MODELO` en `agentes/.env`; se usa un modelo con capa gratuita. En la capa gratuita, Google puede usar los datos para mejorar sus productos: usar solo datos de prueba o anonimizados.

## API del agente

Requiere sesión iniciada (JWT).

| Método | Ruta | Uso |
|---|---|---|
| POST | `/api/v1/asistente/consultar/` | Recibe `{"pregunta": "..."}` o `{"pregunta": "...", "aclaracion": "tickets"}` |
| GET | `/api/v1/asistente/herramientas/` | Herramientas disponibles según el rol del usuario |

| Caso | Respuesta |
|---|---|
| Respuesta normal o aclaración | 200 |
| Pregunta vacía | 400 `PREGUNTA_VACIA` |
| Tema de aclaración no válido | 400 `ACLARACION_INVALIDA` |
| Sin sesión | 401 |
| El modelo rechaza la respuesta o falla la red | 502 `MODELO_NO_DISPONIBLE` |
| Falta la clave del modelo | 503 |

## Aplicación base

El agente se integra en NetFlow, una aplicación web para registrar incidentes de red, clasificar sus descripciones con NLP y consultar reportes y auditoría.

- **Backend:** Django REST Framework con PostgreSQL/Supabase.
- **Frontend:** React, TypeScript y Vite.
- **Clasificador:** scikit-learn, NLTK y spaCy (`artifacts/pipeline.joblib`).
- **Otros módulos:** tickets y dispositivos, clasificación NLP con métricas, reportes estáticos y por voz (Groq o DeepSeek), y logs HTTP.

El sistema no descubre ni monitorea dispositivos automáticamente, ni confirma físicamente la causa de una falla.

### Estructura

```
codigo/
├── agentes/               # Agente: router, tool use, ReAct, cliente Gemini y pruebas
│   ├── comun/             # Cliente del modelo, configuración, herramientas y trazas
│   ├── asistente_consultas/
│   └── pruebas/
├── backend/               # Django: API y módulos de negocio
│   └── modules/asistente/ # Endpoint del agente y adaptador al ORM
├── frontend/              # React: vista Agente y demás módulos
├── artifacts/             # Pipeline del clasificador y métricas
├── data/                  # Datos de entrenamiento y evaluación
├── docs/                  # Informe técnico del agente
├── src/                   # Etapas de NLP y modelos
└── tests/                 # Pruebas de NLP
```

## Instalación

Entorno de desarrollo: Python 3.13 en Windows, Node.js 22 y pnpm 10.34.7. Se necesita acceso a PostgreSQL.

### Backend (PowerShell, desde la raíz)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (-not (Test-Path agentes/.env)) { Copy-Item agentes/.env.example agentes/.env }
```

Completar los archivos locales:

- `backend/.env`: `DJANGO_SECRET_KEY` y la conexión a PostgreSQL (`DATABASE_URL` o los campos `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_PORT` y `DB_SSLMODE`).
- `agentes/.env`: `GEMINI_API_KEY` y `MODELO`.

No publicar estos archivos ni claves reales. `.env.example` solo debe contener variables vacías.

### Base de datos

```powershell
python backend/manage.py migrate
python backend/manage.py preparar_base
python backend/manage.py preparar_base --comprobar
```

`preparar_base` crea las tablas de negocio (usuarios, dispositivos, tickets y audit_logs) si faltan y conserva las existentes. Las tablas quedan vacías: registrar al menos un dispositivo desde `python backend/manage.py shell` para poder crear tickets.

### Usuario administrador

```powershell
cd backend
python manage.py createsuperuser
python manage.py shell
```

```python
from django.contrib.auth import get_user_model
from modules.autenticacion.domain.models import UserProfile
usuario = get_user_model().objects.get(username="NOMBRE_DEL_USUARIO")
UserProfile.objects.update_or_create(user=usuario, defaults={"role": "ADMIN"})
```

Sin el rol ADMIN, el agente no ofrece la consulta de registros de auditoría.

### Ejecutar

```powershell
python backend/manage.py runserver
```

En otra terminal:

```powershell
cd frontend
pnpm install --frozen-lockfile
pnpm run dev
```

Abrir http://localhost:3000, iniciar sesión y entrar a la vista **Agente**.

## Pruebas

```powershell
pytest agentes/pruebas
python backend/manage.py test modules.asistente
python backend/manage.py check
```

Las pruebas del agente usan un cliente falso (`agentes/comun/pruebas.py`) y no llaman al modelo real. Cubren las herramientas, el router, el ciclo ReAct, el límite de llamadas por paso, las aclaraciones, el control de acceso a los logs y las respuestas del endpoint.

Para el resto de la aplicación:

```powershell
python -m unittest discover -s tests -p "test_*.py"
python backend/manage.py test modules.nlp modules.autenticacion.test_auditoria modules.reports.test_groq
```

## Limitaciones

- Las respuestas dependen del modelo de lenguaje: pueden variar entre consultas y deben verificarse con los datos usados que muestra cada respuesta.
- El clasificador se entrenó con textos sintéticos basados en plantillas. Su categoría es una sugerencia, no un diagnóstico confirmado: acertó 10 de 18 casos adicionales redactados fuera del entrenamiento.
- La capa gratuita de Gemini tiene límites de solicitudes por minuto y por día.
- El agente no guarda memoria entre conversaciones.

## Uso de IA

Se usaron asistentes de IA en el código, la documentación y los casos de evaluación. El autor revisó los aportes y debe poder explicarlos y modificarlos en la defensa.
