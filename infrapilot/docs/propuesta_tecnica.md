# Propuesta técnica · <reto>

> Sesión 13. Documento que entregaríais al cliente para aprobar el paso a piloto.

## 1. Arquitectura

```mermaid
flowchart LR
    U[Usuario] --> UI[Interfaz Streamlit]
    UI --> AG[Agente]
    AG --> G[Guardarraíles]
    AG --> RAG[(Índice RAG)]
    AG --> TOOLS[Herramientas]
    AG --> LLM[Motor de inferencia]
    TOOLS --> SIS[Sistemas de Atlántica]
```

<Explicación de cada componente en 1-2 líneas.>

## 2. Modelo y motor de inferencia

| Decisión | Elección | Alternativas evaluadas | Evidencia (métrica) |
| --- | --- | --- | --- |
| Modelo de chat | | | |
| Modelo de embeddings | | | |
| Motor en desarrollo | Ollama / LM Studio | | |
| Motor en piloto | Ollama servidor / vLLM / Colibri | | Prueba de carga |

## 3. RAG

El RAG solo responde a dudas de **normativa** (herramienta `buscar_documentacion`). Lo demás no pasa por él ([ADR-002](adr/ADR-002.md)):

- **Las reglas sin excepción** van fijas en el prompt de sistema: regiones, etiquetas, nada público, `pro` por el CAB, el agente no aplica cambios y nada Confidencial en IA externa.
- **El catálogo, los costes y la conformidad** los dan las herramientas.

| Aspecto | Decisión | Por qué |
| --- | --- | --- |
| Fuentes | 5 documentos de Atlántica: 02 seguridad de la información, 03 uso de IA, 06 infraestructura en la nube, 08 gestión de cambios y 10 incidencias. 33 trozos. El catálogo (07) va por herramienta y `peticiones.jsonl` no se indexa | Son la prosa que hay que citar y cambia poco. El catálogo cambia cada mes y sus cifras las calcula el código. `peticiones.jsonl` tiene correos personales y las respuestas esperadas, que contaminarían la evaluación ([ADR-002](adr/ADR-002.md)) |
| Troceado | Por secciones `##`, de hasta 1500 caracteres (las más largas se dividen por párrafos). Cada trozo empieza con «título del documento — sección» | Cada trozo es una regla entera y se cita como `documento › sección`. Con tamaño fijo (800, solape 100), 41 de 44 trozos mezclaban secciones y 22 empezaban a mitad de palabra ([ADR-001](adr/ADR-001.md)) |
| Modelo de embeddings | `embeddinggemma`, en local con Ollama | Multilingüe y pequeño (621 MB). Ningún texto sale del portátil |
| Búsqueda | Semántica (similitud coseno) sobre Chroma | Hoy es la mejor de las cinco configuraciones medidas: hit@3 de 1,000, frente a 0,846 con BM25 y 0,923 con la híbrida RRF (tabla de abajo) |
| `k` | 3 | Medido en la sesión 6: k = 5 costaba 4 veces más y alargaba el prompt, con riesgo de que el contexto se corte sin avisar ([ADR-002](adr/ADR-002.md), revisión de la sesión 6) |
| Actualización | Incremental por huella (`python -m rag.ingesta`): SHA-256 del texto, la cabecera, el modelo de embeddings y el tamaño de trozo | Solo se reprocesan los documentos nuevos o modificados y se borran los eliminados. Si cambia el modelo de embeddings, se reindexa todo, porque los vectores de dos modelos no son comparables |

### Calidad de la recuperación (18/12/2026)

`python -m evals.comparar_busqueda --documentos 02 03 06 08 10`, con `embeddinggemma` en Ollama local. Son las 13 preguntas con fuente de `evals/preguntas_recuperacion.jsonl` cuya fuente está en el índice: R-05 y R-13 quedan fuera, porque su fuente no se indexa. Resultado completo en [`evals/resultados/comparativa_busqueda_s13.json`](../evals/resultados/comparativa_busqueda_s13.json).

| Configuración | Hit@1 | **Hit@3** | MRR@3 | Hit@3 por sección | Latencia media |
| --- | --- | --- | --- | --- | --- |
| **Semántica, trozos de 1500 (la de la app)** | 0,923 | **1,000** (13 de 13) | 0,962 | 0,923 (falla R-09) | 63 ms |
| BM25, trozos de 1500 | 0,538 | 0,846 | 0,667 | 0,538 | 0,2 ms |
| Híbrida RRF k = 60, trozos de 1500 | 0,769 | 0,923 | 0,846 | 0,769 | 62 ms |

**Hit@3 de hoy: 1,000.** En las 13 preguntas, el documento correcto sale entre los 3 primeros. Tiene límites:

- **13 preguntas son pocas.** Un fallo bajaría la métrica a 0,923.
- **Con la sección es más exigente:** 0,923. En R-09 sale el documento correcto, pero no la sección.
- **El script usa la misma configuración que la app,** pero con un índice en memoria, no con el Chroma de la app.
- **La puntuación no sirve para abstenerse.** La pregunta sin fuente R-16 obtiene 0,595 de similitud, más que el acierto más bajo de las preguntas con fuente, que se queda en 0,407. La abstención tiene que decidirse por otra vía, no con un umbral de similitud.

## 4. Herramientas y permisos

| Herramienta | Permiso | Confirmación humana |
| --- | --- | --- |

## 5. Guardarraíles

<Por capas: entrada, herramientas, salida. Resultado del red teaming.>

## 6. Framework

<Enlace al ADR de la sesión 10 (`docs/adr/0001-...md`).>

## 7. Requisitos de hardware y despliegue

| Escenario | Usuarios simultáneos | Hardware | Latencia p95 medida |
| --- | --- | --- | --- |
| Desarrollo | 1 | Portátil 16 GB | |
| Piloto | | | |
| Producción | | | |
