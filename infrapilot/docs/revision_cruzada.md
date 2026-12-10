# Revisión cruzada · Práctica 5

Equipo 2 · Reto R2 InfraPilot

La revisión sigue el orden 1 → 2 → 3 → 1:

- **damos** la revisión al **equipo 3** (R3 PMO Copilot);
- **recibimos** la del **equipo 1** (R1 DevAssist).

Cada revisión tiene tres comentarios: un acierto, un riesgo y una pregunta.

| Revisión | Equipo | Material revisado | Estado |
| --- | --- | --- | --- |
| Damos | Equipo 3 · R3 PMO Copilot | `arquitectura_rag.md` y ADR-001, ADR-002 y ADR-003 de su rama `equipo-manuel` | Enviada y respondida el 10/12/2026 |
| Recibimos | Equipo 1 · R1 DevAssist | Nuestra [`arquitectura_rag.md`](arquitectura_rag.md) y los ADR de [`adr/`](adr/) | Pendiente |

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

_Pendiente: el equipo 1 la dejará como issue en nuestro repositorio cuando la arquitectura esté completa._

| Comentario del equipo 1 | Nuestra respuesta | Cambio realizado |
| --- | --- | --- |
| ✅ Acierto: _pendiente_ | | |
| ⚠️ Riesgo: _pendiente_ | | |
| ❓ Pregunta: _pendiente_ | | |
