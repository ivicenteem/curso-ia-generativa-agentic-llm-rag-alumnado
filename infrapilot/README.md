# Asistente InfraPilot · Equipo 2

Plantilla de partida del repositorio de equipo. Sustituid los textos entre `< >`.

## Equipo y roles

Los roles rotan en cada hito para que todas las personas pasen por los cuatro (Práctica 1, paso 2).

| Hito (fecha) | Producto y calidad | Ingeniería de IA | Ingeniería de conocimiento (RAG) | Ingeniería de integración |
| --- | --- | --- | --- | --- |
| H1 (hasta el 09/12) | Iñaki (líder) | Alex | Fiorella | Cris |
| H2 (14/12) | Cris | Iñaki | Alex | Fiorella |
| H3 (17/12) | Fiorella | Cris | Iñaki | Alex |
| H4 (23/12) | Alex | Fiorella | Cris | Iñaki |

Forma de trabajo: cada persona trabaja en su rama y entra en `inaki` (la rama del equipo) mediante una PR con una aprobación.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (en Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # y editad CURSO_RAIZ
ollama pull granite4:micro
ollama pull embeddinggemma
```

## Uso

```bash
python -m agente.asistente "¿Cuántos días de vacaciones hay?"   # consola
streamlit run app.py                                            # interfaz
pytest                                                          # pruebas
python -m evals.evaluar                                         # evaluación de extremo a extremo
python -m evals.evaluar --linea-base                            # guarda la línea base (sesión 13)
```

Al arrancar, la app carga los modelos antes de la primera petición (historia H07, `agente/calentamiento.py`). En CPU, tras arrancar Ollama, puede tardar un par de minutos. Con Ollama los deja cargados 30 minutos; si la app ha estado parada más tiempo, pulsa «Volver a cargar el modelo» en el panel lateral antes de seguir.

## Índice

`rag/ingesta.py` mantiene el índice que consulta `rag/busqueda.py`: una colección Chroma con las 5 fuentes del [ADR-002](docs/adr/ADR-002.md), troceadas por secciones de hasta 1500 caracteres y con vectores de `embeddinggemma` ([comparativa de la sesión 6](docs/comparativa_busqueda.md)). Se guarda en `indices/`, que no se sube a Git: cada persona lo genera en su equipo.

Antes de empezar, Ollama tiene que estar en marcha y el `.env` debe tener `EMBED_MODEL=embeddinggemma`. La ingesta y la búsqueda tienen que usar el mismo modelo.

**Actualizarlo** tras cambiar algún documento. Solo procesa los nuevos, los modificados y los eliminados:

```bash
python -m rag.ingesta
```

**Reconstruirlo desde cero.** Cierra antes la aplicación si está abierta, borra `indices/` y repite la ingesta:

```bash
rmdir /s /q indices               # CMD (PowerShell: Remove-Item -Recurse -Force indices; Linux/macOS: rm -rf indices)
python -m rag.ingesta
```

La primera ingesta indexa 5 documentos (33 trozos); si se repite sin cambios, debe indicar 0 trozos indexados. El manifiesto `indices/infrapilot_manifiesto.json` guarda la huella de cada documento. Cambiar de modelo de embeddings también cambia la huella y obliga a indexarlo todo de nuevo.

## Punto de partida

La plantilla funciona desde el primer día: un agente ReAct con una herramienta (`buscar_documentacion`), un registro de herramientas con validación Pydantic y confirmación humana para las acciones con efectos, un guardarraíl de entrada, una interfaz Streamlit, 7 pruebas y la evaluación de extremo a extremo.

Resultado de referencia de la plantilla sin tocar (granite4:micro, portátil de 16 GB): exactitud 0,8 en los 5 casos de ejemplo. Falla `G-01` porque **responde bien pero no cita la fuente**: es la primera mejora que tendréis que hacer (sesión 4).

| Carpeta | Qué contiene | Sesión en la que la completáis |
| --- | --- | --- |
| `entorno.py` | Conexión con el repositorio del curso (`CURSO_RAIZ`) | — |
| `agente/` | Prompt de sistema, agente y guardarraíles | 4, 8 |
| `rag/` | Índice y búsqueda | 5, 6, 7 |
| `herramientas/` | Registro con contratos y herramientas del reto | 9 |
| `mcp/` | Servidor MCP (opcional) | 10 |
| `app.py` | Interfaz | 11 |
| `documental/` | Pipeline documental | 12 |
| `evals/` | Conjunto dorado y evaluación | 4, 6, 13 |
| `tests/` | Pruebas deterministas con el LLM falso | 8, 9, 13 |
| `docs/` | Plantillas de los entregables | todas |

## Arquitectura

<Diagrama y explicación breve: interfaz → agente → (RAG | herramientas) → LLM local. Decisiones en `docs/adr/`.>

## Limitaciones conocidas

<Qué no hace, en qué falla y qué supervisión humana necesita.>
