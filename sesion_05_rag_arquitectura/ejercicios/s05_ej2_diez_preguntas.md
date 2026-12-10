# Sesión 5 · Ejercicio 2: el RAG mínimo con 10 preguntas

- **Fecha:** 2026-12-09
- **Modelos:** granite4:micro (chat, temperatura 0) y embeddinggemma (embeddings), en Ollama local
- **Índice:** 12 documentos troceados por secciones, 76 trozos, k = 3
- **Preguntas:** 10 de `datos/atlantica/evaluacion/preguntas_rag.jsonl`. Siete son de los documentos de nuestro reto (06, 07 y 08). Las otras tres son de control: Q01 es fácil; Q09 pregunta por el Comité de IA y puede confundirse con el CAB; Q29 no tiene respuesta en los documentos.

## Resultados

En la columna «Recuperación» el número indica la posición del trozo correcto entre los 3 recuperados.

| Id | Pregunta | Recuperación | Respuesta | Cita | Tipo de fallo |
| --- | --- | :-: | :-: | --- | --- |
| Q01 | Días de vacaciones al año | ✅ 1.º | ✅ 25 días laborables | ✅ [1] Vacaciones | — |
| Q09 | Cuándo se reúne el Comité de IA | ✅ 1.º (el CAB entra 3.º) | ✅ Primer martes de cada mes | ✅ [1] | — |
| Q16 | Región de la infraestructura principal | ✅ 1.º | ✅ eu-south-2 (España) | ❌ cita [2] «1. Alcance», pero el dato está en [1] «2. Regiones» | Generación (cita) |
| Q17 | Etiquetas obligatorias | ✅ 1.º | ✅ Las 4 etiquetas | ⚠️ cita [1] [2] [3]; la [3] («Entornos y nombres») sobra | Generación (cita de más) |
| Q18 | Días de copia de la base de datos en pro | ✅ 1.º | ⚠️ 30 días, correcto, pero no dice Multi-AZ | ❌ cita [2], la política de seguridad, que dice **35 días** para las copias en general | Generación (cita) |
| Q19 | Versión de postgres_gestionado | ⚠️ 2.º (por detrás de 06 §6) | ✅ v3.1.0 | ❌ sin cita | Generación (no cita) |
| Q20 | Coste mensual de una m6i.large | ✅ 1.º | ✅ 85 € | ❌ sin cita | Generación (no cita) |
| Q21 | Cuándo se reúne el CAB y plazo de solicitudes | ✅ 1.º | ✅ Jueves 10:00; antes del martes 14:00 | ❌ sin cita | Generación (no cita) |
| Q22 | Ventanas de cambio en producción | ✅ 1.º | ✅ Martes y jueves de 22:00 a 02:00, y además menciona el cierre de año | ✅ [1] | — |
| Q29 | Precio de la licencia de Faro-IA | — (no hay fuente) | ✅ «No consta en la documentación» | — (no hay nada que citar, y no cita nada) | — |

**Resumen**

Q29 no tiene fuente, así que cuenta solo para la abstención. Las demás filas se calculan sobre las **9 preguntas con respuesta en los documentos**.

| Qué se mide | Resultado |
| --- | --- |
| Recuperación: trozo correcto entre los 3 | **9 de 9**; 8 en 1.ª posición y 1 en 2.ª (Q19) |
| Respuesta correcta y completa | **8 de 9**; Q18 es correcta pero incompleta (no dice Multi-AZ) |
| Cita exacta | **3 de 9** (Q01, Q09 y Q22). Q17 cita bien pero añade una de más; Q16 y Q18 citan el fragmento equivocado; Q19, Q20 y Q21 no citan |
| Abstención | **1 de 1**: Q29 se abstiene bien. En la prueba del propio ejercicio también se abstuvo ante «presupuesto de Faro 2.0» |

**Repetibilidad:** se ejecutó dos veces, con una sola búsqueda por pregunta: los fragmentos anotados son exactamente los [1], [2] y [3] que vio el modelo. Con temperatura 0, las dos ejecuciones dieron **los mismos trozos, las mismas respuestas y las mismas citas** en las 10 preguntas. Los fallos de cita no son mala suerte: se repiten.

## Fallos de recuperación frente a fallos de generación

- **La recuperación funciona bien.** El troceado por secciones con el título del documento y de la sección dentro del trozo hace que los embeddings encuentren la sección correcta casi siempre en 1.ª posición. El único caso dudoso es Q19: la sección de la política sobre bases de datos (06 §6) se parece más a la pregunta que la ficha del módulo. La ficha entra 2.ª, y bastó para responder.
- **Todos los fallos son de generación y son de citas, no de contenido.** El modelo acierta el dato, pero:
  - **No cita** (Q19, Q20 y Q21): responde bien y se olvida de la instrucción de citar con [n].
  - **Cita el fragmento equivocado** (Q16 y Q18). Es lo más peligroso. En Q18, la cita lleva a un documento que dice **otra cifra** (35 días). Quien compruebe la fuente encontrará un dato que contradice la respuesta, o peor, se quedará con el 35.
- **Por qué creo que pasa:** granite4:micro es un modelo pequeño. Saca bien el dato del contexto, pero no lleva bien la cuenta de en qué fragmento estaba. Las citas son una tarea aparte, y es la que primero falla.

## Ideas para nuestro reto (InfraPilot)

1. **Comprobar las citas en código:** cada cifra de la respuesta debe aparecer en el fragmento citado. Si no aparece, se marca para revisión. Lo de Q18 se habría detectado.
2. **Respuesta sin citas = respuesta incompleta.** Si `fuentes_citadas` sale vacía y no es una abstención, se reintenta o se avisa.
3. **Precisión de recuperación muy alta con k = 3.** Antes de cambiar el troceado o el modelo de embeddings, conviene mejorar la generación: el prompt, un ejemplo de cita, o un modelo algo mayor para responder.
4. **Esto conecta con el Fallo 2 de la Práctica 4 (E2-06):** allí el modelo citaba ATL-INF-006 §2 pero le daba la vuelta a la norma. El RAG trae el texto correcto, pero **no garantiza que la cita sea correcta**. Hay que verificarla.
