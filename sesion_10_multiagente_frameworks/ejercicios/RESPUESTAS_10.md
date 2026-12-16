# Sesión 10 · Respuestas de los ejercicios 1 a 4

Ejecutado el 16/12/2026 en local, con `granite4:micro` y `embeddinggemma` en Ollama (Mac Intel, solo CPU). Versiones: `mcp` 2.x, `langgraph` 1.x y `llama-index-core` 0.14.26.

**Pruebas:** `pytest sesion_10_multiagente_frameworks -v` → **14 de 14 pasan**.

## Ejercicio 1. Servidor MCP propio

**Decisiones de la implementación:**

- **`leer_documento` tiene dos barreras.** La primera rechaza cualquier nombre con `/`, `\` o `..` (`PermissionError`), así que no se puede pedir `../backlog.json`, `..\..\.env` ni `/etc/passwd`. La segunda resuelve la ruta y comprueba que su carpeta es exactamente la de documentos, por si un enlace simbólico apuntara fuera. Un documento que no existe da `FileNotFoundError` y dice que se use `listar_documentos`.
- **`buscar_documentacion` limita `k` entre 1 y 8** antes de buscar: el cliente no puede pedir medio corpus de una vez.
- **`listar_documentos` e `indice`** leen la cabecera (`titulo`, `codigo`) de cada documento, ordenados por nombre de fichero. El índice se publica como el recurso `atlantica://indice`.
- **Los docstrings son el contrato** que ve el modelo: el de `leer_documento` le dice que solo acepta nombres de fichero y le da un ejemplo.

Es como exponer un servicio REST en Java: el cliente solo ve la interfaz (nombre, parámetros y descripción), no la implementación. La diferencia es que aquí quien lee esa interfaz es un modelo.

## Ejercicio 2. Cliente MCP y agente

**Ejecución real** (`python sesion_10_multiagente_frameworks/ejercicios/s10_ej2_cliente_mcp.py`, 98 s):

- El cliente lanzó el servidor como proceso y descubrió sus 3 herramientas: `listar_documentos`, `leer_documento` y `buscar_documentacion`.
- El agente hizo **una llamada**: `buscar_documentacion({"consulta": "cambios en producción", "k": 5})`.
- Respuesta: el documento es el **Procedimiento de gestión de cambios** (`08_procedimiento_gestion_cambios.md`) y la ventana es **martes y jueves de 22:00 a 02:00**, solo emergencias del 15 de diciembre al 7 de enero y en la semana del Black Friday. Todo eso es correcto.
- **Pero añadió «(horario UTC)»**, y el documento no dice nada de zonas horarias. Es un dato inventado dentro de una respuesta correcta: MCP cambia cómo se llama a las herramientas, no lo que el modelo hace con el resultado.

**Decisiones:**

- `mcp_a_openai` quita el `title` del esquema y de cada propiedad: el formato de OpenAI no lo necesita y el modelo recibe menos ruido.
- `texto_resultado` antepone «ERROR: » cuando `is_error` es verdadero, igual que en las sesiones 8 y 9, para que el modelo distinga un fallo de un resultado.
- En `agente_mcp`, un argumento que no es JSON o un fallo del transporte vuelve al modelo como `ERROR: …` en lugar de romper el bucle. Si se agotan los pasos, `terminado` es `False`.

## Ejercicio 3. Flujo multiagente con LangGraph

**Ejecuciones reales** con la pregunta del fichero («¿Qué tiene que incluir una solicitud de cambio normal y cuándo se presenta?»):

| Ejecución | Segundos | Vueltas del revisor | Aprobado | Qué hizo el redactor |
| --- | ---: | ---: | --- | --- |
| 1 | 71 | 1 | Sí | Copió las notas tal cual, con el encabezado «Notas del investigador:» |
| 2 | 37 | 1 | Sí | Igual: copió las notas |
| 3 | 62 | 1 | Sí | Reescribió la lista y **añadió explicaciones que no estaban en las notas** («Detalle de lo que se va a cambiar o agregar»…) |

**¿Cuántas vueltas da el revisor?** Una en las tres ejecuciones: aprobó siempre a la primera.

**¿Mejora el borrador tras la corrección?** Con el modelo real no hubo ninguna corrección, así que no se pudo ver. El camino de la corrección sí está probado con el modelo falso (`test_ej3_flujo_con_una_correccion`): la corrección llega al redactor como «Correcciones del revisor: …» y el segundo borrador es el que queda. `test_ej3_para_en_el_maximo_de_revisiones` comprueba que el flujo para en `MAX_REVISIONES` aunque no se apruebe.

**Lo que enseña:** el revisor usa el mismo modelo pequeño que el redactor y es demasiado indulgente. Aprobó borradores que no citan el documento, aunque su prompt lo exige, y uno que añadía texto que no estaba en las notas. Las notas del investigador tampoco llevaban el documento de origen. Un revisor que es otro LLM no es una garantía. Lo que tiene que cumplirse siempre (que cite un documento, que no haya cifras que no estén en las notas) conviene comprobarlo en código, como hacen los guardarraíles de InfraPilot.

**Implementación:** cada nodo devuelve solo las claves que cambia. La arista condicional `siguiente` termina si está aprobado o si `iteraciones >= MAX_REVISIONES`. `construir_grafo` cierra `buscar` en el nodo del investigador con una lambda: así el grafo no depende de una búsqueda concreta y los tests le pasan una falsa.

## Ejercicio 4. Matriz de decisión

Salida real de `python sesion_10_multiagente_frameworks/ejercicios/s10_ej4_matriz_decision.py`, con los pesos de ejemplo:

| Criterio | Peso | Sin framework | LangGraph | LlamaIndex |
| --- | ---: | ---: | ---: | ---: |
| simplicidad | 0.17 | 5 | 3 | 3 |
| control | 0.17 | 5 | 4 | 3 |
| depuracion | 0.17 | 4 | 4 | 3 |
| rag | 0.25 | 2 | 3 | 5 |
| multiagente | 0.08 | 2 | 5 | 3 |
| ecosistema | 0.08 | 2 | 5 | 4 |
| estabilidad | 0.08 | 5 | 3 | 3 |
| **Total** | 1.00 | 3.58 | 3.67 | 3.58 |

Ranking: `[('LangGraph', 3.67), ('LlamaIndex', 3.58), ('Sin framework', 3.58)]`.

- **La diferencia es de 0,09 puntos.** Con estos pesos casi da igual: un punto de más en un criterio le da la vuelta. Por eso la práctica pide justificar los pesos con las necesidades del cliente y las puntuaciones con lo medido.
- **El empate entre LlamaIndex y Sin framework (3,58)** se resuelve por nombre, como pide el enunciado, para que el resultado no dependa del orden de entrada.
- `normalizar_pesos` rechaza pesos negativos o que sumen 0; `puntuar` rechaza una puntuación que falte o que esté fuera de 1-5. Una matriz con un hueco no debería dar un número.

## Ejemplos

**`01_langchain_basico.py` (30 s).**

- A «¿Qué es un TMS?», sin contexto, el modelo respondió que es una «Transtaxidermia», un procedimiento quirúrgico. Es inventado: en logística, TMS es un sistema de gestión del transporte. Sin documentos ni herramientas, el modelo se inventa la respuesta.
- La plantilla con `|` funcionó: saludó como asistente de Atlántica.
- Con `@tool`, el modelo llamó a `coste_instancia({"tipo": "m6i.large"})` y respondió **85 €**, el dato de la herramienta. LangChain genera el esquema a partir de la firma y el docstring, igual que nuestro `Registro`.

**`02_llamaindex_rag.py` (84 s).** La respuesta es correcta: ventanas de martes y jueves de 22:00 a 02:00, fuera de ellas solo cambios estándar y de emergencia, y solo emergencias en el cierre de año y en el Black Friday. Recuperó 3 fragmentos del documento 08 (puntuaciones 0,616, 0,423 y 0,382).

**Comparado con mi RAG de la sesión 5:** son **31 líneas** frente a **265** (`s05_ej1_documentos.py` y `s05_ej2_rag_minimo.py`). **¿Sabes qué troceado y qué prompt ha usado?** El troceado sí, porque el ejemplo lo pone explícito; el prompt no sin buscarlo en la librería:

- **Troceado:** `MarkdownNodeParser`, que corta por encabezados de Markdown sin límite de tamaño ni solape. Con los 12 documentos salen **98 trozos** (el más largo, 977 caracteres). Se parece a mi troceado por secciones de la sesión 5, pero el título del documento no se añade a cada trozo y la cabecera YAML (`titulo`, `codigo`…) entra como texto en el primero.
- **Prompt:** el ejemplo no define ninguno. Como el modelo se declara de chat (`is_chat_model=True`), LlamaIndex usa su plantilla de chat por defecto, en inglés. El mensaje de sistema dice que responda con el contexto y no con conocimiento previo, y además **«Never directly reference the given context in your answer»**: le pide justo lo contrario de citar la fuente. Tampoco le dice qué hacer si el contexto no tiene la respuesta.

Para Atlántica eso importa, porque las citas `[n]` y la abstención con una frase fija (ADR-003) eran requisitos de nuestro RAG. Menos código, a cambio de decisiones que quedan ocultas y que, por defecto, van en contra de lo que necesitamos.

*Corrección del 16/12:* en la primera versión de esta respuesta puse que troceaba con `SentenceSplitter` (1.024 tokens con 200 de solape) y cité la plantilla que no era. Eso es lo que LlamaIndex hace por defecto, pero el ejemplo pasa `transformations=[MarkdownNodeParser()]` y usa un modelo de chat. Lo vi al revisar las respuestas de Cris y Fio, y lo comprobé en el código del ejemplo y en la librería.
