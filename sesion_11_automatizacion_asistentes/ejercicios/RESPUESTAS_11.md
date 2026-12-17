# Sesión 11 · Respuestas de los ejercicios 1 a 4

Ejecutado el 16/12/2026 en local, con `granite4:micro` y `embeddinggemma` en Ollama (Mac Intel, solo CPU) y Streamlit 1.68.

**Pruebas:** `pytest sesion_11_automatizacion_asistentes -v` → **15 de 15 pasan**.

## Ejercicio 1. Proceso AS-IS / TO-BE

**Decisiones de la implementación:**

- **`porcentaje_automatizado`** suma los minutos de los pasos `automatico` e `ia` y devuelve 0.0 si el proceso no tiene tiempo (un proceso vacío no divide por cero).
- **`avisos`** recorre los pasos en orden y aplica las dos reglas a cada uno. Un paso de IA está cubierto si él mismo o **cualquier paso posterior** tiene control humano; uno anterior no sirve, porque revisar antes de que la IA genere no revisa lo que genera. Un control humano en un paso que no es `manual` es un aviso: si lo «aprueba» un bot o la IA, no hay persona.
- **`a_mermaid`** escribe los minutos con `:g`, para que salga `5 min` y `1.5 min`, no `5.0 min`. La forma del nodo depende del tipo: rectángulo para manual, subrutina para automático y estadio para IA; ✋ marca el control humano.

**Ejecución real** (`python sesion_11_automatizacion_asistentes/ejercicios/s11_ej1_proceso.py`):

```text
{'antes': 145, 'despues': 26, 'ahorro_minutos': 119, 'ahorro_porcentaje': 82.1, 'pasos_ia': 2, 'controles_humanos': 1}
Avisos TO-BE: ninguno
```

```mermaid
flowchart LR
    P1(["Extraer acciones y riesgos de las actas · PMO Copilot · 2 min"])
    P2[["Calcular avance del sprint · Backlog · 1 min"]]
    P3(["Redactar borrador con fuentes · PMO Copilot · 2 min"])
    P4["Revisar, corregir y aprobar · Jefa de proyecto · 20 min ✋"]
    P5[["Enviar a dirección · Correo · 1 min"]]
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
```

**Lo que enseña el ejemplo:** el ahorro del 82 % depende casi entero de un supuesto, los **20 minutos de revisión** de la jefa de proyecto: son 20 de los 26 minutos del TO-BE. Si la revisión fuera de verdad (leer el borrador y comprobar las fuentes), podría llevar más; si se pone en 2 minutos, el TO-BE baja a 8 minutos y el ahorro sube al 94 %, pero entonces nadie revisa de verdad. Los dos pasos de IA solo están cubiertos porque hay **un** control humano después de ambos. Si se quitara, `avisos` lo diría.

## Ejercicio 2. El núcleo de un asistente

**Decisiones de la implementación:**

- **`necesita_humano`** compara sin mayúsculas ni tildes (`_normal`), así que «RECLAMACIÓN» y «reclamacion» escalan igual. Es una lista de frases, no un clasificador: «¿cómo presento una reclamación a un proveedor?» también escalaría. Para un asistente interno es preferible equivocarse hacia la persona.
- **El escalado no llama al modelo** y guarda los dos mensajes en el historial, para que la conversación siga teniendo sentido.
- **`_contexto`** numera los fragmentos (`[1] referencia\ntexto`) y devuelve las referencias en el mismo orden. Así, el `[n]` que cita el modelo se traduce a su fuente.
- **Fuentes = solo las citadas.** De los `k` fragmentos recuperados, se devuelven las referencias de los `[n]` que aparecen en la respuesta, sin repetir y descartando números que no existen (un `[7]` con 3 fragmentos se ignora). Si el modelo no cita, no hay fuentes: no se afirma que una respuesta salga de un documento que no usó.
- **La memoria guarda el mensaje original**, no el que lleva los fragmentos; si no, la ventana de 6 mensajes se llenaría de documentos en dos turnos. `max_mensajes` cuenta mensajes, no turnos: 6 mensajes son 3 preguntas con sus respuestas.

Es como un servicio con un `ChatSession` en Java: el historial es estado de la sesión, y el contexto recuperado es un parámetro de cada llamada que no se guarda en ese estado.

**Ejecución real** (`python sesion_11_automatizacion_asistentes/ejemplos/01_chat_consola.py`):

| Pregunta | Respuesta | Fuentes |
| --- | --- | --- |
| ¿Cuántos días de vacaciones tengo al año? | Tienes **25 días laborables** de vacaciones al año. [1] | `11_politica_vacaciones_teletrabajo.md › 1. Vacaciones` |
| ¿Y cuántos días puedo teletrabajar? | Puedes teletrabajar hasta **3 días por semana**. [1] | `11_politica_vacaciones_teletrabajo.md › 3. Teletrabajo` |
| ¿Cuál es el menú del comedor del viernes? | No consta en la documentación. | — |
| Quiero hablar con una persona | El mensaje de escalado (extensión 4000) | — |

Las cuatro respuestas son correctas. La segunda pregunta («¿Y cuántos…?») depende del turno anterior y se entendió. La tercera no está en la documentación y el modelo se abstuvo con la frase pedida, sin inventar un menú. La cuarta no pasó por el modelo.

## Ejercicio 3. Interfaz con Streamlit

**Decisiones de la implementación:**

- **`obtener_asistente`** crea el asistente solo la primera vez por sesión del navegador y lo guarda en `st.session_state`, junto con la lista de mensajes que se muestran, que empieza con la bienvenida. Streamlit vuelve a ejecutar el script entero en cada interacción: sin `session_state`, se perdería la memoria en cada pregunta y se recargaría el buscador.
- **`dibujar_mensaje`** muestra el texto y, solo si hay fuentes, un `st.caption` «Fuentes: a · b».
- **Hay dos historiales distintos:** el del asistente (lo que ve el modelo, con la ventana) y el de la pantalla (todo lo que se ha dicho, con sus fuentes). «Nueva conversación» reinicia los dos.

**Ejecución real.** Se lanzó la aplicación con `streamlit.testing.v1.AppTest` y el modelo real, con la secuencia del enunciado:

| Paso | Lo que muestra la aplicación | Segundos |
| --- | --- | ---: |
| Abrir | Bienvenida: «Hola, soy Faro-IA, un asistente de inteligencia artificial de Atlántica Logística…» | — |
| ¿Cuántos días de vacaciones tengo al año? | 25 días laborables [1] · «Fuentes: 11_politica_vacaciones_teletrabajo.md › 1. Vacaciones» | 4,3 |
| ¿Y cuántos días puedo teletrabajar? | 3 días por semana [1] · «Fuentes: … › 3. Teletrabajo» | 2,8 |
| ¿Cuál es el menú del comedor del viernes? | No consta en la documentación (sin fuentes) | 1,3 |
| Quiero hablar con una persona | Mensaje de escalado y el aviso «Conversación derivada a una persona.» | 0,0 |
| Nueva conversación | Solo queda la bienvenida y «Mensajes en memoria: 0» | — |

**Un detalle que se ve al ejecutarla:** el contador «Mensajes en memoria» de la barra lateral va **un turno por detrás**. Tras la primera pregunta muestra 0, tras la segunda 2 y tras el escalado 6, cuando ya hay 2, 4 y 8 mensajes en memoria. La barra lateral se dibuja antes de que el asistente responda, y Streamlit no vuelve a pintarla hasta la siguiente interacción. Para que el panel sea fiable hay que dibujarlo después de responder (con un `st.sidebar` al final o un `st.empty()` que se rellena después). Lo tendremos en cuenta en el panel de `app.py` de la práctica.

## Ejercicio 4. Priorizar el backlog

**Decisiones de la implementación:**

- **`priorizar`** ordena por la tupla (orden MoSCoW, −puntuación, id): primero la categoría, luego el valor por punto de esfuerzo y, si empatan, el id, para que el orden sea siempre el mismo.
- **`planificar_sprints`** deja fuera las *Won't* y las historias más grandes que la capacidad. Cada historia va al **primer sprint donde cabe**, aunque no sea el último, así que una historia pequeña puede rellenar un hueco de un sprint anterior. Si no cabe en ninguno y ya hay `max_sprints`, se queda fuera.

**Ejecución real** con las historias de las pruebas:

| Prioridad | Id | Historia | MoSCoW | Valor | Esfuerzo | Valor/esfuerzo |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | H1 | Bienvenida | M | 8 | 2 | 4.00 |
| 2 | H2 | Citas | M | 9 | 3 | 3.00 |
| 3 | H6 | Historial | S | 6 | 3 | 2.00 |
| 4 | H4 | Voz | S | 6 | 13 | 0.46 |
| 5 | H3 | Exportar | C | 4 | 5 | 0.80 |
| 6 | H5 | Modo oscuro | W | 2 | 1 | 2.00 |

- Capacidad 8: `[['H1', 'H2', 'H6'], ['H3']]`. **H4 (Voz) no entra nunca**: con 13 puntos no cabe en ningún sprint de 8. Es una *Should* que habría que partir en historias más pequeñas.
- Capacidad 5 y 2 sprints: `[['H1', 'H2'], ['H6']]`. H3 (5 puntos) ya no cabe en el hueco de 2 del segundo sprint, y no se puede abrir un tercero.

**Lo que enseña:** MoSCoW manda sobre la puntuación. H4 (0,46) va antes que H3 (0,80) por ser *Should*, y H5 tiene la misma puntuación que H6 (2,00) pero es *Won't* y no se planifica. Por eso, en el backlog del proyecto, las historias de evaluación y seguridad tienen que ser *Must*: con una puntuación baja, como *Should* podrían quedarse fuera de los sprints.
