# Sesión 10 · Respuestas de los ejercicios 1 a 4

Alex · Equipo 2 (InfraPilot). Ejecutado el 16/12/2026 con `granite4:micro` y `embeddinggemma` en Ollama. Los 14 tests de la sesión pasan.

## Ejercicio 1. Servidor MCP

**Seguridad de `leer_documento`:** rechaza cualquier nombre con `/`, `\`, `:` o `..`, y solo abre ficheros que estén en la lista de documentos. Nunca construye una ruta con el texto recibido.

**Los errores tienen que servirle al modelo.** El SDK 2.3 oculta el texto de las excepciones normales. Con un `PermissionError`, el modelo solo leía `Error executing tool leer_documento` y no podía saber qué corregir. Los tests no lo detectan. Por eso `RutaNoPermitida` y `DocumentoInexistente` heredan también de `ToolError`. Ahora, por stdio:

| Petición | Qué lee el modelo (tras `ERROR: Error executing tool leer_documento:`) |
| --- | --- |
| `../backlog.json` | Solo se admite el nombre de un fichero de la carpeta de documentos, sin rutas |
| `99.md` | No existe el documento '99.md'. Usa listar_documentos para ver los nombres |

**`k` se ajusta al rango 1-8** en lugar de dar error: pedir 50 devuelve 8 fragmentos y pedir 0 devuelve 1.

## Ejercicio 2. Cliente MCP y agente

El agente lanza el servidor, descubre las tres herramientas y responde. En las tres ejecuciones usó `buscar_documentacion` una vez y dio bien lo que se preguntaba: ATL-OPS-008, martes y jueves de 22:00 a 02:00. Tardó entre 25 y 38 s.

**No todo lo que añadió es correcto.** En la primera ejecución escribió que el horario es «UTC», que no está en el documento. En las otras dos abrió con «Lunes a domingo: no se admiten cambios normales», que contradice la línea siguiente.

Los errores no cortan el bucle: una herramienta inexistente, un JSON mal escrito o una ruta prohibida vuelven al modelo como `ERROR: …`.

## Ejercicio 3. Flujo multiagente

**¿Cuántas vueltas da el revisor?** Una. Probé tres preguntas y en las tres aprobó a la primera (3 llamadas al modelo, entre 13 y 22 s).

**¿Mejora el borrador tras la corrección?** Con esas preguntas no se puede saber, porque nunca hubo corrección. Para averiguarlo le pasé al revisor cinco borradores preparados por mí, uno correcto y cuatro con un error. Una ejecución por borrador; cada modelo hizo de revisor y de redactor:

| Borrador | Revisor `granite4:micro` | Revisor `gemma3:4b` |
| --- | --- | --- |
| Correcto | Aprueba | **Lo rechaza sin motivo** |
| Plazo cambiado (jueves a las 10:00) | **Lo aprueba** | Rechaza y explica el error |
| Falta el plan de marcha atrás | **Lo aprueba** | Rechaza, sin señalar qué falta |
| Dato inventado (firma del director financiero) | **Lo aprueba** | Rechaza y explica el error |
| Sin fuente | Rechaza por casualidad: escribió «APOBRADO» | Rechaza, sin explicar que falta la fuente |

- **La corrección sí mejora el borrador cuando el revisor lo rechaza:** todos los borradores con error que se rechazaron quedaron bien tras una vuelta.
- **El punto débil es el revisor.** Con `granite4:micro` aprueba casi todo, así que su «APROBADO» no garantiza nada.
- **`gemma3:4b` es demasiado estricto:** en la segunda revisión volvió a rechazar tres borradores que ya estaban bien. Sin `MAX_REVISIONES`, el bucle podría no terminar.

**Un cambio por el camino:** al principio las notas citaban `[1]` en vez del fichero, y pedirlo en el prompt no bastó. Ahora el código cambia el número por el nombre del fichero antes de llamar al modelo. Con eso citan bien dos de las tres preguntas; en la de las ventanas de cambio el borrador termina en «Fuente: [Notas]» y el revisor lo aprueba igualmente.

**Para InfraPilot:** las reglas que se pueden comprobar con código (política, coste, citas) no deben depender de un revisor LLM.

## Ejercicio 4. Matriz de decisión

Con los pesos del fichero gana LangGraph, pero por muy poco, y basta con cambiar un peso para que gane otra opción:

| Pesos | Sin framework | LangGraph | LlamaIndex |
| --- | --- | --- | --- |
| Los del fichero | 3,58 | **3,67** | 3,58 |
| Todos iguales | 3,57 | **3,86** | 3,43 |
| Control de 2 a 4 | **3,79** | 3,71 | 3,50 |
| RAG de 3 a 4 | 3,46 | 3,61 | **3,69** |

La matriz no decide sola: hay que justificar los pesos con lo que necesita el cliente **antes** de ver el resultado. Las puntuaciones son las del ejemplo del curso, no medidas nuestras.

**LlamaIndex frente a mi RAG.** Con la pregunta de las ventanas de cambio, los dos recuperan las mismas tres secciones en el mismo orden, y LlamaIndex responde bien.

- **¿Qué troceado usa?** El del ejemplo, `MarkdownNodeParser`: un trozo por encabezado. Si no se indica, LlamaIndex trocea por tamaño. El nuestro añade a cada trozo el título del documento.
- **¿Qué prompt usa?** El que trae por defecto, en inglés. No se ve en el código: hay que pedirlo con `motor.get_prompts()`.
