# Revisión cruzada · Práctica 5

Equipo 2 · Reto R2 InfraPilot

La revisión sigue el orden 1 → 2 → 3 → 1:

- **damos** la revisión al **equipo 3** (R3 PMO Copilot);
- **recibimos** la del **equipo 1** (R1 DevAssist).

Cada revisión tiene tres comentarios: un acierto, un riesgo y una pregunta.

| Revisión | Equipo | Material revisado | Estado |
| --- | --- | --- | --- |
| Damos | Equipo 3 · R3 PMO Copilot | `arquitectura_rag.md` y ADR-001, ADR-002 y ADR-003 de su rama `equipo-manuel` | Enviada y respondida el 10/12/2026 |
| Recibimos | Equipo 1 · R1 DevAssist | Nuestra [`arquitectura_rag.md`](arquitectura_rag.md) y los ADR de [`adr/`](adr/) | Recibida, respondida y cerrada el 10/12/2026 ([issue #34](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/issues/34)) |

## 1. Revisión que damos al equipo 3

Material revisado:

- [Arquitectura](https://github.com/Manueehh/curso-ia-generativa-agentic-llm-rag-alumnado/blob/equipo-manuel/equipos/plantilla_proyecto/docs/arquitectura_rag.md)
- [ADR](https://github.com/Manueehh/curso-ia-generativa-agentic-llm-rag-alumnado/tree/equipo-manuel/equipos/plantilla_proyecto/docs/adr)

Su repositorio no tiene las issues activadas, así que, como ellos mismos propusieron, se lo enviamos por mensaje para que lo copien en su `docs/revision_cruzada.md`.

Nos pidieron opinión sobre tres puntos y los respondemos dentro de los comentarios:

| Lo que preguntaron | Dónde lo respondemos |
| --- | --- |
| ¿Convence llevar el backlog por herramienta y no por RAG (ADR-002)? | Acierto |
| ¿Cómo resolver el conflicto entre fuentes de distinta fecha (sprint 22)? | Riesgo |
| ¿Está bien justificado descartar el umbral de similitud (ADR-003)? | Acierto |

### ✅ Acierto: la abstención se decide con datos (ADR-003)

Descartar el umbral de similitud está muy bien justificado. Han medido que E3-10, que está fuera de alcance, tiene un coseno de 0,535, más alto que 10 de las 11 preguntas respondibles. Con eso, cualquier umbral rechazaría el 91 % de las preguntas buenas.

Nuestros datos van en la misma línea. En el ejercicio 2 de la sesión 5, con los 12 documentos de Atlántica:

- la recuperación acertó en 10 de 10 preguntas;
- el modelo se abstuvo **sin motivo** en una pregunta cuya sección correcta («3. Reglas de uso» de ATL-IA-003) estaba entre los fragmentos.

Es decir, la abstención falla en la generación, no en la similitud, así que **sí, está bien justificado**. También nos convence el ADR-002: los datos estructurados van por herramienta y las reglas breves en contexto fijo.

### ⚠️ Riesgo: el backlog no resuelve E3-07 (ADR-001 y ADR-002)

Los ADR-001 y 002 dicen que el conflicto de E3-07 se resuelve sacando las cifras vivas con `consultar_backlog`. Pero `datos/atlantica/proyectos/backlog.json` **no cuadra con ninguna de las dos fuentes**:

| Fuente | Puntos del sprint 22 |
| --- | --- |
| Informe del 20/11, §3 | 18 de 34, a mitad de sprint |
| Acta del 24/11 | 30 de 34, al cierre |
| `backlog.json`: FARO-133 (8), FARO-134 (5), FARO-140 (3) y FARO-141 (2) | 18 comprometidos, de los que solo 3 están «Hecho» |

Además, FARO-142 aparece en el sprint 23 con 5 puntos, aunque el acta del 24/11 dice que «las 4 que faltan» son FARO-142.

Si la herramienta suma desde ese JSON, el asistente dirá con seguridad «3 de 18», que es una tercera cifra distinta, y **con apariencia de dato fiable** porque sale de código. Para el conflicto de fechas proponemos tres cosas:

1. Tomar como fuente de verdad del **cierre** de un sprint el acta de cierre más reciente, no el backlog, que es una foto del estado actual.
2. Cuando dos fuentes den cifras distintas, mostrar las dos con su fecha («18 de 34 a mitad de sprint según el informe del 20/11; 30 de 34 al cierre según el acta del 24/11») en vez de elegir una en silencio.
3. Añadir este caso al conjunto dorado.

Un riesgo menor en el ADR-003: la verificación «número sin cita, entonces No consta» depende de que el modelo cite. En nuestro ejercicio 2, `granite4:micro` solo puso `[n]` en 5 de 10 respuestas, la mayoría correctas. Con su objetivo de menos del 10 % de abstenciones indebidas, podrían pasarse. Una alternativa es marcar la respuesta como «sin verificar» para la revisión humana, que ya tienen en el diagrama, en lugar de sustituirla.

### ❓ Pregunta: ¿cuándo se sanea el acta del 24/11?

En la §3.3 indican que la prueba de concepto **todavía no sanea** el dato de salud del acta del 24/11, que es Restringido, y que el saneado llega con la ingesta de la sesión 7. Hasta entonces ese dato está en el índice y puede salir en una respuesta o en un trozo citado.

¿Lo excluyen del índice mientras tanto, por ejemplo saltando ese fichero o filtrando la frase, o aceptan el riesgo porque todo es local? Si lo aceptan, convendría dejarlo escrito como riesgo aceptado en el ADR-002 o en su matriz de riesgos.

### Respuesta del equipo 3

Recibida el 10/12/2026. El equipo 3 aplicó los tres comentarios y documentó cada respuesta en su [`docs/revision_cruzada.md`](https://github.com/Manueehh/curso-ia-generativa-agentic-llm-rag-alumnado/blob/equipo-manuel/equipos/plantilla_proyecto/docs/revision_cruzada.md).

| Comentario nuestro | Respuesta del equipo 3 | Cambio que hicieron |
| --- | --- | --- |
| ⚠️ El backlog no resuelve E3-07 | Comprobaron nuestras cifras: en `backlog.json` el sprint 22 suma 18 puntos y solo 3 están hechos | ADR-002 con una **regla de fuente de verdad**: para un sprint cerrado manda el acta de cierre más reciente; para el estado actual de una historia, el backlog; si discrepan, se muestran todas las cifras con su fecha. Nuevo caso **E3-17** en su conjunto dorado |
| ⚠️ (menor) «Sin verificar» en lugar de «No consta» | En su prueba, 2 de 4 respuestas no citaban y una era correcta: sustituirlas habría dado en torno a un 25 % de abstenciones indebidas | ADR-003: la respuesta sin cita se marca «⚠️ Sin verificar» para la revisión humana y solo se bloquea en los borradores que van a dirección. Nueva métrica: **tasa de citación ≥ 80 %** |
| ❓ ¿Cuándo se sanea el acta del 24/11? | No lo aceptan como riesgo: lo excluyen ya | La ingesta sustituye el dato de salud y se detiene si queda algún término restringido. Repitieron la prueba de concepto con el corpus saneado |
| ✅ La abstención se decide con datos | Sin cambios: confirma su decisión del ADR-003 | — |

**Resultado:** los tres comentarios llevaron a cambios concretos en su arquitectura, y el riesgo principal (cifras contradictorias que parecen fiables porque salen de código) acabó como regla de diseño y como caso de prueba.

## 2. Revisión que recibimos del equipo 1

Recibida el 10/12/2026 en la [issue #34](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/issues/34) («Revisión cruzada P5 · Equipo 1 → Equipo 2»). Respondimos en la propia issue. Para contestar a la pregunta hicimos un experimento nuevo en lugar de opinar: [`arquitectura_rag.md` §3.4](arquitectura_rag.md#34-repetición-con-el-prompt-de-la-arquitectura-elegida).

| Comentario del equipo 1 | Nuestra respuesta | Cambio realizado |
| --- | --- | --- |
| ✅ **Acierto:** el núcleo fijo de 223 tokens (comprobado por ellos con `cl100k_base`) separa lo que no puede depender de la búsqueda, y está respaldado por la Medida 1 del ADR-002 (Ollama cortó en 2.050 de 4.616 tokens sin avisar y el modelo se inventó etiquetas) | Gracias. Coincide con su propia comparación entre RAG y contexto fijo | Ninguno |
| ⚠️ **Riesgo:** en una tarea con herramientas (E2-01) el prompt llega a unos 1.900 tokens, cerca del límite de 2.048; si se desborda se corta el **principio**, que es donde está el núcleo fijo. Proponen fijar `num_ctx` y registrar `prompt_eval_count` | **Tienen razón, y es peor de lo que parecía:** nuestro prompt real con núcleo fijo y reglas del ADR-003 ya mide ~850 tokens antes de las herramientas, y el contexto por defecto cambia con la instalación (2.048 en el portátil de Cris, 4.096 en el de Iñaki). Aceptamos sus dos propuestas | [ADR-002](adr/ADR-002.md), riesgos: nuevo riesgo «Corte silencioso en las tareas con herramientas», con la mitigación decidida (contexto fijo de 8.192 con `OLLAMA_CONTEXT_LENGTH` y registro de `llm.ultima_llamada.tokens_entrada` con aviso al 80 %). Corregida la frase «ya no hay cortes silenciosos», que solo valía para preguntas de normativa |
| ❓ **Pregunta:** ¿la prueba de concepto mide la arquitectura elegida? Usaba el prompt del ejercicio 2. ¿Siguen las abstenciones de E2-02 y E2-15 con el núcleo fijo y el ADR-003? | **No la medía, y lo hemos repetido.** Con nuestro prompt, `granite4:micro` mejora a medias E2-02 y sigue diciendo «No consta» en E2-15. `qwen3:4b` rechaza bien las dos incluso con el prompt base, y con el nuestro además propone la alternativa. **El fallo es del modelo**, como sugerían; nuestro prompt aporta cuando el modelo es capaz | Nuevo [§3.4 en `arquitectura_rag.md`](arquitectura_rag.md#34-repetición-con-el-prompt-de-la-arquitectura-elegida) con 12 ejecuciones (2 prompts × 2 modelos), código en [`rag/experimento_revision_e1.py`](../rag/experimento_revision_e1.py) y salida en [`evals/resultados/revision_e1_abstencion.jsonl`](../evals/resultados/revision_e1_abstencion.jsonl). [ADR-003](adr/ADR-003.md): riesgo comprobado y criterio de revisión activado (medir un modelo mayor en el servidor con GPU) |

**Resultado:** los tres comentarios eran útiles. Dos de ellos han cambiado documentos (ADR-002 y ADR-003) y uno nos ha llevado a medir la arquitectura real en vez de la del ejercicio.

**Cierre del equipo 1** (issue cerrada el 10/12/2026): «Respuesta muy completa, y el experimento contesta la pregunta mejor que cualquier opinión. Nos sirve también a nosotros: en DevAssist usamos granite4:micro y tenemos el mismo patrón de citas fallidas y abstenciones indebidas, así que tomamos nota de vuestra comparación con qwen3:4b y de lo de OLLAMA_CONTEXT_LENGTH».
