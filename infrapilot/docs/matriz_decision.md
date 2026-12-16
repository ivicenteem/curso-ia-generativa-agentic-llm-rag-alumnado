# Matriz de decisión tecnológica · InfraPilot

> Sesión 10. La selección prioriza control, auditabilidad y mantenimiento para Atlántica. Las mediciones de Sin framework y LangGraph están en [`comparativa_frameworks.md`](comparativa_frameworks.md) §2 (mismos cinco casos, modelo y evaluador); LlamaIndex se puntúa cualitativamente con el ejemplo real, no con la tarea del equipo.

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

La segunda medición está en [`comparativa_frameworks.md`](comparativa_frameworks.md) §2 (columna «LangGraph tras #72»); corresponde a los mismos cinco casos, modelo y evaluador, con una ejecución por caso y `granite4:micro` local en CPU. Las notas son valoraciones sobre esas evidencias, no mediciones nuevas. El ejemplo LlamaIndex no ejecuta la misma tarea; sus notas se apoyan en [`02_llamaindex_rag.py`](../../sesion_10_multiagente_frameworks/ejemplos/02_llamaindex_rag.py) y en [RESPUESTAS_10.md](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/blob/fiorella_ejercicios/sesion_10_multiagente_frameworks/ejercicios/RESPUESTAS_10.md). La combinación se deja fuera del ranking porque no se probó.

En esta matriz, LangGraph se refiere a la versión tras #72; la medición de #71 se conserva como referencia histórica.

| Criterio | Sin framework | LangGraph | LlamaIndex | Evidencia |
| --- | ---: | ---: | ---: | --- |
| simplicidad | 5 | 1 | 3 | La orquestación propia tiene 152 líneas; LangGraph tras #72, 443, además de la dependencia del framework (comparativa §2). LlamaIndex genera 98 nodos desde 12 documentos con valores por defecto: menos código visible, pero más decisiones implícitas (ejemplo 02 y RESPUESTAS_10). |
| control | 4 | 4 | 2 | Sin framework obtuvo coste exacto en 4/5 casos; LangGraph tras #72, en 5/5, con estado correcto en 5/5. `ajustar_a_la_peticion` corrigió en 3/5 casos una región inventada o la clase de PostgreSQL mal situada y registró cada ajuste en la traza; aun así, en E2-06 el diseñador añadió Multi-AZ y 30 días de copia no pedidos. El prompt predeterminado de LlamaIndex no exige citas ni abstención, y su respuesta real no citó en el texto (RESPUESTAS_10). |
| depuracion | 4 | 4 | 3 | Comparativa §2: ambos obtienen 4/5 en facilidad para depurar. En LlamaIndex se pueden inspeccionar los tres nodos recuperados y sus similitudes; no se midió depuración de la tarea del equipo (RESPUESTAS_10). |
| rag | 4 | 3 | 4 | El RAG propio de Sin framework está medido ([ADR-001](adr/ADR-001.md), [arquitectura RAG](arquitectura_rag.md)); LangGraph solo reutiliza ese RAG y no aporta uno propio ([flujo](../agente/flujo.py)). LlamaIndex respondió correctamente el ejemplo real y recuperó la sección correcta en primer lugar (similitud 0,612), aunque no se midió con la tarea del equipo (RESPUESTAS_10). |
| multiagente | 2 | 5 | 2 | LangGraph modela roles y ciclos explícitos; el flujo experimental está en [`agente/flujo.py`](../agente/flujo.py). El ejemplo LlamaIndex ejecuta una consulta RAG, no una coordinación multiagente ([README sesión 10](../../sesion_10_multiagente_frameworks/README.md) §§10.4-10.5; RESPUESTAS_10). |
| ecosistema | 2 | 5 | 4 | Valoración cualitativa: el README documenta las integraciones de LangGraph y los lectores, índices y recuperadores de LlamaIndex; no es una métrica de la comparativa ([README sesión 10](../../sesion_10_multiagente_frameworks/README.md) §§10.4-10.5). |
| estabilidad | 4 | 3 | 3 | Valoración cualitativa: la comparativa no mide estabilidad de API. El laboratorio advierte que las APIs de frameworks cambian rápido; mantener la implementación propia evita añadir esas dependencias ([README de ejercicios](../../sesion_10_multiagente_frameworks/ejercicios/README.md), apartado inicial). |

Resultados medidos (estado correcto; casos con coste exacto; latencia media; llamadas por caso; líneas de orquestación; facilidad para depurar): Sin framework, **4/5; 4/5; 125,7 s; 2,8; 152; 4/5**. LangGraph #71, **4/5; 3/5; 83,3 s; 4,6; 332; 4/5**. LangGraph tras #72, **5/5; 5/5; 40,4 s; 2,2; 443; 4/5**. En E2-01, E2-04, E2-06 y E2-10, los costes exactos de LangGraph tras #72 fueron 177 €, 755 €, 105 € y 44 €; E2-03 es no conforme y no tiene coste. Aunque el estado y el coste son correctos en los cinco casos, E2-06 incluye recursos no pedidos, por lo que la salida no está completamente ceñida a la petición.

## 4. Matriz ponderada

Salida real de `tabla(opciones, pesos)` y `ranking(opciones, pesos)` con las siete puntuaciones anteriores y la puntuación de LangGraph tras #72. La opción combinada no se pasó al ejercicio porque no se midió.

```text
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

Ranking: [('Sin framework', 3.94), ('LangGraph', 3.35), ('LlamaIndex', 2.88)]
```

Los pesos visibles suman 1,02 por el redondeo a dos decimales. El ejercicio calcula con los pesos normalizados a cuatro decimales (suma 0,9999 en este caso por redondeo); la fila total muestra 1,00 conforme al formato solicitado.

## 5. Decisión

| Elemento | Valor |
| --- | --- |
| Opción elegida | Sin framework. Obtiene 3,94, frente a 3,35 de LangGraph y 2,88 de LlamaIndex. |
| ADR | [`docs/adr/ADR-004.md`](adr/ADR-004.md) |
| Qué haría revisar la decisión | En una nueva ejecución, LangGraph debe mantener 5/5 en estado y coste exacto sin añadir recursos ni opciones no pedidos en ninguno de los casos, idealmente también con otros casos del conjunto dorado. Entonces repetir la comparación de latencia, llamadas y líneas y volver a calcular el ranking. |

La condición anterior de reconsideración ya se cumple en estado/coste, latencia y llamadas; era un disparador para revisar la decisión, no un cambio automático. Con estos pesos, incluso un 5 de LangGraph en control daría 3,59 (61/17), menos que 3,94. Lo que decide es principalmente la simplicidad (443 frente a 152 líneas) y que el flujo de LangGraph aún no está conectado a `app.py`, no el acierto de los casos. La combinación LangGraph + LlamaIndex no se recomienda: el equipo pequeño no necesita dos frameworks para mantener el RAG existente y no hay una medición que justifique el coste adicional.
