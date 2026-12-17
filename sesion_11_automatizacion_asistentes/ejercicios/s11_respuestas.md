# Sesión 11: respuestas y resultados

Ejecutado en local con Ollama (`granite4:micro`, embeddings `embeddinggemma`) y Streamlit. Los tests pasan (`pytest sesion_11_automatizacion_asistentes`: 15 de 15).

## Ejercicio 1. Proceso AS-IS / TO-BE

| | AS-IS | TO-BE |
| --- | ---: | ---: |
| Tiempo total | 145 min | 26 min |
| Tiempo automatizado | 0 % | 23,1 % |
| Pasos de IA | 0 | 2 |
| Controles humanos | 1 | 1 |

**Ahorro: 119 minutos por semana (82,1 %).** Sin avisos de diseño: los dos pasos de IA tienen después la revisión de la jefa de proyecto, que es un paso manual.

Que el TO-BE solo esté «automatizado» un 23 % del tiempo no es un fallo: de los 26 minutos que quedan, 20 son la revisión humana. El ahorro viene de que la IA hace en 4 minutos lo que antes llevaba 115, y lo que queda es justo lo que **no** debe automatizarse.

Las dos reglas de diseño que comprueba `avisos`:

- Un paso de IA necesita un control humano **en él o después** (nadie revisa lo que ya ha salido).
- Un control humano lo tiene que hacer una persona: si el paso es «automatico» o «ia», el control es de mentira.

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

Formas: rectángulo = manual, subrutina `[[ ]]` = automático, estadio `([ ])` = IA, ✋ = control humano. Si un nombre lleva comillas dobles, se cambian por simples para no romper el diagrama.

## Ejercicio 2. El núcleo de un asistente

- **Transparencia:** la bienvenida dice que es una IA, que cita fuentes, que puede equivocarse y cómo pedir una persona.
- **Memoria de ventana:** se guardan la pregunta **original** y la respuesta. Los fragmentos no entran en la memoria; si entraran, con 6 mensajes la ventana se llenaría de documentos.
- **Fuentes:** solo las citadas con `[n]` que existen. Un `[7]` inventado no se convierte en fuente, y si dos fragmentos citados son de la misma sección, la fuente no se repite.
- **Escalado:** se detecta sin tildes ni mayúsculas («RECLAMACIÓN» = «reclamacion») y responde **sin llamar al modelo**.

**Limitación del escalado por frases:** busca texto, no intención. Da falsos positivos:

| Mensaje | ¿Escala? | ¿Debería? |
| --- | :---: | :---: |
| «Esto **no es urgente**, ¿cuántos días de vacaciones tengo?» | Sí | No |
| «¿Cómo se **denuncia** un incidente de seguridad?» | Sí | Probablemente no: es una consulta de procedimiento |
| «Me gustaría poner una QUEJA FORMAL» | Sí | Sí |

Para un asistente interno es un error aceptable: es mejor derivar de más que de menos. Pero en producción convendría una clasificación de intención, revisada con casos reales.

## Ejercicio 3. Interfaz con Streamlit

Probado con el modelo real a través de la propia app (`AppTest`) y arrancando el servidor (`streamlit run`: responde en 2 s):

| Pregunta | Respuesta | Fuente mostrada |
| --- | --- | --- |
| ¿Cuántos días de vacaciones tengo al año? | **25 días laborables** [1] (24 s, incluye cargar el buscador) | `11_politica_vacaciones_teletrabajo.md › 1. Vacaciones` |
| ¿Y cuántos días puedo teletrabajar? | Hasta **3 días por semana** [1] (10 s) | `… › 3. Teletrabajo` |
| ¿Cuánto cobra el director general? (sin respuesta) | «No consta en la documentación.» ✅ No inventa | Ninguna |
| Quiero hablar con una persona | Mensaje de escalado (0 s, sin modelo) y aviso «Conversación derivada a una persona» | — |

«Nueva conversación» vacía la memoria (de 8 mensajes a 0) y deja solo la bienvenida. Los dos datos coinciden con el documento 11.

**Por qué `st.session_state`:** Streamlit vuelve a ejecutar el script entero en cada interacción. Sin `session_state`, el asistente y su memoria se crearían de nuevo cada vez, y cada pestaña del navegador tiene su propia conversación.

Observaciones:

- El contador «Mensajes en memoria» de la barra lateral va un turno por detrás, porque se dibuja antes de responder. Es del código de la plantilla, no del ejercicio.
- La búsqueda usa solo el último mensaje. «¿Y cuántos días puedo teletrabajar?» funcionó porque tiene sentido por sí sola; un seguimiento como «¿y en agosto?» buscaría mal. La memoria la ve el modelo, pero no el buscador.

## Ejercicio 4. Priorizar el backlog

Con el backlog de ejemplo de los tests:

| Prioridad | Id | Historia | MoSCoW | Valor | Esfuerzo | Valor/esfuerzo |
| ---: | --- | --- | :---: | ---: | ---: | ---: |
| 1 | H1 | Bienvenida | M | 8 | 2 | 4.00 |
| 2 | H2 | Citas | M | 9 | 3 | 3.00 |
| 3 | H6 | Historial | S | 6 | 3 | 2.00 |
| 4 | H4 | Voz | S | 6 | 13 | 0.46 |
| 5 | H3 | Exportar | C | 4 | 5 | 0.80 |
| 6 | H5 | Modo oscuro | W | 2 | 1 | 2.00 |

Sprints de 8 puntos: **[H1, H2, H6]** y **[H3]**.

- **H4 (Voz)** se queda fuera aunque es «Should»: con 13 puntos no cabe en ningún sprint de 8. Señal de que hay que partirla.
- **H5** no se planifica por ser «Won't», aunque su valor/esfuerzo (2,00) sea mejor que el de H3: MoSCoW manda sobre la puntuación.
- **H3 (Could)** entra en el segundo sprint porque todavía hay sitio, después de todo lo «Must» y «Should» que cabe.
