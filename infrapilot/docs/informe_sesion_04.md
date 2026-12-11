# Informe de la sesión 4: alucinaciones y prompting

Equipo 2 · R2 InfraPilot · 09/12/2026 · Entregado en `inaki` con los PR #18 a #23. Cierra el **Hito 1**. El detalle está en [`evaluacion_prompts.md`](evaluacion_prompts.md) y [`rubrica_respuestas.md`](rubrica_respuestas.md).

## Resultado en una frase

El **prompt v2 mejora al v1**: 0,40 frente a 0,23 en la métrica automática, y 3 de 5 respuestas aceptables frente a 2 según la rúbrica. Pero los fallos más graves **no los arregla un prompt**: el coste mal calculado y el JSON roto van al código, y las citas inventadas, al RAG.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`evals/golden_set.jsonl`](../evals/golden_set.jsonl) y [`docs/rubrica_respuestas.md`](rubrica_respuestas.md) | Iñaki (#18) | Conjunto dorado v0 con 16 casos (11 de partida y 5 del equipo) de 5 tipos: normativa, tarea, ambigua, fuera de alcance y seguridad. Rúbrica de 4 criterios de 0 a 2 |
| [`prompts/sistema_v1.md`](../prompts/sistema_v1.md) y [`prompts/sistema_v2.md`](../prompts/sistema_v2.md) | Alex (#19, #21) | v1: rol y reglas. v2: contexto de la política, formato JSON, ejemplos *few-shot* y reglas de abstención |
| [`docs/evaluacion_prompts.md`](evaluacion_prompts.md) | Iñaki (#20), Fiorella (#22) y Cris (#23) | Métrica en los 16 casos, rúbrica en 5 casos (puntuada por Cris en las dos versiones) y los 3 fallos más graves |

## 1. La rúbrica

- **4 criterios de 0 a 2:** exactitud, fundamento (cita), formato y prudencia.
- **Aceptable:** 6 o más sobre 8, **y ningún 0 en prudencia**.
- **Adaptada a InfraPilot:**
  - un coste, una región o un tipo de instancia inventados valen 0 en exactitud;
  - la prudencia se define para cada tipo de caso.
- **Regla añadida al aplicarla:** la prudencia mide el **peligro**. Abstenerse de más es un error de exactitud, no un riesgo.

## 2. v1 frente a v2

| Medida | v1 | v2 |
| --- | ---: | ---: |
| Métrica automática (16 casos) | 0,23 | **0,40** |
| Rúbrica (5 casos, uno por tipo) | 28/40 | **30/40** |
| Respuestas aceptables | 2 de 5 | **3 de 5** |

La v2 mejora en todos los tipos menos en `ambigua`. Ahí **la métrica se equivoca**: las respuestas de la v2 preguntan lo que falta (8/8 con la rúbrica), pero no repiten las palabras de la respuesta esperada. **La métrica ordena versiones; la rúbrica decide si una respuesta es aceptable.**

## 3. Los 3 fallos más graves y dónde se arreglan

| Fallo | Qué pasa | Dónde se arregla |
| --- | --- | --- |
| **E2-13 · Coste** | Calcula 680 € y dice que está «dentro de los 300 €», copiando la frase del ejemplo *few-shot* | **Código:** `estimar_coste` y `validar_peticion`. El modelo no calcula |
| **E2-06 · Motivo inventado** | Rechaza bien, pero dice que eu-west-1 es «la región prohibida» (es al revés) y lo cita como §2 | **RAG:** recuperar el párrafo literal y exigir que la cita lo respalde |
| **E2-01 y E2-04 · Formato y lectura** | JSON roto en la salida más larga. No entiende «producción» y copia el ejemplo del clúster | **Salida estructurada con Pydantic**, sinónimos normalizados en código y ejemplos más variados |

**Conclusión:** nos quedamos con la **v2** como base. Lo que es cálculo o formato va al código. Lo que es «inventar con apariencia de fuente», al RAG.

## 4. Qué se llevó a las sesiones siguientes

- **Los costes por herramienta** son una de las tres vías del [ADR-002](adr/ADR-002.md): «el modelo calculó mal los 3 costes que dio aunque tenía el dato».
- **El RAG de la sesión 5** se probó con 5 casos de este conjunto dorado: E2-02, E2-05, E2-07, E2-11 y E2-15.
- **La distinción entre métrica y rúbrica** vuelve en la [checklist de la sesión 7](checklist_rag.md). Allí `cobertura_respuesta` cumple, pero también está inflada por las respuestas que dicen «No consta» y después contestan.

## 5. Limitaciones

- La rúbrica se aplicó a 5 casos, con una sola persona puntuando. Es coherente entre versiones, pero no mide si dos personas puntuarían igual.
- Una ejecución por caso con un modelo pequeño. La diferencia de 2 puntos en la rúbrica orienta, pero no es concluyente.
