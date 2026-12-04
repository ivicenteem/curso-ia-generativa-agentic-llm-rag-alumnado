# Sesión 1 · Ejercicio 2 — Respuestas del cuaderno (Cris)

Ejecución con el modelo local `granite4:micro` (Ollama) el 03/12/2026:

```text
Comparación con mi ficha: {'coincidencias': 4, 'total': 8, 'porcentaje': 50.0, 'discrepancias': ['C2', 'C5', 'C6', 'C7']}
```

| Caso | Mi clasificación | Modelo | ¿Coincide? |
| --- | --- | --- | --- |
| C1 | ml_supervisado · regresión | ml_supervisado · regresión | ✅ |
| C2 | ia_generativa · LLM con historial | ml_supervisado · regresión | ❌ |
| C3 | deep_learning_vision · visión + OCR | deep_learning_vision · detección de objetos | ✅ |
| C4 | reglas_optimizacion · VRP | reglas_optimizacion · optimización de rutas | ✅ |
| C5 | ia_generativa · LLM con RAG | reglas_optimizacion · «LLM con RAG» | ❌ |
| C6 | ml_no_supervisado · detección de anomalías | ml_supervisado · regresión | ❌ |
| C7 | ml_no_supervisado · clustering | ml_supervisado · regresión | ❌ |
| C8 | agente · agente LLM con herramientas | agente · agente de IA | ✅ |

## 1. ¿En qué casos discrepa el modelo de mi clasificación?

En 4 de 8 (50 %): **C2, C5, C6 y C7**. Coincidimos en los casos más «de libro» (previsión, matrículas, rutas, agente) y fallamos en los que exigen distinguir bien entre paradigmas.

Hay un patrón claro: el modelo tiende a contestar **«ml_supervisado · regresión»** cuando el caso menciona datos históricos o patrones, aunque no haya ningún valor numérico que predecir.

## 2. ¿Quién tiene razón y por qué?

- **C2 · respuestas a reclamaciones → tengo razón yo (ia_generativa).** La salida es texto nuevo y personalizado, no un número. Una regresión no puede redactar una respuesta; el propio modelo se contradice al decir que hay que «predecir una respuesta» y luego elegir regresión.
- **C5 · asistente de políticas → tengo razón yo (ia_generativa, LLM con RAG).** Aquí el modelo **se contradice a sí mismo**: en `tipo_modelo` pone «LLM con RAG», que es correcto, pero en `paradigma` elige `reglas_optimizacion`. La justificación también describe un LLM. Es decir, el razonamiento estaba bien y la etiqueta, mal.
- **C6 · fraude en tarjetas de combustible → tengo razón yo, con matices (ml_no_supervisado).** El fraude es raro y casi nunca está etiquetado, así que lo habitual es detectar anomalías sin etiquetas. El matiz: si Atlántica tuviera muchos fraudes confirmados, un **clasificador** supervisado también valdría, pero nunca una **regresión**, porque la salida es «anómala sí/no», no un número.
- **C7 · agrupar clientes → tengo razón yo (ml_no_supervisado, clustering).** «Agrupar» sin grupos definidos de antemano es la definición de clustering. No hay etiqueta ni valor que predecir, así que el aprendizaje supervisado no tiene ni con qué entrenar.

## 3. ¿Me fiaría del modelo para hacer esta clasificación en un proyecto?

**No como decisión final; sí como primer borrador que revisa una persona.**

- Acertar el 50 % en una tarea de 6 opciones es poco: falla justo en los casos en que hay que pensar.
- **La salida estructurada garantiza el formato, no que el contenido sea correcto.** En C5, el JSON es válido y Pydantic lo acepta, pero la respuesta es incoherente. Validar el esquema no sustituye a revisar el contenido.
- Tiene un **sesgo sistemático** hacia supervisado/regresión, así que sus errores no son aleatorios: se repetirán en casos parecidos.
- Es un modelo pequeño (3B parámetros) ejecutado en local; un modelo mayor probablemente acertaría más, pero el criterio sería el mismo: revisar antes de decidir.

**Cómo lo mejoraría:**

1. Poner en el prompt una definición de una línea de cada paradigma y un ejemplo (*few-shot*).
2. Pedir primero el razonamiento y después la etiqueta.
3. Añadir una comprobación de coherencia: si `tipo_modelo` dice «LLM», el paradigma no puede ser `reglas_optimizacion` ni `ml_supervisado`.
4. Que una persona revise siempre los casos en los que el modelo y el equipo no coinciden.

Para InfraPilot sacamos la misma conclusión: **el modelo propone y el código y las personas validan.**
