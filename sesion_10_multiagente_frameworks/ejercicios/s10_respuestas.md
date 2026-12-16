# Sesión 10: respuestas y resultados

Ejecutado en local con Ollama (`granite4:micro`, embeddings `embeddinggemma`), `mcp 2.3.0`, `langgraph 1.2.25`, `langchain-core 1.8.5` y `llama-index-core 0.14.26`. Los tests pasan (`pytest sesion_10_multiagente_frameworks`: 14 de 14).

## Ejercicio 1. Servidor MCP

- `listar_documentos()` lee la cabecera (`titulo`, `codigo`) de los 12 documentos; `indice()` la reutiliza para el recurso `atlantica://indice`.
- `buscar_documentacion` limita `k` entre 1 y 8: aunque el modelo pida `k=99`, devuelve 8 fragmentos.
- **`leer_documento` es el control de seguridad clave**, con tres barreras:
  1. Solo un nombre de fichero limpio: nada de `/`, `\`, `..` ni unidades (`C:`).
  2. Solo ficheros `.md`: no se puede pedir otro fichero que esté en la carpeta (`.env`, por ejemplo).
  3. La ruta resuelta tiene que estar **dentro** de la carpeta de documentos.

| Nombre pedido | Resultado |
| --- | --- |
| `../backlog.json`, `..\..\.env`, `/etc/passwd`, `C:\Windows\win.ini`, `C:win.ini` | `PermissionError` |
| `....//x.md`, `%2e%2e/x.md`, `06_….md/../01_….md`, `.env`, cadena vacía | `PermissionError` |
| `99.md` | `FileNotFoundError` |
| `06_politica_infraestructura_cloud.md` | Se lee |

Los docstrings son lo que ve el modelo: por eso el error de «no existe» le dice que use `listar_documentos`.

**Detalle del SDK de MCP 2.x:** si una herramienta lanza una excepción cualquiera, el SDK **oculta su texto**: el modelo solo recibe «Error executing tool leer_documento» y el servidor escribe una traza enorme. Solo pasa el mensaje de los `ToolError`, que considera errores deliberados. Por eso los errores son `AccesoDenegado(ToolError, PermissionError)` y `DocumentoNoEncontrado(ToolError, FileNotFoundError)`: cumplen el contrato (los tests esperan `PermissionError` y `FileNotFoundError`) y el modelo recibe «No existe el documento 99.md. Usa listar_documentos…», con lo que puede corregirse.

## Ejercicio 2. Cliente MCP y agente

El agente lanza el servidor como proceso (stdio), descubre sus 3 herramientas y las usa (59 s):

- Llamada: `buscar_documentacion({"consulta": "cambios en producción", "k": 5})`.
- Respuesta: el **Procedimiento de gestión de cambios** (`08_procedimiento_gestion_cambios.md`), ventanas **martes y jueves de 22:00 a 02:00**, y fuera de ellas solo cambios estándar y de emergencia; del 15 de diciembre al 7 de enero y en Black Friday, solo emergencias. ✅ Todo coincide con el documento, con la sección citada.

Los errores de la herramienta (`is_error`) llegan al modelo como `ERROR: …`, y un fallo del protocolo o un JSON mal formado también se devuelve como texto: el agente no se cae.

## Ejercicio 3. Flujo multiagente con LangGraph

**¿Cuántas vueltas da el revisor?** Una. Con las dos preguntas probadas aprueba a la primera:

| Pregunta | Respuesta | Revisiones |
| --- | --- | ---: |
| ¿Qué tiene que incluir una solicitud de cambio normal y cuándo se presenta? | Los 8 elementos, antes del martes a las 14:00, citando el doc. 08 ✅ | 1 |
| ¿Qué región cloud hay que usar y cuál es el límite de coste de `dev`? | eu-south-2 y hasta 300 € ✅ | 1 |

**¿Mejora el borrador tras la corrección?** Con el modelo real no ha hecho falta corregir. El bucle de corrección está comprobado con el LLM falso (test `test_ej3_flujo_con_una_correccion`): el segundo borrador recibe «Correcciones del revisor: …» y se aprueba; y si nunca se aprueba, para en `MAX_REVISIONES` (2).

**Lo que sí hemos aprendido: un revisor complaciente.** En la primera ejecución el investigador no copió las fuentes, el redactor escribió «Fuente: no hay una fuente específica» y **el revisor lo aprobó**. Endurecer los prompts no bastó: `granite4:micro` seguía sin copiarlas. La solución fue **en código**: el investigador añade a las notas las cabeceras `[n] documento › sección` del buscador. Desde entonces el borrador siempre cita, aunque a veces cita todas las secciones consultadas y no solo las que usa. Además, el revisor reconoce «APROBADO» aunque el modelo lo escriba en negrita o entre comillas (`**APROBADO**`), algo habitual en los modelos pequeños. Lección: lo que el código puede garantizar no se deja en manos del modelo, y un revisor del mismo modelo pequeño no es una garantía.

## Ejercicio 4. Matriz de decisión

Con los pesos del ejemplo (RAG 3; simplicidad, control y depuración 2; el resto 1):

| Criterio | Peso | Sin framework | LangGraph | LlamaIndex |
| --- | ---: | ---: | ---: | ---: |
| simplicidad | 0.17 | 5 | 3 | 3 |
| control | 0.17 | 5 | 4 | 3 |
| depuracion | 0.17 | 4 | 4 | 3 |
| rag | 0.25 | 2 | 3 | 5 |
| multiagente | 0.08 | 2 | 5 | 3 |
| ecosistema | 0.08 | 2 | 5 | 4 |
| estabilidad | 0.08 | 5 | 3 | 3 |
| **Total** | 1.00 | 3.58 | **3.67** | 3.58 |

LangGraph gana por muy poco, y LlamaIndex y «sin framework» empatan: con diferencias de 0,09 la decisión depende más de los pesos que de las opciones. Un criterio con peso 0 no se exige puntuar; una puntuación fuera de 1-5 o que falte da `ValueError`, también al construir la tabla.

### LlamaIndex frente a nuestro RAG de la sesión 5

`02_llamaindex_rag.py` responde bien a «¿Cuáles son las ventanas de cambio en producción?» (martes y jueves de 22:00 a 02:00, con las excepciones de cierre de año y Black Friday) y recupera las 3 secciones del doc. 08, la buena primero (0,631). Lo hace en ~10 líneas útiles frente a las ~120 de `s05_ej2_rag_minimo.py`.

**¿Sabemos qué troceado y qué prompt ha usado?** Solo si lo buscamos:

- **Troceado:** `MarkdownNodeParser` corta por encabezados `#`, sin límite de tamaño. La cabecera YAML (`titulo`, `codigo`…) no se interpreta: entra como texto en el primer trozo.
- **Prompt:** el de por defecto, en inglés: «Context information is below… Given the context information and not prior knowledge, answer the query». **No pide citar fuentes ni decir «no consta»** cuando el contexto no tiene la respuesta, dos cosas que en InfraPilot son obligatorias.

Menos líneas a cambio de decisiones ocultas: para InfraPilot, el framework solo compensa si cambiamos su prompt y lo evaluamos con nuestras preguntas de recuperación.

### Ejemplo 01 (LangChain)

Sin contexto ni herramientas, «¿Qué es un TMS?» devuelve una invención («Transtaxidermia… placa metálica en el cráneo»). Con la herramienta `coste_instancia`, en cambio, responde bien (m6i.large: 85 €). El framework no cambia el modelo: sin datos, inventa igual.
