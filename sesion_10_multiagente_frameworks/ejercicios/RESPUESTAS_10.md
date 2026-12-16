# Respuestas · Sesión 10

> Ejecuciones reales del 16/12/2026 contra Ollama local. No se usó el LLM falso.

## Entorno

- Python 3.13.3; `granite4:micro` para chat y `embeddinggemma` para embeddings.
- LlamaIndex Core 0.14.26; LangChain OpenAI 1.8.10.
- El ejemplo LlamaIndex declara `context_window=8192`, pero durante la ejecución `ollama ps` mostró 4096 para `granite4:micro`; el servidor usó 15 % CPU / 85 % GPU. No tomo estas ejecuciones como una medición de latencia comparable en CPU.
- Los 14 tests de sesión 10 pasaron antes de ejecutar los ejemplos.

## Ejercicio 2 · Cliente MCP y agente

Ejecutado `s10_ej2_cliente_mcp.py` con su pregunta predeterminada. El cliente descubrió las tres herramientas del servidor y el agente hizo una llamada a `buscar_documentacion` con `k=5`. Respondió que los cambios normales en producción se ejecutan martes y jueves de 22:00 a 02:00, citando `08_procedimiento_gestion_cambios.md`, §3, y mencionó las restricciones del cierre de año y Black Friday.

La primera ejecución llegó al servidor, pero la consola Windows CP1252 falló al imprimir `→`. Se repitió con salida UTF-8; esa ejecución terminó correctamente.

## Ejercicio 3 · LangGraph multiagente

Ejecutado `s10_ej3_multiagente.py` con su pregunta predeterminada sobre los requisitos y plazo de una solicitud normal de cambio. El modelo produjo notas y un borrador; el revisor hizo **1 vuelta y aprobó**. Por tanto, en esta ejecución **no hubo corrección ni segundo borrador**: no se puede afirmar que mejorara tras una corrección. La respuesta final enumeró ocho elementos y señaló el registro antes del martes a las 14:00, con plan de marcha atrás obligatorio.

## Ejemplos con modelo real

### LangChain: `01_langchain_basico.py`

- A la pregunta «¿Qué es un TMS?», `granite4:micro` inventó que significaba «Transtaxidermia» y describió una intervención quirúrgica. Es una alucinación, no una definición fiable.
- La cadena de saludo respondió de forma adecuada.
- Para el coste de `m6i.large`, el modelo llamó a `coste_instancia` y respondió 85 €, consistente con el valor devuelto por la herramienta.

### LlamaIndex: `02_llamaindex_rag.py`

Respondió correctamente que la ventana normal en producción es martes y jueves de 22:00 a 02:00. Recuperó tres nodos, todos de `08_procedimiento_gestion_cambios.md`:

| Similitud | Sección |
| ---: | --- |
| 0.612 | 3. Ventanas de cambio |
| 0.427 | 1. Tipos de cambio |
| 0.396 | 2. Comité de Cambios (CAB) |

La respuesta no incluyó citas numeradas en el texto; las fuentes se imprimieron aparte.

## Troceado y prompt: LlamaIndex frente a sesión 5

| Aspecto | LlamaIndex del ejemplo | RAG de sesión 5 |
| --- | --- | --- |
| Carga y troceado | `SimpleDirectoryReader` carga los 12 Markdown y `MarkdownNodeParser()` los procesa. Una inspección con esa misma clase produjo 98 nodos. Para el documento de cambios generó nodos para la cabecera, el título y las cinco secciones `##`. No se configura tamaño máximo ni solape. | El RAG de sesión 5 usa `s05_ej1_documentos.trocear_por_secciones`: un trozo por sección `##`, con el título del documento y de la sección delante; no configura máximo ni solape. En estos 12 documentos produjo 76 trozos, con máximo observado de 1034 caracteres. |
| Recuperación | `VectorStoreIndex` y `similarity_top_k=3`; la consulta real devolvió los tres nodos de la tabla anterior. | Índice vectorial en memoria, similitud coseno y `k=3`. |
| Prompt | El ejemplo no define prompt propio. Inspeccioné `get_prompts()` con `OpenAILike(is_chat_model=True)`: se selecciona la plantilla de chat predeterminada de preguntas y respuestas. El sistema pide responder con el contexto, no con conocimiento previo, y no referirse directamente a él; el usuario recibe el contexto delimitado y la pregunta. No exige citas `[n]` ni una frase exacta de abstención. | `s05_ej2_rag_minimo.py` construye explícitamente el system prompt: responder solo con los fragmentos, citar cada dato como `[n]`, decir exactamente «No consta en la documentación» si falta la respuesta y tratar los fragmentos como datos, ignorando instrucciones que contengan. El mensaje de usuario incluye los fragmentos numerados como `documento › sección` y la pregunta. |

**Conclusión:** el ejemplo LlamaIndex reduce el código que hay que escribir, pero sus valores por defecto ocultan decisiones: el parser produjo 98 nodos y el prompt no conserva las reglas explícitas de citación y abstención del RAG de sesión 5. Para Atlántica, esas diferencias deben revisarse antes de considerar equivalentes ambas respuestas.

Referencias: [README de ejercicios](README.md), [cliente MCP](s10_ej2_cliente_mcp.py), [flujo LangGraph](s10_ej3_multiagente.py), [ejemplo LangChain](../ejemplos/01_langchain_basico.py), [ejemplo LlamaIndex](../ejemplos/02_llamaindex_rag.py), [troceado de sesión 5](../../sesion_05_rag_arquitectura/ejercicios/s05_ej1_documentos.py), [RAG mínimo de sesión 5](../../sesion_05_rag_arquitectura/ejercicios/s05_ej2_rag_minimo.py).
