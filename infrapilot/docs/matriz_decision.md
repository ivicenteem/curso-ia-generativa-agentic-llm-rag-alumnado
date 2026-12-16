# Matriz de decisión tecnológica · InfraPilot

> Sesión 10. Los pesos reflejan las restricciones de Atlántica. Las puntuaciones y el ranking quedan pendientes de la comparativa medida: no se asignan notas por preferencia ni se usan los valores ilustrativos del ejercicio.

## 1. Opciones

| Opción | Descripción breve |
| --- | --- |
| Sin framework | Mantener el agente ReAct, el RAG y las herramientas propias de InfraPilot. |
| LangGraph | Usar LangGraph para orquestar el flujo y su estado; conservar las herramientas existentes. |
| LlamaIndex | Usar LlamaIndex para la recuperación/RAG; integrar el agente y las herramientas existentes. |
| Combinación: LangGraph + LlamaIndex | LangGraph para orquestación y LlamaIndex para RAG. Se incluye como posibilidad, no como recomendación: añade dos dependencias y no hay medición que demuestre que compense. |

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

Pendiente. La comparativa de frameworks no tiene tarea, cinco casos, resultados ni mediciones rellenadas. No se asignan puntuaciones hasta que Iñaki publique [`comparativa_frameworks.md`](comparativa_frameworks.md); cada nota deberá citar allí evidencia de casos correctos, latencia, llamadas al modelo, líneas de código o facilidad para depurar.

| Criterio | Sin framework | LangGraph | LlamaIndex | LangGraph + LlamaIndex | Evidencia (comparativa) |
| --- | --- | --- | --- | --- | --- |
| simplicidad | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |
| control | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |
| depuracion | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |
| rag | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |
| multiagente | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |
| ecosistema | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |
| estabilidad | Pendiente | Pendiente | Pendiente | Pendiente | Comparativa pendiente |

## 4. Matriz ponderada

Pendiente: las funciones del ejercicio ya están implementadas, pero el script ejecuta `OPCIONES_EJEMPLO`, cuyos valores son ilustrativos y no están respaldados por la comparativa. Su salida real no se pega aquí ni se presenta como decisión. La salida final de `tabla(opciones, pesos)` y `ranking(opciones, pesos)` se añadirá cuando existan puntuaciones con evidencia comparativa.

## 5. Decisión

| Elemento | Valor |
| --- | --- |
| Opción elegida | Sin framework, como línea base provisional; se difiere la selección definitiva hasta medir las alternativas. |
| ADR | [`docs/adr/ADR-004.md`](adr/ADR-004.md) |
| Qué haría cambiar la decisión | La comparativa reproducible de cinco casos, con resultados correctos, latencia, llamadas al modelo, líneas y depuración por alternativa, seguida de la matriz calculada. |

La línea base no implica que la opción sin framework haya ganado la comparativa: refleja que el RAG y el agente actuales ya están implementados y que todavía no existe evidencia medida de una mejora que justifique migrar.
