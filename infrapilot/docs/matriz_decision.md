# Matriz de decisión tecnológica · InfraPilot

> Sesión 10. La selección prioriza control, auditabilidad y mantenimiento para Atlántica. Las mediciones de Sin framework y LangGraph son las comunicadas por Iñaki para la comparativa; LlamaIndex se puntúa cualitativamente con el ejemplo real, no con la tarea del equipo.

## 1. Opciones

| Opción | Descripción breve |
| --- | --- |
| Sin framework | Mantener el agente ReAct, el RAG y las herramientas propias de InfraPilot. |
| LangGraph | Usar LangGraph para orquestar el flujo y su estado; conservar las herramientas existentes. |
| LlamaIndex | Usar LlamaIndex para la recuperación/RAG; integrar el agente y las herramientas existentes. |
| Combinación: LangGraph + LlamaIndex | Considerada, pero no puntuada ni elegida: no hay una implementación combinada medida y añade dos frameworks a un equipo pequeño. |

## 2. Pesos y su justificación

Pesos enteros de entrada al ejercicio; suma: 17. El ejercicio los normaliza antes de ponderar.

| Criterio | Peso | Por qué pesa esto en Atlántica |
| --- | ---: | --- |
| simplicidad | 3 | El equipo es pequeño y debe mantener el sistema. El agente, las herramientas y el RAG ya existen; sumar dependencias necesita aportar una mejora demostrada. |
| control | 4 | Las reglas críticas no pueden quedar a criterio del modelo: ATL-INF-006 exige CAB para producción y prohíbe recursos públicos; ATL-OPS-008 §5 reserva la ejecución al pipeline tras aprobación humana. Los costes y la conformidad se calculan/validan con herramientas deterministas, no con texto generado ([ADR-002](adr/ADR-002.md)). |
| depuracion | 4 | Las decisiones que afectan al CAB deben poder reconstruirse y revisarse. El equipo conserva trazas JSONL por paso, también al activar guardarraíles, y ya depura fallos siguiendo esas trazas ([informe de sesión 8](informe_sesion_08.md), [medición de sesión 9](medicion_s09.md)). |
| rag | 2 | El RAG ya funciona con las cinco fuentes normativas: el corpus está medido y las decisiones de fuente y troceado están aceptadas ([arquitectura RAG](arquitectura_rag.md), [ADR-001](adr/ADR-001.md), [ADR-002](adr/ADR-002.md)). Se valora integración/mantenimiento, no rehacerlo por novedad. |
| multiagente | 1 | La tarea medida es acotada y actualmente la resuelve un agente con herramientas. No hay un requisito de negocio que justifique priorizar varios agentes. |
| ecosistema | 1 | Las integraciones y la documentación pueden ayudar, pero para el equipo pequeño pesan menos que controlar políticas, costes y trazas con el despliegue local. |
| estabilidad | 2 | La solución debe seguir siendo mantenible en el entorno local con modelo en CPU. Un cambio de API o dependencias aumenta el coste operativo del equipo ([ADR-002](adr/ADR-002.md)). |

Las reglas de política citadas aquí proceden del corpus: [`06_politica_infraestructura_cloud.md`](../../datos/atlantica/documentos/06_politica_infraestructura_cloud.md) §§4, 7 y 8; [`08_procedimiento_gestion_cambios.md`](../../datos/atlantica/documentos/08_procedimiento_gestion_cambios.md) §5; y [`03_politica_uso_ia.md`](../../datos/atlantica/documentos/03_politica_uso_ia.md) §2.

## 3. Puntuaciones (1 a 5) y evidencia

Los valores comparativos son los comunicados por Iñaki el 16/12 y se incorporarán en [`comparativa_frameworks.md`](comparativa_frameworks.md) §2 con su PR. Las notas no son mediciones nuevas. El ejemplo LlamaIndex no ejecuta la misma tarea; sus notas se apoyan en [`02_llamaindex_rag.py`](../../sesion_10_multiagente_frameworks/ejemplos/02_llamaindex_rag.py) y en [RESPUESTAS_10.md](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/blob/fiorella_ejercicios/sesion_10_multiagente_frameworks/ejercicios/RESPUESTAS_10.md). La combinación se deja fuera del ranking porque no se probó.

| Criterio | Sin framework | LangGraph | LlamaIndex | Evidencia |
| --- | ---: | ---: | ---: | --- |
| simplicidad | 5 | 2 | 3 | Comparativa §2: 152 líneas y 2,8 llamadas frente a 332 líneas y 4,6 llamadas. LlamaIndex genera 98 nodos desde 12 documentos con valores por defecto: menos código visible, pero más decisiones implícitas (ejemplo 02 y RESPUESTAS_10). |
| control | 5 | 3 | 2 | Comparativa §2: 4/5 casos con coste exacto frente a 3/5. El prompt predeterminado de LlamaIndex no exige citas ni abstención, y su respuesta real no citó en el texto (RESPUESTAS_10). |
| depuracion | 4 | 4 | 3 | Comparativa §2: ambos obtienen 4/5 en facilidad para depurar. En LlamaIndex se pueden inspeccionar los tres nodos recuperados y sus similitudes; no se midió depuración de la tarea del equipo (RESPUESTAS_10). |
| rag | 4 | 3 | 4 | El RAG propio de Sin framework está medido ([ADR-001](adr/ADR-001.md), [arquitectura RAG](arquitectura_rag.md)); LangGraph solo reutiliza ese RAG y no aporta uno propio ([flujo](../agente/flujo.py)). LlamaIndex respondió correctamente el ejemplo real y recuperó la sección correcta en primer lugar (similitud 0,612), aunque no se midió con la tarea del equipo (RESPUESTAS_10). |
| multiagente | 2 | 5 | 2 | LangGraph modela roles y ciclos explícitos; el flujo experimental está en [`agente/flujo.py`](../agente/flujo.py). El ejemplo LlamaIndex ejecuta una consulta RAG, no una coordinación multiagente ([README sesión 10](../../sesion_10_multiagente_frameworks/README.md) §§10.4-10.5; RESPUESTAS_10). |
| ecosistema | 2 | 5 | 4 | Valoración cualitativa: el README documenta las integraciones de LangGraph y los lectores, índices y recuperadores de LlamaIndex; no es una métrica de la comparativa ([README sesión 10](../../sesion_10_multiagente_frameworks/README.md) §§10.4-10.5). |
| estabilidad | 4 | 3 | 3 | Valoración cualitativa: la comparativa no mide estabilidad de API. El laboratorio advierte que las APIs de frameworks cambian rápido; mantener la implementación propia evita añadir esas dependencias ([README de ejercicios](../../sesion_10_multiagente_frameworks/ejercicios/README.md), apartado inicial). |

Las métricas comparativas son: Sin framework, **4/5**, coste exacto, **125,7 s**, **2,8** llamadas/caso, **152** líneas y depuración **4/5**; LangGraph, **3/5**, **83,3 s**, **4,6** llamadas/caso, **332** líneas y depuración **4/5**. Sin framework tarda 42,4 s más, pero acierta un caso más, calcula el coste exacto, usa 1,8 llamadas menos y requiere 180 líneas menos.

## 4. Matriz ponderada

Salida real de `tabla(opciones, pesos)` y `ranking(opciones, pesos)` con las siete puntuaciones anteriores. La opción combinada no se pasó al ejercicio porque no se midió.

```text
| Criterio | Peso | Sin framework | LangGraph | LlamaIndex |
| --- | --- | --- | --- | --- |
| simplicidad | 0.18 | 5 | 2 | 3 |
| control | 0.24 | 5 | 3 | 2 |
| depuracion | 0.24 | 4 | 4 | 3 |
| rag | 0.12 | 4 | 3 | 4 |
| multiagente | 0.06 | 2 | 5 | 2 |
| ecosistema | 0.06 | 2 | 5 | 4 |
| estabilidad | 0.12 | 4 | 3 | 3 |
| **Total** | 1.00 | 4.18 | 3.29 | 2.88 |

Ranking: [('Sin framework', 4.18), ('LangGraph', 3.29), ('LlamaIndex', 2.88)]
```

Los pesos visibles suman 1,02 por el redondeo a dos decimales. El ejercicio calcula con los pesos normalizados a cuatro decimales (suma 0,9999 en este caso por redondeo); la fila total muestra 1,00 conforme al formato solicitado.

## 5. Decisión

| Elemento | Valor |
| --- | --- |
| Opción elegida | Sin framework. Obtiene 4,18, frente a 3,29 de LangGraph y 2,88 de LlamaIndex. |
| ADR | [`docs/adr/ADR-004.md`](adr/ADR-004.md) |
| Qué haría cambiar la decisión | Repetir la evaluación si cambia el flujo/modelo o si la latencia medida incumple el objetivo operativo. Reconsiderar LangGraph si en los mismos cinco casos alcanza al menos 4/5 con coste exacto y conserva su ventaja de latencia sin aumentar las llamadas. |

La combinación LangGraph + LlamaIndex no se recomienda: el equipo pequeño no necesita dos frameworks para mantener el RAG existente y no hay una medición que justifique el coste adicional.
