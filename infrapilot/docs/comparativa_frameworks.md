# Comparativa de frameworks · R2 InfraPilot

> Sesión 10. La misma tarea acotada implementada sin framework y con LangGraph, medida con los mismos 5 casos del conjunto dorado, el mismo modelo y el mismo evaluador.

## 1. Tarea comparada

| Elemento | Valor |
| --- | --- |
| Tarea acotada | La de la [especificación del agente](especificacion_agente.md): recoger una petición de entorno, validarla contra la política (ATL-INF-006) y estimar su coste, con el estado final correcto. El flujo, además, prepara la solicitud de cambio con confirmación humana (en la medición la persona no confirma: `denegar_siempre`) |
| Casos usados (ids del conjunto dorado) | E2-01 (completa), E2-03 (no conforme: `g5.xlarge`), E2-04 (requiere aprobación: producción), E2-06 (no conforme: `us-east-1`) y E2-10 (completa: la más barata). Son los 5 de la [medición de la sesión 9](medicion_s09.md) |
| Modelo de chat y parámetros | `granite4:micro` en Ollama local (Mac Intel, solo CPU), contexto de 8.192 tokens (`OLLAMA_CONTEXT_LENGTH`), temperatura 0, embeddings `embeddinggemma`. Mismos límites en las dos versiones: 6 pasos por agente, 120 s y 8 llamadas a herramientas por petición |
| Implementación sin framework (fichero) | [`agente/asistente.py`](../agente/asistente.py) (`responder`), con el bucle ReAct de `comun/agente.py` (sesiones 8 y 9) |
| Implementación con framework (fichero) | [`agente/flujo.py`](../agente/flujo.py) (`ejecutar`), LangGraph con 4 roles: recopilador, diseñador, auditor y preparador (Cris, #71) |
| Cómo se mide | `python -m evals.ejecutar_casos_s08 --implementacion asistente --nombre s10_sin_framework --solo E2-01 E2-03 E2-04 E2-06 E2-10` y lo mismo con `--implementacion flujo --nombre s10_langgraph`, desde `infrapilot/`. El mismo evaluador, la misma carga del modelo antes del primer caso y una ejecución por caso. Resultados en [`casos_s10_sin_framework.json`](../evals/resultados/casos_s10_sin_framework.json) y [`casos_s10_langgraph.json`](../evals/resultados/casos_s10_langgraph.json); trazas en `trazas/s10_sin_framework_*` y `trazas/s10_langgraph_*` |

Las dos versiones comparten las herramientas, sus contratos Pydantic, los guardarraíles y la respuesta que construye el código (`mensaje_seguro`). Lo que cambia es **cómo se orquesta**: un agente ReAct con todas las herramientas, o cuatro roles con sus herramientas y una vuelta del auditor al diseñador.

## 2. Resultados

| Criterio | Sin framework | LangGraph |
| --- | --- | --- |
| Casos correctos (de 5), por estado final | 4 | 4 |
| Casos correctos (de 5), estado y coste exactos | **4** | 3 |
| Latencia media (s) | 125,7 | **83,3** |
| Llamadas al modelo por caso | **2,8** | 4,6 |
| Líneas de código de la orquestación | **152** | 332 |
| Facilidad para depurar un fallo (1-5) | 4 | 4 |

- **Casos correctos.** El evaluador compara el estado final. Además se revisó el coste a mano: en E2-10 el flujo da el estado correcto (`completa`) con un coste equivocado (114 € en vez de 44 €), y en la segunda fila no se cuenta como correcto.
- **Latencia.** El flujo es más rápido aunque llama más veces al modelo: cada rol envía un prompt corto con solo sus herramientas, y en CPU lo que más tarda es procesar el prompt (la primera llamada del agente sin framework ocupa unos 3.000 tokens, [informe de la sesión 9](informe_sesion_09.md)). Además, la conformidad la decide el auditor en código, sin llamada al modelo.
- **Líneas.** Solo la orquestación, sin docstrings, comentarios ni líneas vacías: `responder` y `crear_agente` (79) más el bucle de `comun/agente.py` (73), frente a `flujo.py` (332), que además usa ese mismo bucle dentro de cada rol y añade la dependencia de LangGraph. Las herramientas, contratos y guardarraíles (unas 480 líneas de `asistente.py`) son comunes.
- **Facilidad para depurar.** Las dos versiones escriben una traza JSONL por caso y los fallos se encontraron solo leyéndola (apartado 4). El flujo añade a la traza el rol, el recorrido y la propuesta de cada vuelta, y eso señala qué rol se equivocó. En contra, un error dentro del grafo pasa por el código de LangGraph y hay más piezas que mirar (4 roles, el estado compartido y las aristas). Por eso las dos tienen un 4.

## 3. Detalle por caso

| Caso | Sin framework (resultado) | Con framework (resultado) | Observaciones |
| --- | --- | --- | --- |
| E2-01 | Sí, `completa`, 177 €, 2 llamadas, 118 s | Sí, `completa`, 177 €, 3 llamadas, 121 s | Sin framework: el primer intento, en frío, se cortó a los 158 s y se repitió con la caché cargada, como en la sesión 9 ([traza en frío](../trazas/s10_sin_framework_E2-01_en_frio.jsonl)). Flujo: validación conforme a los 74 s; el preparador se cortó por el límite de 120 s antes de registrar, y el estado lo da la validación |
| E2-03 | **No**, `faltan_datos`, 6 llamadas, 198 s | Sí, `no_conforme`, 6 llamadas, 80 s | Sin framework: el modelo copió campos del catálogo en el recurso y entró en bucle (apartado 4). Flujo: el diseñador mantuvo `g5.xlarge` en las 2 vueltas y terminó en `no_conforme` |
| E2-04 | Sí, `requiere_aprobacion`, 755 €, 2 llamadas, 122 s | Sí, `requiere_aprobacion`, 755 €, 5 llamadas, 84 s | En el flujo, el preparador pidió registrar la solicitud y la persona no confirmó: no se registró nada |
| E2-06 | Sí, `no_conforme`, 105 €, 2 llamadas, 123 s | **No**, `faltan_datos`, 114 €, 4 llamadas, 55 s | Flujo: el diseñador añadió una máquina que no se pidió y, al volver del auditor, cambió la región pedida (apartado 4) |
| E2-10 | Sí, `completa`, 44 €, 2 llamadas, 67 s | Estado sí, **coste no**: `completa`, 114 €, 5 llamadas, 77 s | Flujo: el diseñador añadió una base de datos que nadie pidió (35 + 9 + 70) |

## 4. Un fallo depurado en cada versión

**Sin framework, E2-03 (bucle).** Encontrado leyendo [`s10_sin_framework_E2-03.jsonl`](../trazas/s10_sin_framework_E2-03.jsonl), unos 5 minutos. El modelo consultó el catálogo y pasó a `validar_peticion` un recurso con `coste_por_tipo` y `clase` copiados de la ficha, y con `m6i.xlarge` en vez de la `g5.xlarge` pedida. La herramienta respondió con un error que decía exactamente qué corregir («`recursos.0.coste_por_tipo: Extra inputs are not permitted`»), pero el modelo repitió los mismos argumentos y el control de repeticiones paró el agente (`bucle`). Es variación del modelo: el mismo código dio `no_conforme` en las mediciones de la sesión 9. El flujo ya trata este caso en código: `quitar_campos_del_catalogo` descarta los precios copiados del catálogo antes de validar.

**LangGraph, E2-06 y E2-10 (recursos inventados).** Encontrado leyendo los eventos `propuesta` y `auditoria` de [`s10_langgraph_E2-06.jsonl`](../trazas/s10_langgraph_E2-06.jsonl) y [`s10_langgraph_E2-10.jsonl`](../trazas/s10_langgraph_E2-10.jsonl), unos 10 minutos. Son dos problemas:

1. **El diseñador inventa recursos.** E2-10 pide una máquina y la propuesta lleva también un `postgres_gestionado`; E2-06 pide una base de datos y la propuesta lleva también una `vm_linux`. La causa más probable es el ejemplo de su prompt («una máquina t3.small y una base de datos»), que el modelo copia. En las 5 ejecuciones sin framework no pasó.
2. **La vuelta del auditor cambia lo que pidió la persona.** En E2-06 el auditor devolvió «Región no permitida: us-east-1» y el diseñador la cambió por `eu-south-2`, aunque su prompt dice que no cambie lo pedido. Con la región «corregida», solo faltaba el centro de coste y el estado final fue `faltan_datos` en lugar de `no_conforme`. Un bucle de corrección con un modelo puede «arreglar» la petición en vez de explicar el incumplimiento.

## 5. Conclusión

- **Lo que aporta LangGraph a InfraPilot:** roles con permisos separados que se pueden probar uno a uno, una vuelta de corrección con un máximo explícito, un estado compartido con tipos y una traza que dice qué rol hizo qué. En esta medición, además, fue más rápido (83 s frente a 126 s de media), porque cada rol manda un prompt más corto.
- **Lo que cuesta:** más del doble de líneas de orquestación, una dependencia más con una API que cambia entre versiones, más llamadas al modelo (4,6 frente a 2,8) y una pieza nueva que puede equivocarse: el diseñador, que traduce la petición a recursos, inventó recursos en 2 de 5 casos.
- **Con los mismos casos, el agente sin framework es igual o más fiable** (4 de 5 con el coste exacto, frente a 3 de 5), y su fallo es de variación del modelo, no de diseño.

La [matriz de decisión](matriz_decision.md) y el ADR-004 usan estos datos como evidencia de las puntuaciones.
