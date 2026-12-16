# Informe de la sesión 10: flujo multiagente, servidor MCP y matriz de decisión

Equipo 2 · R2 InfraPilot · Entregado en `inaki` con los PR #70 a #76 y el de este informe. Cierra el Hito 3. El detalle está en [`agente/flujo.py`](../agente/flujo.py), [`mcp/servidor.py`](../mcp/servidor.py), [`comparativa_frameworks.md`](comparativa_frameworks.md), [`matriz_decision.md`](matriz_decision.md) y [`adr/ADR-004.md`](adr/ADR-004.md).

## Resultado en una frase

InfraPilot tiene un **flujo de LangGraph con 4 roles** (recopilador, diseñador, auditor y preparador), cada uno con sus herramientas y nada más, una **vuelta del auditor al diseñador con un máximo de 2** y la **acción con efectos con confirmación humana**. También tiene un **servidor MCP** que expone las 5 herramientas con los mismos contratos del agente y confirmación humana por *elicitation*. Las dos implementaciones de la misma tarea se **midieron con los mismos 5 casos**. En la primera medición, el agente sin framework acertó 4 de 5 con el coste exacto y el flujo, 3 de 5. Los fallos del flujo se depuraron con sus trazas y se corrigieron (#72 y #75), y en la **segunda medición el flujo acierta 5 de 5 con el coste exacto, en 40 s de media frente a 126 s y con 2,2 llamadas por caso frente a 2,8**, a cambio de casi el triple de líneas de orquestación (443 frente a 152). Con la matriz ponderada (pesos justificados por las necesidades de Atlántica: control y depuración primero), **el ADR-004 mantiene el agente sin framework** (3,94 frente a 3,35 de LangGraph y 2,88 de LlamaIndex): lo que decide es la simplicidad y que el flujo no está conectado a `app.py`, no el acierto. El flujo de LangGraph queda como alternativa experimental, con una condición de revisión concreta. Hay **189 pruebas deterministas en verde**.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`mcp/servidor.py`](../mcp/servidor.py), [`mcp/README.md`](../mcp/README.md) y [`tests/test_mcp_servidor.py`](../tests/test_mcp_servidor.py) | Alex (#70) | Servidor MCP con las 5 herramientas del reto, que delega en el mismo `Registro` del agente; `registrar_solicitud_cambio` con confirmación humana por *elicitation*; 41 pruebas con un cliente MCP real |
| [`agente/flujo.py`](../agente/flujo.py), [`tests/test_flujo.py`](../tests/test_flujo.py) y 3 trazas `s10_flujo_*` | Cris (#71, #72 y #75) | Flujo de LangGraph con 4 roles, estado tipado, arista condicional con `MAX_VUELTAS = 2` y confirmación humana; E2-01, E2-03 y E2-04 con el modelo real. Tras la primera medición: ejemplos nuevos en el prompt del diseñador (#72, con un commit de revisión de Iñaki que corrige en código la clase de PostgreSQL y la región inventada) y regiones reconocidas por su nombre (#75). 35 pruebas con el LLM falso |
| [`docs/matriz_decision.md`](matriz_decision.md) y [`docs/adr/ADR-004.md`](adr/ADR-004.md) | Fiorella (#74 y #76) | Matriz ponderada con el ejercicio 4: pesos justificados por las políticas de Atlántica, puntuaciones con su evidencia de la comparativa y salida real de `tabla()` y `ranking()`; decisión registrada como ADR-004 (aceptada). Revisadas con la segunda medición: ranking 3,94 / 3,35 / 2,88, misma decisión y nueva condición de revisión |
| [`docs/comparativa_frameworks.md`](comparativa_frameworks.md), [`evals/ejecutar_casos_s08.py`](../evals/ejecutar_casos_s08.py) (`--implementacion`), [`evals/resultados/`](../evals/resultados/) y [`trazas/`](../trazas/) | Iñaki (#73 y el PR de este informe) | Las dos implementaciones medidas con el mismo evaluador y los mismos 5 casos, con sus trazas; el flujo, dos veces (#71 y tras #72). Los fallos depurados de cada versión y la corrección de la #72 |
| Este informe y su [PDF](informes_pdf/Informe_sesion_10_InfraPilot.pdf) | Iñaki | Resumen de la sesión, autoevaluación con la rúbrica y checklist del Hito 3 |

## 1. Autoevaluación con la rúbrica de la práctica 10

| Criterio (3 puntos) | Qué pide | Dónde se cumple |
| --- | --- | --- |
| **Flujo multiagente** | Tres roles con permisos separados, arista condicional con máximo y confirmación humana | **4 roles** en [`flujo.py`](../agente/flujo.py) con `HERRAMIENTAS_POR_ROL`: recopilador (ninguna), diseñador (`consultar_catalogo`), auditor (`validar_peticion`, `estimar_coste`) y preparador (`registrar_solicitud_cambio`). Un rol que pide una herramienta ajena recibe `ERROR: acción no autorizada (Herramienta no permitida para el rol …)` y solo ve los esquemas de las suyas (`test_cada_rol_solo_puede_usar_sus_herramientas`, 4 casos). **Arista condicional** `siguiente` tras el auditor, con `MAX_VUELTAS = 2` (`test_el_auditor_devuelve_hasta_el_maximo_si_el_error_es_corregible`, `test_arista_condicional_tras_el_auditor`, 6 casos). **Confirmación humana:** el `Registro` deniega por defecto (`test_si_se_rechaza_la_confirmacion_no_se_registra_nada`, `test_si_la_persona_confirma_se_registra_una_solicitud_pendiente`). Apartado 2 |
| **Servidor MCP** | Herramientas del reto expuestas con validación y restricciones | [`mcp/servidor.py`](../mcp/servidor.py) expone las 5 herramientas con los **mismos modelos Pydantic** del agente (`extra="forbid"`, `Literal`, patrones, `k` de 1 a 8). `registrar_solicitud_cambio` solo se ejecuta con una validación conforme previa y si la persona acepta y marca la casilla; si la petición cambia mientras decide, no registra. 41 pruebas con un cliente MCP real. Apartado 3 |
| **Comparativa** | Las dos implementaciones medidas con los mismos casos | [`comparativa_frameworks.md`](comparativa_frameworks.md): E2-01, E2-03, E2-04, E2-06 y E2-10 con las dos versiones, el mismo modelo, el mismo evaluador (`--implementacion asistente` y `--implementacion flujo`) y una traza por caso. El flujo se midió dos veces: la versión de la #71 y la corregida tras la #72. Las 5 métricas del enunciado, los fallos depurados de cada versión y la conclusión. Apartado 4 |
| **Decisión** | Pesos justificados por el cliente, coherente con la comparativa, registrada como ADR | [`matriz_decision.md`](matriz_decision.md): cada peso con su motivo en Atlántica y su fuente (ATL-INF-006, ATL-OPS-008 §5, ADR-001, ADR-002); cada nota con su evidencia de la comparativa o, si no hay medición, marcada como valoración cualitativa; salida real de `tabla()` y `ranking()`. [`ADR-004`](adr/ADR-004.md), **aceptado y revisado con la segunda medición**: sin framework (3,94 frente a 3,35 y 2,88). Es coherente con la comparativa: reconoce que LangGraph acierta más, es más rápido y hace menos llamadas, y explica que lo que decide es la simplicidad (152 frente a 443 líneas) y la integración con `app.py`, con el cálculo que lo demuestra (un 5 en control daría 3,59). Deja una nueva condición de revisión. Apartado 5 |

### Requisitos del reto 1

| Requisito | Dónde se cumple |
| --- | --- |
| 1. Estado tipado con los campos que comparten los roles | `EstadoFlujo(TypedDict)`: petición, datos, propuesta, correcciones, catálogo consultado, validación, vueltas, solicitud y motivo de fin. `recorrido`, `pasos` y `llamadas_modelo` se acumulan entre nodos con `operator.add` |
| 2. Al menos una arista condicional con máximo de iteraciones | `siguiente`: vuelve al diseñador si hay correcciones y `vueltas < MAX_VUELTAS`, va al preparador si es conforme y termina en otro caso. Hay otras dos aristas condicionales: tras el recopilador y tras el diseñador |
| 3. Cada rol solo tiene las herramientas que necesita | `HERRAMIENTAS_POR_ROL`, con doble barrera: la lista blanca del rol (`autorizar_rol`) y la global de `guardarrailes.autorizar` |
| 4. Las acciones con efectos pasan por confirmación humana | `registrar_solicitud_cambio` con el `confirmador` del `Registro`, `denegar_siempre` por defecto. En el servidor MCP, por *elicitation* |
| 5. Probar el flujo con 3 casos del conjunto dorado y guardar las trazas | Cris: E2-01, E2-03 y E2-04 en `trazas/s10_flujo_*.jsonl`. Además, los 5 casos de la comparativa en `trazas/s10_langgraph_*.jsonl` (#71) y `trazas/s10_langgraph_corregido_*.jsonl` (tras #72) |
| Servidor MCP obligatorio | `mcp/servidor.py` (Alex, #70) |

## 2. El flujo multiagente

```
recopilador ──► diseñador ──► auditor ──┬──► preparador ──► FIN   (conforme)
     │              ▲                   ├──► FIN                  (no conforme tras 2 vueltas, faltan datos o fallo)
     └──► FIN       └── incumplimientos ┘  (como mucho 2 veces)
```

- **Recopilador, sin modelo:** los controles previos de `asistente.py` (inyecciones, datos personales, aplicar cambios y datos que faltan). Si la petición no sirve, el flujo termina sin gastar ninguna llamada.
- **Diseñador, con el modelo:** traduce la petición a módulos del catálogo y devuelve los argumentos de `validar_peticion`, comprobados con `ArgsPeticion`. Si copia precios del catálogo, `quitar_campos_del_catalogo` los quita; si pone la clase de PostgreSQL en `tipo_instancia` o una región que la persona no ha pedido, `ajustar_a_la_peticion` lo corrige antes de validar y lo anota en la traza (#72; las regiones también se reconocen por su nombre, «Irlanda» → `eu-west-1`, #75).
- **Auditor, sin modelo:** llama a `validar_peticion` en código. **La conformidad la decide la política, no un LLM.** En el ejercicio 3 un revisor LLM aprobó a la primera borradores que no citaban la fuente; aquí no hay ese riesgo.
- **Preparador, con el modelo:** redacta el resumen y el plan de marcha atrás y llama a `registrar_solicitud_cambio`, que pide confirmación a la persona.
- **Lo que se reutiliza de `asistente.py`:** el `Registro` con sus contratos, la lista blanca, los límites (`Vigilante`), la respuesta construida por el código (`mensaje_seguro`), el modo degradado y el estado final.

**Ejecución de Cris con el modelo real** (trazas `s10_flujo_*`):

| Caso | Estado | Recorrido | Llamadas al modelo | Segundos |
| --- | --- | --- | ---: | ---: |
| E2-01 | completa, 177 € | recopilador → diseñador → auditor → preparador (la persona no confirma) | 5 | 52 |
| E2-03 | no_conforme | recopilador → diseñador → auditor, **2 vueltas** al diseñador, y fin | 6 | 49 |
| E2-04 | requiere_aprobacion, 755 € | recopilador → diseñador → auditor → preparador (la persona no confirma) | 5 | 54 |

## 3. El servidor MCP

- **Mismo contrato que el agente:** `list_tools` y `call_tool` delegan en el `Registro` de `asistente.py`. Los esquemas, la validación y los mensajes `ERROR: …` son los mismos; si cambia el contrato, cambia en los dos sitios. Con `@servidor.tool()` el SDK habría generado otro modelo desde la firma, que ignora los campos desconocidos.
- **Restricciones:** `extra="forbid"` en todos los argumentos, `Literal` para el entorno y los módulos, patrones para proyecto, centro de coste y región, y `k` entre 1 y 8. Los errores vuelven con `is_error = true`. Las anotaciones MCP marcan las 4 herramientas de lectura como `read_only` e idempotentes.
- **La acción con efectos:** registra solo si hay una validación conforme en la sesión, si el cliente admite *elicitation*, si la persona acepta y marca la casilla, y si la petición no ha cambiado mientras decidía. La persona ve los datos validados, no lo que diga el modelo. El responsable lo fija quien arranca el servidor (`INFRAPILOT_RESPONSABLE`), nunca el modelo.
- **Limitaciones documentadas en [`mcp/README.md`](../mcp/README.md):** hay que confiar en que el cliente pregunte de verdad a una persona; el servidor no tiene los guardarraíles de entrada y salida del agente; y solo funciona por stdio, porque la última validación se guarda en el proceso.

En el proyecto final, MCP es opcional: el agente sigue llamando a sus herramientas directamente, y el servidor queda como evidencia de esta sesión.

## 4. Comparativa: la misma tarea sin framework y con LangGraph

Mismos 5 casos (E2-01, E2-03, E2-04, E2-06 y E2-10), `granite4:micro` con 8.192 de contexto y temperatura 0, mismos límites y el mismo evaluador, al que se añadió `--implementacion` para elegir la versión. Detalle en [`comparativa_frameworks.md`](comparativa_frameworks.md).

| Criterio | Sin framework | LangGraph (#71) | LangGraph tras #72 |
| --- | --- | --- | --- |
| Casos correctos (de 5), por estado final | 4 | 4 | **5** |
| Casos correctos (de 5), estado y coste exactos | 4 | 3 | **5** |
| Latencia media (s) | 125,7 | 83,3 | **40,4** |
| Llamadas al modelo por caso | 2,8 | 4,6 | **2,2** |
| Líneas de código de la orquestación | **152** | 332 | 443 |
| Facilidad para depurar un fallo (1-5) | 4 | 4 | 4 |

- **Sin framework, E2-03:** el modelo copió campos del catálogo en el recurso, recibió un error que decía qué corregir, repitió los mismos argumentos y el control de repeticiones lo paró. Es variación del modelo: el mismo código dio `no_conforme` en la sesión 9.
- **LangGraph #71, E2-06 y E2-10:** el diseñador **inventa recursos** (una base de datos en E2-10, que cobra 114 € en vez de 44 €; una máquina en E2-06), probablemente copiados del ejemplo de su prompt. Además, en E2-06 **la vuelta del auditor cambió la región que pidió la persona** (us-east-1 → eu-south-2) y el estado salió `faltan_datos` en lugar de `no_conforme`.
- **E2-01 sin framework se ejecutó dos veces, y se cuenta.** El primer intento, en frío, tardó 158 s y se cortó por el límite de 120 s ([traza](../trazas/s10_sin_framework_E2-01_en_frio.jsonl), [resultado](../evals/resultados/casos_s10_sin_framework_E2-01_en_frio.json)); con la caché cargada, `completa` en 118 s. Es el mismo arranque en frío del informe de la sesión 9.

**Segunda medición, tras la #72** ([resultados](../evals/resultados/casos_s10_langgraph_corregido.json), trazas `s10_langgraph_corregido_*`):

| Caso | Estado | Coste | Llamadas | Segundos | Ajuste en código del diseñador |
| --- | --- | ---: | ---: | ---: | --- |
| E2-01 | completa ✅ | 177 € | 3 | 64,5 | ninguno |
| E2-03 | no_conforme ✅ | — | 1 | 15,6 | región inventada `eu-south-1` → `eu-south-2` |
| E2-04 | requiere_aprobacion ✅ | 755 € | 3 | 59,2 | región inventada `eu-west-1` → `eu-south-2` |
| E2-06 | no_conforme ✅ | 105 € | 1 | 16,6 | clase `db.t3.medium` de `tipo_instancia` a `clase` |
| E2-10 | completa ✅ | 44 € | 3 | 46,2 | ninguno |

- **Qué se corrigió.** Cris cambió los ejemplos del prompt del diseñador por otros que no coinciden con ningún caso medido, y desaparecieron los recursos inventados. Con eso E2-01 pasó a `faltan_datos` en una medición intermedia: la respuesta en bruto del diseñador, que se añadió a la traza para verlo, ponía la clase de PostgreSQL en `tipo_instancia` y una región que nadie pidió. Son errores de forma, así que se corrigen en código (`ajustar_a_la_peticion`) y cada ajuste queda en la traza.
- **Por qué es más rápido.** En los 5 casos el diseñador acierta a la primera (0 vueltas del auditor) y los no conformes terminan tras una sola llamada al modelo.
- **Lo que queda.** En E2-06 el diseñador añadió Multi-AZ y 30 días de copia sin que se pidieran; el estado es correcto, pero aparece un incumplimiento más («Días de copia en pre: deben ser 7»). Y parte del acierto lo da código que corrige al modelo (3 de 5 casos).

## 5. Matriz de decisión y ADR-004

Fiorella construyó la matriz con su ejercicio 4 (#74) y la revisó con la segunda medición (#76), porque esa medición cumplía la condición de revisión del propio ADR. **Los pesos salen de las necesidades de Atlántica, no de preferencias del equipo:**

| Criterio | Peso | Por qué (resumen de [`matriz_decision.md`](matriz_decision.md)) |
| --- | ---: | --- |
| control | 4 | Las reglas críticas no pueden quedar a criterio del modelo: CAB en producción, sin recursos públicos (ATL-INF-006) y ejecución solo por el pipeline tras aprobación humana (ATL-OPS-008 §5) |
| depuracion | 4 | Las decisiones que llegan al CAB tienen que poder reconstruirse con las trazas |
| simplicidad | 3 | Equipo pequeño que mantiene el sistema: cada dependencia tiene que demostrar una mejora |
| rag | 2 | El RAG ya funciona y está medido (ADR-001) |
| estabilidad | 2 | Despliegue local con el modelo en CPU: un cambio de API cuesta mantenimiento |
| multiagente | 1 | La tarea es acotada y la resuelve un agente con herramientas |
| ecosistema | 1 | Pesa menos que controlar la política, los costes y las trazas |

**Matriz ponderada con la segunda medición** (salida real de `tabla()` y `ranking()`; LangGraph es la versión tras #72):

| Criterio | Peso | Sin framework | LangGraph | LlamaIndex |
| --- | --- | --- | --- | --- |
| simplicidad | 0.18 | 5 | 1 | 3 |
| control | 0.24 | 4 | 4 | 2 |
| depuracion | 0.24 | 4 | 4 | 3 |
| rag | 0.12 | 4 | 3 | 4 |
| multiagente | 0.06 | 2 | 5 | 2 |
| ecosistema | 0.06 | 2 | 5 | 4 |
| estabilidad | 0.12 | 4 | 3 | 3 |
| **Total** | 1.00 | 3.94 | 3.35 | 2.88 |

Ranking: `[('Sin framework', 3.94), ('LangGraph', 3.35), ('LlamaIndex', 2.88)]`. Se recalculó con las mismas funciones del ejercicio 4 y da el mismo resultado.

**Qué cambió respecto a la primera versión** (4,18 / 3,29 / 2,88): con la segunda medición, el control queda empatado a 4. LangGraph acierta 5 de 5 con el coste exacto, pero necesita código que corrija al diseñador y en E2-06 añadió opciones no pedidas; Sin framework acierta 4 de 5. La simplicidad de LangGraph baja de 2 a 1, porque la orquestación pasó de 332 a 443 líneas, frente a 152.

**Decisión ([ADR-004](adr/ADR-004.md), aceptado y revisado):** el agente activo de InfraPilot sigue **sin framework**. La condición de revisión de la primera versión se cumplió (LangGraph llegó a 5 de 5 con costes exactos, más rápido y con menos llamadas), y el equipo la trató como lo que era: **un aviso para volver a evaluar, no un cambio automático**. Con estos pesos, aunque LangGraph sacara un 5 en control sumaría 3,59 (61/17), menos que 3,94: **lo que decide es la simplicidad** (443 frente a 152 líneas) **y que el flujo no está conectado a `app.py`**, no el acierto en los casos. LlamaIndex no se elige: solo se probó con el ejemplo de RAG, y su prompt por defecto no cita ni se abstiene, dos requisitos de nuestro RAG (ADR-003). La combinación de los dos frameworks no se midió. **Nueva condición de revisión:** que, en una nueva ejecución, LangGraph mantenga 5 de 5 con coste exacto sin añadir recursos ni opciones no pedidos en ningún caso, idealmente también con otros casos del conjunto dorado; entonces se repite la comparación, se recalcula la matriz y se evalúa la integración en `app.py`.

## 6. Checklist del Hito 3

| Elemento del Hito 3 | Dónde está |
| --- | --- |
| Especificación del agente | [`especificacion_agente.md`](especificacion_agente.md): tarea, 7 estados finales, herramientas, límites, guardarraíles por capa y los 12 casos (sesiones 8 y 9) |
| Trazas y registro de errores | [`registro_errores.md`](registro_errores.md) (sesión 8), las trazas de cada medición en [`trazas/`](../trazas/) y los resultados en [`evals/resultados/`](../evals/resultados/). En la sesión 10: `s10_flujo_*`, `s10_sin_framework_*`, `s10_langgraph_*` y `s10_langgraph_corregido_*` |
| Herramientas con contrato y pruebas | [`contrato_herramientas.md`](contrato_herramientas.md) con las 5 fichas e [informe de la sesión 9](informe_sesion_09.md). **189 pruebas en verde** (`pytest tests`), 76 de ellas de esta sesión (41 del servidor MCP y 35 del flujo) |
| Flujo multiagente | [`agente/flujo.py`](../agente/flujo.py) (apartado 2) |
| Selección de framework | [`comparativa_frameworks.md`](comparativa_frameworks.md), [`matriz_decision.md`](matriz_decision.md) y [`adr/ADR-004.md`](adr/ADR-004.md) (apartados 4 y 5) |

## 7. Limitaciones

- **Una ejecución por caso y 5 casos por versión.** Con este tamaño, un caso es un 20 %: el fallo de E2-03 sin framework no apareció en las mediciones de la sesión 9, con el mismo código.
- **El límite de 120 s es por petición, también en el flujo.** En la primera medición, en E2-01 el flujo había validado la petición a los 74 s, pero el preparador se cortó antes de registrar. Tras la #72 cabe con margen (65 s), porque el diseñador acierta a la primera.
- **Las correcciones del flujo se hicieron mirando estos mismos 5 casos.** Los ejemplos nuevos del prompt no coinciden con ninguno, pero la segunda medición no es una prueba independiente: habría que repetirla con otros casos del conjunto dorado. Además, parte del acierto lo da código que corrige al diseñador (3 de 5 casos), y en E2-06 todavía añadió opciones que nadie pidió.
- **El arranque en frío sigue sin caber en 120 s** en CPU (158 s sin framework). En el servidor del curso, con GPU, no pasaría.
- **LlamaIndex no se midió con la tarea de InfraPilot.** Nuestra tarea es validar y calcular con herramientas, no recuperar; el ejemplo `02_llamaindex_rag.py` se ejecutó en los ejercicios individuales.
- **El servidor MCP no ve la petición original ni tiene los guardarraíles de entrada y salida:** le corresponden al cliente (ver [`mcp/README.md`](../mcp/README.md)).
