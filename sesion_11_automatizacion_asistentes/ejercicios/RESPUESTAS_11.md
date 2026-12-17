# Sesión 11 · Respuestas de los ejercicios 1 a 4

Alex · Equipo 2 (InfraPilot). Ejecutado el 17/12/2026 con `granite4:micro` y `embeddinggemma` en Ollama. Los 15 tests de la sesión pasan.

## Ejercicio 1. Proceso AS-IS / TO-BE

El ejemplo del informe semanal pasa de 145 a 26 minutos (−82,1 %) y `avisos(TO_BE)` no devuelve ninguno. De los 26 minutos, 20 son de revisión humana: el ahorro depende sobre todo de ese dato.

## Ejercicio 2. El núcleo del asistente

**El prompt de partida dejaba respuestas sin fuente.** Pedía responder «citando [n]», y el modelo a menudo copiaba «[n]» tal cual. Sin un número no se sabe qué fragmento ha usado, y la interfaz no enseña ninguna fuente. Los tests no lo detectan, porque usan un modelo simulado. Medido con 4 preguntas, 5 veces cada una:

| Instrucción del prompt | Respuestas con la fuente correcta | Pregunta sin respuesta en los documentos |
| --- | --- | --- |
| «citando [n]» (original) | 8 de 20 | No probada en esta medición |
| «Termina cada frase con el número del fragmento […]: [1], [2] o [3]» (**elegida**) | **20 de 20** | «No consta en la documentación» |
| La misma idea, con la frase de ejemplo «La recepción abre a las 8:00 [2]» | 20 de 20 | **Inventa:** responde con el dato del ejemplo y le pone una fuente |

La tercera fila enseña que un ejemplo con datos dentro del prompt puede acabar en una respuesta.

**El traspaso a una persona se queda corto.** Busca frases exactas, así que falla en los dos sentidos:

| Mensaje | ¿Deriva? | ¿Debería? |
| --- | --- | --- |
| «Necesito que me atienda una persona» | No | Sí |
| «Me están acosando» | No | Sí |
| «No es urgente, ¿cuántos días de teletrabajo hay?» | Sí | No |

El segundo caso es el más grave. He dejado la lista del enunciado, pero en un asistente real habría que ampliarla y probarla con mensajes reales. Además, el mensaje de traspaso dice «He registrado tu petición», y el código no registra nada.

## Ejercicio 3. Interfaz con Streamlit

Prueba con la interfaz real y el modelo real:

| Mensaje | Respuesta | Fuente que se muestra |
| --- | --- | --- |
| ¿Cuántos días de vacaciones tengo al año? | 25 días laborables | 11 › 1. Vacaciones |
| ¿Y con cuánta antelación tengo que pedirlos? | 15 días naturales, en el portal Ancla | 11 › 1. Vacaciones |
| ¿Cuánto cuesta el menú del comedor de Vigo? | No consta en la documentación | Ninguna |
| Quiero hablar con una persona | Mensaje de traspaso y aviso en pantalla, sin llamar al modelo | Ninguna |

«Nueva conversación» deja solo la bienvenida y la memoria a 0.

- **Las preguntas de seguimiento van justas.** La búsqueda solo usa el último mensaje. Con «¿Y con cuánta antelación tengo que pedirlos?», el primer resultado es el manual de onboarding, y la sección correcta sale segunda. Convendría reescribir la pregunta con el historial antes de buscar.
- **«Mensajes en memoria» va un turno por detrás**, porque el panel lateral se dibuja antes de responder. Es código del enunciado y no lo he cambiado.

## Ejercicio 4. Priorizar el backlog

Con las historias de los tests:

| Capacidad | Sprints | Fuera |
| --- | --- | --- |
| 5 | H1 y H2 · H6 · H3 | H4 (13 puntos) |
| 8 | H1, H2 y H6 · H3 | H4 (13 puntos) |
| 13 | H1, H2, H6 y H3 · H4 | Ninguna |

H5 no entra nunca, porque es *Won't*.

- **MoSCoW manda sobre el valor por esfuerzo:** H4 (0,46) va antes que H3 (0,80) porque es *Should* y H3 es *Could*.
- **Una historia importante puede quedarse fuera sin aviso** si no cabe en un sprint. Con capacidad 8, H4 desaparece del plan aunque va por delante de H3. Hay que dividirla antes de planificar.
