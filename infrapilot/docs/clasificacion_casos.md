# Clasificación de casos de uso · Equipo 2 (InfraPilot)

Práctica 1, reto 2. Clasificación de los 6 casos de uso de infraestructura del equipo con la ficha del ejercicio 1, ampliada con el riesgo si el sistema se equivoca y la necesidad de supervisión humana. Después se pidió la misma clasificación al modelo con el código del ejercicio 2 y se analizan las discrepancias.

Autores: Iñaki y Cris.

## Casos de uso

| Caso | Descripción |
| --- | --- |
| I1 | Prever el gasto mensual en la nube del próximo trimestre a partir de dos años de facturas desglosadas por servicio y equipo. |
| I2 | Detectar comportamientos raros en las métricas de los servidores (CPU, memoria, latencia) cuando no hay incidentes etiquetados en el histórico. |
| I3 | Decidir cuántas instancias levantar cada hora para cumplir el SLA de tiempo de respuesta con el menor coste posible, según la carga prevista y límites máximos fijados. |
| I4 | Revisar las fotos que hace el técnico en el CPD para detectar racks con cables sueltos o LEDs de error encendidos. |
| I5 | Asistente que responde a los desarrolladores qué tamaños de máquina, regiones y etiquetas están permitidos, citando la política interna de nube. |
| I6 | Ante una alerta de caída, consultar los logs y las métricas, proponer el runbook adecuado y abrir el ticket; reiniciar o escalar servicios solo tras aprobación. |

## Ficha de clasificación del equipo

| Caso | Paradigma | Tipo de modelo | Justificación | Riesgo si se equivoca | ¿Supervisión humana? |
| --- | --- | --- | --- | --- | --- |
| I1 | `ml_supervisado` | Regresión (series temporales) | Hay dos años de histórico con el valor real que queremos predecir (el gasto). | **Medio**: un error descuadra el presupuesto, pero se detecta y se corrige mes a mes. | No |
| I2 | `ml_no_supervisado` | Detección de anomalías (Isolation Forest) | No hay incidentes etiquetados; se modela el comportamiento normal y se marca lo que se sale del patrón. | **Medio**: si no avisa, la caída llega sin alerta; si avisa de más, el equipo acaba ignorando las alertas. | Sí: la persona de guardia revisa cada alerta. |
| I3 | `reglas_optimizacion` | Optimización con restricciones | Objetivo (mínimo coste) y restricciones (SLA, límites máximos) claros y calculables; no hace falta aprender de datos. La carga prevista que recibe como entrada sí sale de un modelo de previsión (ML), como en I1. | **Alto**: quedarse corto tumba el servicio; pasarse dispara la factura. | No en el día a día; sí para cambiar los límites. |
| I4 | `deep_learning_vision` | Visión por computador (detección de objetos) | La entrada son imágenes; hay que localizar cables y LEDs dentro de la foto. | **Bajo**: el técnico está en la sala y lo comprueba en el momento. | No |
| I5 | `ia_generativa` | LLM con RAG | Responde en lenguaje natural con la política recuperada y citada. | **Medio**: si se inventa una regla, la petición se rechaza después o incumple la política. | No: la petición se valida igualmente con reglas deterministas. |
| I6 | `agente` | Agente LLM con herramientas | Encadena varios pasos (leer logs y métricas, elegir runbook, abrir ticket) y elige qué herramienta usar en cada uno. | **Alto**: un reinicio equivocado en producción puede empeorar la caída. | **Sí**: reinicios y escalados necesitan aprobación. |

Resumen: un caso por paradigma (`ml_supervisado`, `ml_no_supervisado`, `reglas_optimizacion`, `deep_learning_vision`, `ia_generativa` y `agente`). Los dos casos de riesgo alto (I3 e I6) son los que actúan sobre producción.

## Clasificación del modelo

Modelo: `granite4:micro` en local con Ollama (CPU, Mac Intel de 16 GB), con `clasificar_con_llm` del ejercicio 2 (salida estructurada validada con Pydantic, temperatura 0). Tiempo total: 89 s para los 6 casos.

| Caso | Equipo | Modelo | Tipo de modelo según el modelo | ¿Coincide? |
| --- | --- | --- | --- | --- |
| I1 | `ml_supervisado` | `ml_supervisado` | regresión | Sí |
| I2 | `ml_no_supervisado` | `ml_no_supervisado` | análisis de series temporales y detección de anomalías | Sí |
| I3 | `reglas_optimizacion` | `reglas_optimizacion` | optimización de recursos | Sí |
| I4 | `deep_learning_vision` | `deep_learning_vision` | red neuronal convolucional (CNN) | Sí |
| I5 | `ia_generativa` | `reglas_optimizacion` | reglas | **No** |
| I6 | `agente` | `reglas_optimizacion` | procedimientos automatizados de gestión de incidentes | **No** |

Resultado de `comparar`: 4 coincidencias de 6 (66,7 %); discrepancias en I5 e I6.

## Discrepancias con el modelo

### I5 · Asistente sobre la política de nube

- **Modelo:** reglas, porque «requiere aplicar políticas internas específicas sin aprendizaje automático».
- **Quién tiene razón:** el equipo, aunque el modelo señala algo útil. Saber si un tamaño de máquina o una región están permitidos sí es una regla: una consulta exacta al catálogo y a la política. En InfraPilot eso lo resuelve una herramienta determinista (`validar_peticion`), no el LLM.
- **Por qué no bastan las reglas:** el caso es un asistente que responde preguntas abiertas de los desarrolladores y cita el documento de la política. Entender preguntas en lenguaje natural y redactar la respuesta con la cita es trabajo de un LLM con RAG.
- **Conclusión:** la solución correcta es híbrida. El LLM con RAG entiende la pregunta y cita la fuente; las reglas deciden qué está permitido. El modelo se quedó solo con la mitad determinista.

### I6 · Respuesta a una alerta de caída

- **Modelo:** reglas, porque son «procedimientos predefinidos» de gestión de incidentes.
- **Quién tiene razón:** el equipo. El caso exige leer logs y métricas que cambian en cada incidente, decidir qué runbook aplica y encadenar acciones (abrir el ticket, pedir aprobación, reiniciar o escalar). Eso es un agente con herramientas.
- **Matiz:** los runbooks sí son deterministas, pero entran como **herramientas del agente**, no como alternativa a él. El agente decide cuál usar; el runbook ejecuta los pasos fijos.
- **Gravedad:** es la discrepancia más peligrosa, porque I6 es un caso de riesgo alto. Tratarlo como reglas fijas haría perder la capacidad de diagnosticar incidentes no previstos; tratarlo como agente sin aprobación humana sería todavía peor.

### Patrón observado

El modelo acierta en los casos de un solo paso con una entrada y una salida claras (I1 a I4), pero cuando el caso menciona «política» o «procedimientos» elige `reglas_optimizacion` por la palabra clave, sin analizar si hace falta lenguaje natural o encadenar acciones. Es el mismo sesgo que vimos con los 8 casos de `casos_uso.json` en el ejercicio 2, donde clasificó como reglas el asistente de la política de vacaciones (C5).

### ¿Nos fiaríamos del modelo para clasificar casos en un proyecto?

No sin revisión humana. Con un 66,7 % de acierto y los fallos concentrados en los casos que usan lenguaje natural o actúan sobre sistemas (los de más riesgo en InfraPilot), sirve como segunda opinión rápida, no como decisión. Un modelo más grande o un prompt con la definición de cada paradigma y ejemplos podrían mejorar el resultado; lo mediremos al comparar modelos en la sesión 2.
