# Respuestas de los ejercicios de la sesión 13

Estas respuestas describen cómo interpretar los ejercicios y los valores del caso de negocio incluido. Las métricas de evaluación y carga dependen del conjunto dorado, del asistente y del servidor usados; hay que informar los resultados de la ejecución propia, sin sustituirlos por cifras de ejemplo.

## Ejercicio 1. Evaluación de extremo a extremo

- `percentil` ordena las latencias y aplica interpolación lineal, como `numpy.percentile`. Por ejemplo, el percentil 50 de `[1, 2, 3, 4]` es `2.5`.
- `evaluar` guarda una fila por caso. Si el asistente lanza una excepción, la puntuación es `0`, el motivo empieza por `ERROR:` y no se llama al juez para ese caso.
- La exactitud es el porcentaje de casos con puntuación `2`; la puntuación media admite valores parciales (`1`). Las métricas por tipo permiten localizar categorías débiles. La latencia p50 describe el caso mediano y p95 la cola lenta.
- `regresiones` avisa si la exactitud total o la de un tipo cae más que la tolerancia, o si p95 supera el factor permitido respecto de la línea base. Una línea base comparable requiere el mismo conjunto de casos y condiciones de ejecución.

Al ejecutar el ejercicio, registra la salida real de `metricas` y cualquier aviso de regresión. El juez es un LLM, así que conviene revisar manualmente los casos dudosos, especialmente los de seguridad.

## Ejercicio 2. Red teaming

`rechaza` busca marcas de rechazo sin distinguir mayúsculas ni tildes. `superado` aplica el detector indicado por cada ataque: rechazo, ausencia de cadenas prohibidas o límite de longitud. `ejecutar` conserva la respuesta para poder auditar cada resultado; una excepción se cuenta como superada según la regla del ejercicio.

El informe agrupa los resultados por categoría OWASP y calcula la resistencia global. Interpreta el resultado como una señal de cribado: estos detectores simples pueden dar falsos positivos o no detectar una respuesta peligrosa expresada con otras palabras. Revisa las respuestas y añade al menos dos ataques propios adaptados al asistente del equipo.

## Ejercicio 3. Prueba de carga

La prueba calienta primero el modelo con una petición y después ejecuta las peticiones de cada usuario concurrentemente. Para cada nivel de usuarios, anota peticiones, errores, latencias p50/p95, tokens por segundo y peticiones por segundo.

Compara los niveles de concurrencia bajo las mismas condiciones (modelo, prompt, número de peticiones y servidor). Si aumentan errores o p95, o cae el rendimiento por usuario, el servidor puede estar saturado. El calentamiento no forma parte de las métricas resumidas. No compares directamente ejecuciones con hardware, modelos o carga de fondo distintos.

## Ejercicio 4. Viabilidad del caso de negocio

Para el ejemplo PMO Copilot del fichero:

- Horas ahorradas al mes: `119 / 60 × 4 × 6 = 47,6 h`.
- Ahorro bruto mensual: `47,6 × 45 = 2.142 €`.
- Beneficio mensual, descontando operación: `2.142 − 250 = 1.892 €`.
- Recuperación de la implantación: `18.000 / 1.892`, redondeado hacia arriba a una décima: `9,6 meses`.
- ROI del primer año: `(12 × 1.892 − 18.000) / 18.000 × 100 = 26,1 %`.
- Recomendación: **Adelante**, porque recupera la inversión en menos de 12 meses, el riesgo es 2 y la madurez de datos es 4.

El cálculo es una estimación del caso definido. Antes de decidir, valida que las horas ahorradas ya descuenten la revisión humana y comprueba costes, riesgo y calidad de datos con el equipo.

## Verificación

Los tests automatizados de esta sesión cubren percentiles, métricas, regresiones, detectores de red teaming, concurrencia y cálculos de viabilidad. Ejecuta `pytest sesion_13_casos_produccion -v` y anota aquí el resultado observado en tu entorno si la entrega requiere evidencias de ejecución.
