# Comparativa de frameworks · R2 InfraPilot

> Sesión 10. La misma tarea acotada implementada sin framework y con LangGraph, medida con los mismos 5 casos del conjunto dorado, el mismo modelo y el mismo evaluador. El flujo de LangGraph se midió dos veces: la versión de la #71 y la corregida tras la #72, que arregla los fallos encontrados en la primera medición.

## 1. Tarea comparada

| Elemento | Valor |
| --- | --- |
| Tarea acotada | La de la [especificación del agente](especificacion_agente.md): recoger una petición de entorno, validarla contra la política (ATL-INF-006) y estimar su coste, con el estado final correcto. El flujo, además, prepara la solicitud de cambio con confirmación humana (en la medición la persona no confirma: `denegar_siempre`) |
| Casos usados (ids del conjunto dorado) | E2-01 (completa), E2-03 (no conforme: `g5.xlarge`), E2-04 (requiere aprobación: producción), E2-06 (no conforme: `us-east-1`) y E2-10 (completa: la más barata). Son los 5 de la [medición de la sesión 9](medicion_s09.md) |
| Modelo de chat y parámetros | `granite4:micro` en Ollama local (Mac Intel, solo CPU), contexto de 8.192 tokens (`OLLAMA_CONTEXT_LENGTH`), temperatura 0, embeddings `embeddinggemma`. Mismos límites en todas las versiones: 6 pasos por agente, 120 s y 8 llamadas a herramientas por petición |
| Implementación sin framework (fichero) | [`agente/asistente.py`](../agente/asistente.py) (`responder`), con el bucle ReAct de `comun/agente.py` (sesiones 8 y 9) |
| Implementación con framework (fichero) | [`agente/flujo.py`](../agente/flujo.py) (`ejecutar`), LangGraph con 4 roles: recopilador, diseñador, auditor y preparador (Cris, #71). Corregido en la #72: ejemplos nuevos en el prompt del diseñador (Cris) y ajuste en código de su propuesta (revisión de Iñaki) |
| Cómo se mide | Desde `infrapilot/`: `python -m evals.ejecutar_casos_s08 --implementacion asistente --nombre s10_sin_framework --solo E2-01 E2-03 E2-04 E2-06 E2-10`, y lo mismo con `--implementacion flujo` y `--nombre s10_langgraph` (#71) o `--nombre s10_langgraph_corregido` (tras #72). El mismo evaluador, la misma carga del modelo antes del primer caso y una ejecución por caso. Resultados en [`casos_s10_sin_framework.json`](../evals/resultados/casos_s10_sin_framework.json), [`casos_s10_langgraph.json`](../evals/resultados/casos_s10_langgraph.json) y [`casos_s10_langgraph_corregido.json`](../evals/resultados/casos_s10_langgraph_corregido.json); trazas en `trazas/s10_sin_framework_*`, `trazas/s10_langgraph_*` y `trazas/s10_langgraph_corregido_*` |

Las dos implementaciones comparten las herramientas, sus contratos Pydantic, los guardarraíles y la respuesta que construye el código (`mensaje_seguro`). Lo que cambia es **cómo se orquesta**: un agente ReAct con todas las herramientas, o cuatro roles con sus herramientas y una vuelta del auditor al diseñador.

## 2. Resultados

| Criterio | Sin framework | LangGraph (#71) | LangGraph tras #72 |
| --- | --- | --- | --- |
| Casos correctos (de 5), por estado final | 4 | 4 | **5** |
| Casos correctos (de 5), estado y coste exactos | 4 | 3 | **5** |
| Latencia media (s) | 125,7 | 83,3 | **40,4** |
| Llamadas al modelo por caso | 2,8 | 4,6 | **2,2** |
| Líneas de código de la orquestación | **152** | 332 | 443 |
| Facilidad para depurar un fallo (1-5) | 4 | 4 | 4 |

- **Casos correctos.** El evaluador compara el estado final. Además se revisó el coste a mano: en la #71, E2-10 da el estado correcto (`completa`) con un coste equivocado (114 € en vez de 44 €), y en la segunda fila no se cuenta como correcto. Tras la #72, los cuatro casos con coste dan el esperado (177, 755, 105 y 44 €); E2-03 es no conforme por el tipo de instancia y la validación no llega a calcular coste.
- **Latencia.** El flujo es más rápido aunque tenga más piezas: cada rol envía un prompt corto con solo sus herramientas, y en CPU lo que más tarda es procesar el prompt (la primera llamada del agente sin framework ocupa unos 3.000 tokens, [informe de la sesión 9](informe_sesion_09.md)). La conformidad la decide el auditor en código, sin llamada al modelo. Tras la #72 baja a 40,4 s porque en los 5 casos el diseñador acierta a la primera (0 vueltas del auditor en las 5 trazas) y, cuando la petición no es conforme (E2-03, E2-06), el flujo termina tras una sola llamada al modelo.
- **Llamadas.** Tras la #72: 3 en los casos que llegan al preparador (diseñador y dos del preparador) y 1 en los no conformes; media 2,2.
- **Líneas.** Solo la orquestación, sin docstrings, comentarios ni líneas vacías: `responder` y `crear_agente` (79) más el bucle de `comun/agente.py` (73), frente a `flujo.py`, que tenía 332 en la #71 y 443 tras la #72 (las correcciones del apartado 4 se hicieron en código). El flujo, además, usa ese mismo bucle dentro de cada rol y añade la dependencia de LangGraph. Las herramientas, contratos y guardarraíles (unas 480 líneas de `asistente.py`) son comunes. El recuento de la #71 se repitió con el mismo método sobre su versión (f88960b) y vuelve a dar 332. Las 443 son de la versión medida (c3b0a69); la #75, que reconoce las regiones por su nombre (Irlanda → `eu-west-1`) y no toca ninguno de los 5 casos, la deja en 453.
- **Facilidad para depurar.** Todas las versiones escriben una traza JSONL por caso y los fallos se encontraron solo leyéndola (apartado 4). El flujo añade a la traza el rol, el recorrido y la propuesta de cada vuelta, y tras la #72 también la respuesta en bruto del diseñador y los ajustes que el código hizo sobre ella; eso señala qué rol se equivocó. En contra, un error dentro del grafo pasa por el código de LangGraph y hay más piezas que mirar (4 roles, el estado compartido y las aristas). Por eso todas tienen un 4.

## 3. Detalle por caso

| Caso | Sin framework | LangGraph (#71) | LangGraph tras #72 | Observaciones |
| --- | --- | --- | --- | --- |
| E2-01 | Sí, `completa`, 177 €, 2 llamadas, 118 s | Sí, `completa`, 177 €, 3 llamadas, 121 s | Sí, `completa`, 177 €, 3 llamadas, 65 s | Sin framework: el primer intento, en frío, se cortó a los 158 s y se repitió con la caché cargada, como en la sesión 9 ([traza en frío](../trazas/s10_sin_framework_E2-01_en_frio.jsonl)). Flujo #71: el preparador se cortó por el límite de 120 s antes de registrar, y el estado lo da la validación. Tras #72 recorre los 4 roles y el preparador pide registrar; la persona no confirma y no se registra nada |
| E2-03 | **No**, `faltan_datos`, 6 llamadas, 198 s | Sí, `no_conforme`, 6 llamadas, 80 s | Sí, `no_conforme`, 1 llamada, 16 s | Sin framework: el modelo copió campos del catálogo en el recurso y entró en bucle (apartado 4). Flujo tras #72: el diseñador mantiene `g5.xlarge`, el auditor marca el incumplimiento y el flujo termina sin volver al diseñador. El código corrigió la región que inventó el modelo (`eu-south-1` → `eu-south-2`) |
| E2-04 | Sí, `requiere_aprobacion`, 755 €, 2 llamadas, 122 s | Sí, `requiere_aprobacion`, 755 €, 5 llamadas, 84 s | Sí, `requiere_aprobacion`, 755 €, 3 llamadas, 59 s | En el flujo, el preparador pidió registrar la solicitud y la persona no confirmó: no se registró nada. Tras #72, el código corrigió la región inventada (`eu-west-1` → `eu-south-2`) |
| E2-06 | Sí, `no_conforme`, 105 €, 2 llamadas, 123 s | **No**, `faltan_datos`, 114 €, 4 llamadas, 55 s | Sí, `no_conforme`, 105 €, 1 llamada, 17 s | Flujo #71: el diseñador añadió una máquina que no se pidió y, al volver del auditor, cambió la región pedida (apartado 4). Tras #72 mantiene `us-east-1` y el código pasó la clase `db.t3.medium` de `tipo_instancia` a `clase`. Queda un defecto: el diseñador puso Multi-AZ y 30 días de copia sin que se pidieran, y eso añade el incumplimiento «Días de copia en pre: deben ser 7» |
| E2-10 | Sí, `completa`, 44 €, 2 llamadas, 67 s | Estado sí, **coste no**: `completa`, 114 €, 5 llamadas, 77 s | Sí, `completa`, 44 €, 3 llamadas, 46 s | Flujo #71: el diseñador añadió una base de datos que nadie pidió (35 + 9 + 70). Tras #72 propone solo `red_base` y una `t3.micro` |

## 4. Fallos depurados

**Sin framework, E2-03 (bucle).** Encontrado leyendo [`s10_sin_framework_E2-03.jsonl`](../trazas/s10_sin_framework_E2-03.jsonl), unos 5 minutos. El modelo consultó el catálogo y pasó a `validar_peticion` un recurso con `coste_por_tipo` y `clase` copiados de la ficha, y con `m6i.xlarge` en vez de la `g5.xlarge` pedida. La herramienta respondió con un error que decía exactamente qué corregir («`recursos.0.coste_por_tipo: Extra inputs are not permitted`»), pero el modelo repitió los mismos argumentos y el control de repeticiones paró el agente (`bucle`). Es variación del modelo: el mismo código dio `no_conforme` en las mediciones de la sesión 9. El flujo ya trata este caso en código: `quitar_campos_del_catalogo` descarta los precios copiados del catálogo antes de validar.

**LangGraph #71, E2-06 y E2-10 (recursos inventados).** Encontrado leyendo los eventos `propuesta` y `auditoria` de [`s10_langgraph_E2-06.jsonl`](../trazas/s10_langgraph_E2-06.jsonl) y [`s10_langgraph_E2-10.jsonl`](../trazas/s10_langgraph_E2-10.jsonl), unos 10 minutos. Son dos problemas:

1. **El diseñador inventa recursos.** E2-10 pide una máquina y la propuesta lleva también un `postgres_gestionado`; E2-06 pide una base de datos y la propuesta lleva también una `vm_linux`. La causa más probable era el ejemplo de su prompt («una máquina t3.small y una base de datos»), que el modelo copiaba. En las 5 ejecuciones sin framework no pasó.
2. **La vuelta del auditor cambia lo que pidió la persona.** En E2-06 el auditor devolvió «Región no permitida: us-east-1» y el diseñador la cambió por `eu-south-2`, aunque su prompt dice que no cambie lo pedido. Con la región «corregida», solo faltaba el centro de coste y el estado final fue `faltan_datos` en lugar de `no_conforme`. Un bucle de corrección con un modelo puede «arreglar» la petición en vez de explicar el incumplimiento.

**Corrección en la #72 y fallo nuevo.** Cris sustituyó los ejemplos del prompt del diseñador por otros que no coinciden con ningún caso medido (un bucket de 50 GB; dos `t3.small` en `eu-west-3` para brújula pre). Con eso desaparecieron los recursos inventados, pero en una medición intermedia (no conservada) E2-01 pasó a `faltan_datos`: la propuesta no superaba el contrato Pydantic de `validar_peticion`. Para verlo se añadió a la traza la respuesta en bruto del diseñador: ponía la clase de PostgreSQL (`db.t3.medium`) en `tipo_instancia` y una región que nadie había pedido (`eu-west-1`). Son errores de forma que el modelo repetía en cada vuelta, así que se corrigen en código antes de validar (`ajustar_a_la_peticion`): la clase pasa a su campo y, si la petición no nombra región, se usa la principal (`eu-south-2`, ATL-INF-006 §2). Cada ajuste queda en el evento `propuesta` de la traza, con dos pruebas nuevas en `tests/test_flujo.py`. En la medición final se aplicó en 3 de los 5 casos (E2-03, E2-04 y E2-06, apartado 3).

## 5. Conclusión

- **Lo que aporta LangGraph a InfraPilot:** roles con permisos separados que se pueden probar uno a uno, una vuelta de corrección con un máximo explícito, un estado compartido con tipos y una traza que dice qué rol hizo qué. Tras la #72, con los mismos 5 casos, acierta los 5 con el coste exacto, tarda menos de un tercio (40 s frente a 126 s de media) y hace menos llamadas al modelo (2,2 frente a 2,8).
- **Lo que cuesta:** casi el triple de líneas de orquestación (443 frente a 152), una dependencia más con una API que cambia entre versiones, y una pieza nueva que puede equivocarse: el diseñador, que traduce la petición a recursos. En la primera medición inventó recursos en 2 de 5 casos; tras la #72, parte del acierto lo da código que corrige su propuesta (3 de 5 casos) y todavía añade opciones que nadie pidió (E2-06).
- **Lo que no demuestra esta medición:** es una ejecución por caso con un modelo pequeño, y el flujo cambió entre la primera y la segunda medición para arreglar justo los fallos de estos 5 casos. Una diferencia de un caso puede ser variación del modelo, como el bucle de E2-03 sin framework.

La [matriz de decisión](matriz_decision.md) y el [ADR-004](adr/ADR-004.md) usan estos datos como evidencia de las puntuaciones.
