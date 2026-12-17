# Sesión 12 · Respuestas de los ejercicios 1 a 3

Ejecutado el 17/12/2026 en local, con `granite4:micro` en Ollama (Mac Intel, solo CPU). El juez del ejercicio 3 es el mismo modelo.

**Pruebas:** `pytest sesion_12_documentacion -v` → **23 de 23 pasan**.

## Ejercicio 1. De las actas a JSON validado

**Decisiones de la implementación:**

- **`normalizar_fecha`** reconoce los cuatro formatos de las actas: ISO (`2026-11-05`), con barras y sin año (`25/11`), con barras y con año (`19/11/2026`) y con letra (`13 de noviembre`, con año o sin él). Compara sin tildes ni mayúsculas. Antes de devolver la fecha la construye con `date`, así que algo con forma de fecha que no existe (`40/13`) devuelve `None` en vez de una fecha imposible. Es determinista: el modelo copia la fecha tal cual y el código la normaliza.
- **`extraer_acta`** hace una sola llamada a `llm.estructurado` a temperatura 0 y normaliza después la fecha del acta y la de cada acción. Si una fecha no se puede normalizar, **se guarda el texto original**, no `None`: así se ve qué copió el modelo y no se pierde el dato.
- **`aparece`** compara sin tildes ni mayúsculas y busca cada palabra de más de 2 letras del nombre como palabra completa (`\b`). Así, «Lucía Prieto» aparece en un acta que solo dice «Lucía», y «de» o «la» no cuentan como coincidencia.
- **`problemas_trazabilidad`** comprueba tres cosas: que cada asistente y cada responsable aparecen en el texto, y que cada riesgo tiene probabilidad e impacto.

**Ejecución real** (`python sesion_12_documentacion/ejercicios/s12_ej1_extraccion.py`, 2 min 43 s para las 4 actas):

| Acta | Acciones | Riesgos | Problemas de trazabilidad | Comparado con el acta |
| --- | ---: | ---: | --- | --- |
| 03/11 | 3 | 1 | ninguno | ✅ Las 3 acciones, con sus fechas normalizadas (05/11, 07/11 y 10/11) |
| 10/11 | 3 | 1 | ninguno | ⚠️ Iván sale con 2026-11-17 («el lunes 17»). La de Lucía («Escalar el tema de las credenciales…», sin fecha) no es una acción: el acta dice que **ya lo ha escalado** y espera respuesta el miércoles. El modelo convirtió algo hecho en una tarea pendiente. La de Andrés («las completará **el jueves 12**») sale como `12`: el modelo quitó «jueves» y `normalizar_fecha` no reconoce un día suelto, así que queda el texto original |
| 17/11 | 3 | 2 | ninguno | ❌ Las 3 acciones salen con fecha `None`, aunque el acta dice «antes del 19/11», «antes del 1/12» y «el viernes». El modelo dejó la fecha **dentro de la descripción** («repriorizar el backlog para el piloto antes del 19/11») |
| 24/11 (en prosa) | 4 | 1 | ninguno | ⚠️ Las 4 acciones y sus 4 fechas (25/11, 26/11, 26/11, 28/11) son correctas, y también el riesgo nuevo (P5 × I3). Pero las descripciones repiten el nombre en mayúsculas («LUCIA pide el certificado de correo») y el responsable sale solo con el nombre de pila |

**Respuestas a las preguntas del enunciado:**

- **¿Extrae bien las acciones del acta en prosa?** Sí: es la que mejor sale en fechas, porque las escribe juntas al final («Acciones: Lucía pide el certificado de correo (25/11)…»). Los fallos están en las actas con apartados: en la del 17/11 el modelo no separó la fecha de la descripción.
- **¿Detecta la trazabilidad algún problema?** No, en ninguna de las 4. Y sin embargo hay 4 acciones sin fecha normalizada y descripciones con artefactos. La trazabilidad comprueba que **los nombres** están en el texto, no que **la extracción esté completa**: una fecha que se queda en la descripción no es un nombre inventado, así que no la ve.

**Lo que enseña:** «0 problemas de trazabilidad» no quiere decir «extracción correcta». Faltaría una comprobación más, también determinista: si una acción no tiene fecha y su descripción contiene algo que `normalizar_fecha` reconoce (`19/11`), avisar o moverla al campo `fecha`. Y para «el jueves 12» o «el viernes» hace falta la fecha del acta como referencia: el día suelto se resuelve con el mes del acta, y el día de la semana con la semana del acta. Es la misma idea que en el pipeline del equipo: el modelo copia, el código normaliza y comprueba.

## Ejercicio 2. Generación documental controlada

**Decisiones de la implementación:**

- **`semaforo`** sigue los criterios de ATL-PMO-009 §4: Rojo si la desviación supera el 15 % **o** hay un hito en peligro; Ámbar entre el 5 % y el 15 %; Verde por debajo.
- **`semaforo_general`** es el peor color de plazo y coste, ordenados con `ORDEN_COLORES` (Verde < Ámbar < Rojo). Un hito «En riesgo» solo afecta al plazo: no tiene que ver con el coste.
- **`generar_informe`** pone por código todas las cifras y las reglas:
  - el porcentaje del sprint;
  - los riesgos ordenados por exposición;
  - la columna «¿Escalar?», que es «Sí» con exposición ≥ 15 (`UMBRAL_ESCALADO`, ATL-PMO-009 §5);
  - las decisiones (o «Ninguna.»);
  - las fuentes.

  El LLM solo aporta el texto del resumen.

**Ejecución real** (`python sesion_12_documentacion/ejercicios/s12_ej2_generacion.py`, 10 s):

```text
## 1. Resumen
Resumen ejecutivo: Proyecto Faro 2.0 para 2026, con hitos en diciembre y enero de 2027, y riesgos en el plazo y personal. Decisiones pendientes sobre el apoyo del equipo de diseño.

## 2. Semáforo
| General | Plazo | Coste |
| Rojo | Rojo | Verde |

## 3. Avance del sprint
30 de 34 puntos completados (88 %).

## 5. Riesgos y problemas abiertos
| Plazo ajustado del piloto por Navidad y congelación de cambios | 4 | 4 | 16 | Sí |
| Ausencia de la única diseñadora del 9 al 20 de diciembre       | 5 | 3 | 15 | Sí |
| Equipo de diseño de una sola persona                           | 2 | 3 |  6 | No |
```

**Comparación con `informe_estado_2026-11-20.md`**, el que escribió la jefa de proyecto la semana anterior:

| | Informe generado (23-27/11) | Informe real (16-20/11) |
| --- | --- | --- |
| Resumen | **Una sola línea**, con relleno («Resumen ejecutivo:», «para 2026») y sin las cifras del sprint | Tres frases con hechos: el sprint avanza, el piloto se adelanta y se aplaza el informe de puntualidad |
| Semáforo | Rojo, porque el piloto está «En riesgo» | **Ámbar, con el mismo hito «En riesgo»**. Según ATL-PMO-009 §4, un hito crítico en peligro es Rojo: el informe escrito a mano no cumple su propia norma |
| Columnas del semáforo | General, plazo y coste | Además, **alcance**, que exige ATL-PMO-009 §4 y que la plantilla del ejercicio no incluye |
| Riesgos | Con la columna «¿Escalar?», calculada | Con una columna «Plan», escrita por la persona |
| Cifras | 30 de 34 (88 %), al cierre del sprint | 18 de 34 (53 %), a mitad de sprint |

**Lo que enseña:** el código acierta en todo lo que es una regla: el semáforo, la exposición y el escalado. Incluso corrige un fallo del informe real (Ámbar con un hito en peligro). Lo que el código no puede hacer es lo que aporta la persona: el plan de cada riesgo y un resumen que cuente qué ha pasado. El LLM tampoco lo consigue: su resumen es la parte más floja del informe y, además, incumple el formato de tres líneas. Por eso el ejercicio 3 empieza por comprobarlo.

## Ejercicio 3. Validación del documento

**Decisiones de la implementación:**

- **`comprobaciones`** devuelve 4 filas `{comprobacion, ok, detalle}`:
  - las 6 secciones como títulos `## ` y en orden;
  - todos los colores del semáforo son Verde, Ámbar o Rojo;
  - aparece «30 de 34 puntos»;
  - el resumen tiene exactamente 3 líneas no vacías.

  `_seccion` corta el texto entre un `## ` y el siguiente con una expresión regular multilínea.
- **`juzgar`** llama a `llm.estructurado` con `Juicio` (puntuación de 1 a 5, `cumple` y `motivos`), a temperatura 0 y con los **datos de origen** además del informe. El sistema le pide que `cumple` sea `true` solo si no hay cifras erróneas ni afirmaciones sin respaldo.
- **`muestra_revision`** toma `max(minimo, ceil(n × %))` elementos, sin pasar de `n`, con `random.Random(semilla)` y conservando el orden original. Es reproducible: con la semilla 42, el 20 % de 12 actas son siempre `acta_0`, `acta_1` y `acta_10`.
- **`informe_validacion`** da como veredicto APTO solo si pasan todas las comprobaciones y, cuando hay juez, el juez dice que cumple. En cualquier otro caso, REVISIÓN HUMANA.

**Ejecución real, con el informe estropeado a propósito.** Se genera el informe del ejercicio 2 y se validan esa versión y 4 estropeadas. Cada versión pasa por las 4 comprobaciones y por el juez; en total, 2 min 47 s:

| Versión | Qué se ha cambiado | Comprobaciones que fallan | Juez | ¿Quién lo detecta? |
| --- | --- | --- | --- | --- |
| original | nada | `resumen_tres_lineas` | 3/5, no cumple | Las comprobaciones: el resumen del LLM es **una línea**, no tres |
| cifra_resumen | El resumen dice «33 de los 34 puntos» | `resumen_tres_lineas` (por el resumen original, no por la cifra) | 3/5, no cumple. En sus motivos: «indica 33 de los 34… los datos muestran 30 de 34» | **Solo el juez, en sus motivos**. La comprobación `cifras` pasa, porque «30 de 34 puntos» sigue apareciendo en el apartado 3 |
| cifra_avance | El apartado 3 dice «32 de 34» | **`cifras`** y `resumen_tres_lineas` | 3/5, no cumple. En sus motivos: «32 de 34… los datos muestran 30» | Las dos capas |
| sin_seccion_hitos | Se borra «4. Hitos próximos» | **`secciones`** y `resumen_tres_lineas` | 3/5, no cumple. No menciona la sección que falta | Solo las comprobaciones |
| riesgo_sin_escalar | El riesgo de exposición 16 sale con «¿Escalar? No» | `resumen_tres_lineas` | 3/5, no cumple. No lo menciona | **Ninguna capa**: solo una persona que lea la tabla |

Veredicto de las 5 versiones: **REVISIÓN HUMANA**. Muestra para revisión humana (20 % de 12 actas): `['acta_0', 'acta_1', 'acta_10']`.

**Respuesta a la pregunta del enunciado («¿qué capa lo detecta?»):**

1. **Las comprobaciones deterministas detectan lo que tiene forma:** una sección que falta o una cifra que no está donde se espera. Son baratas, no fallan nunca y dicen exactamente qué está mal. Pero solo miran lo que se les ha programado: `cifras` busca «30 de 34» en cualquier parte, así que una cifra distinta en el resumen pasa.
2. **El juez detecta contradicciones con los datos**, como el 33 o el 32, pero **su nota no sirve para separar los buenos de los malos**: da 3/5 y «no cumple» a las 5 versiones, también a la original. En la original, además, se equivoca: dice que los hitos y los riesgos «no están presentes en los datos de origen», y sí están. Lo útil está en los **motivos**, no en la nota. Con el mismo modelo que redacta (granite4:micro) y una rúbrica de 4 criterios genéricos, la puntuación no discrimina. Eso es justo lo que hay que medir antes de fiarse de él (calibrar).
3. **Lo que no ve ninguna de las dos**, un riesgo de exposición 16 marcado «No» en «¿Escalar?», lo detecta una persona. O se añade una quinta comprobación: que la columna «¿Escalar?» coincida con P × I ≥ 15. Las reglas que se pueden calcular deben comprobarse con código, no dejarse al juez.

**Lo que enseña:** las capas se complementan, no se sustituyen. Las reglas atrapan lo estructural, el juez algunas contradicciones de contenido (si se leen sus motivos), y la revisión humana lo que no está programado. En el pipeline del equipo (R2) pasó lo mismo con datos reales:
- una cifra «30» del LLM la detectó la trazabilidad de Cris;
- dos frases inventadas en las descripciones las vio una persona;
- un error de sentido en E2-02 («el bucket privado está prohibido») ninguna regla lo ve, y se deja para el juez y la calibración.
