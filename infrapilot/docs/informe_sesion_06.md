# Informe de la sesión 6: embeddings y búsqueda

Equipo 2 · R2 InfraPilot · 11/12/2026 · Entregado en `inaki` con los PR #39, #40 y #41. El detalle completo está en [`comparativa_busqueda.md`](comparativa_busqueda.md).

## Resultado en una frase

InfraPilot buscará con **búsqueda semántica (`embeddinggemma`) sobre trozos por secciones**. En las fuentes de InfraPilot encuentra el documento correcto entre los 3 primeros en **13 de 13** preguntas y la sección exacta en **12 de 13**. La híbrida se queda en 12 y 10, y BM25 en 11 y 7.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`evals/preguntas_recuperacion.jsonl`](../evals/preguntas_recuperacion.jsonl) | Cris (#39) | 17 preguntas: 5 literales, 6 paráfrasis, 4 con códigos y 2 sin fuente. Cada sección comprobada contra el título `##` del documento |
| [`docs/comparativa_busqueda.md`](comparativa_busqueda.md) y [`evals/comparar_busqueda.py`](../evals/comparar_busqueda.py) | Alex (#41) | 5 configuraciones medidas en dos corpus, análisis de fallos y decisión |
| [`rag/busqueda.py`](../rag/busqueda.py) y [`tests/test_busqueda.py`](../tests/test_busqueda.py) | Fiorella (#40) | Búsqueda persistente en Chroma con filtros por documento y 3 pruebas |

## 1. Preguntas de evaluación

- **Literales (R-01 a R-05):** usan las palabras del documento. Ejemplo: «¿Qué pasa con una solicitud de cambio sin plan de marcha atrás?».
- **Paráfrasis (R-06 a R-11):** como lo diría un empleado. Ejemplos: «los que dan el visto bueno» (el CAB), «carpeta abierta» (un bucket público), «correo trampa» (un incidente de seguridad).
- **Códigos (R-12 a R-15):** ATL-INF-006, m6i.large, ATL-OPS-008 y P1. En R-12, el código ATL-INF-006 solo aparece en la cabecera del documento 06, que no se indexa.
- **Sin fuente (R-16 y R-17):** el presupuesto anual de la nube y la herramienta de monitorización.
- **Exclusión a propósito:** no hay preguntas sobre los días de copia de seguridad, porque la política 02 (35 días) y la 06 (30 días) se contradicen.

## 2. Comparativa

**Condiciones:**

- **Corpus:** las 5 fuentes que van por RAG según el [ADR-002](adr/ADR-002.md) (02, 03, 06, 08 y 10), con 13 preguntas.
- **Prueba de robustez:** los 12 documentos de Atlántica, con 15 preguntas.
- **Métricas:** k = 3. Además del acierto por documento, se mide el **acierto por sección**, que es lo que el modelo necesita para citar.

| Configuración | Hit@1 | Hit@3 | MRR@3 | Hit@3 sección | Latencia |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0,538 | 0,846 | 0,667 | 0,538 | 0,3 ms |
| **Semántica (`embeddinggemma`, 1500 caracteres)** | **0,923** | **1,000** | **0,962** | **0,923** | 112 ms |
| Híbrida RRF | 0,769 | 0,923 | 0,846 | 0,769 | 107 ms |
| Semántica con trozos de 500 | 0,923 | 1,000 | 0,962 | 0,923 | 107 ms |
| Híbrida con el código del documento (variante del equipo) | 0,769 | 0,923 | 0,846 | 0,769 | 109 ms |

Con los 12 documentos el orden no cambia: la semántica llega a 1,000 de Hit@3, la híbrida a 0,933 y BM25 a 0,667.

## 3. Análisis de fallos

**Todos los fallos están en las paráfrasis y todos son de vocabulario**, no de troceado:

| Pregunta | Qué pasa |
| --- | --- |
| R-06, R-07, R-08 y R-11 | BM25 no encuentra la sección porque no comparte palabras con la pregunta (Nochevieja frente a periodo de cierre; carpeta frente a bucket). La semántica las pone 1.ª o 2.ª |
| R-10 «¿hay alguien de turno de madrugada?» | La semántica pone «Guardia» 1.ª; BM25 la deja 30.ª de 33 y **la fusión la baja a la 11.ª**. Es el caso que muestra que la híbrida empeora a la semántica |
| **R-09** «¿puedo pegar un contrato en ChatGPT?» | **El único fallo de la semántica.** Acierta el documento, pero la regla que responde («2. Herramientas aprobadas») sale 5.ª, porque la política dice «herramientas de IA externas» y no «ChatGPT» |

**Conclusiones:**

1. **La híbrida resta.** RRF da el mismo peso a los dos buscadores, así que un mal puesto en BM25 arrastra un acierto de la semántica.
2. **BM25 solo ayuda con identificadores.** En los 12 documentos, R-12 sale 1.ª con BM25 y 2.ª con la semántica; en las fuentes de InfraPilot la semántica ya la pone 1.ª.
3. **Anteponer el código del documento no mejora ninguna métrica.** No compensa la complejidad.
4. **El acierto por documento es optimista:** da un 100 % y esconde R-09.

**Preguntas sin fuente:** la mejor similitud en R-16 (0,593) supera a la de algunos aciertos, que bajan hasta 0,407. Ningún umbral separa los dos casos, así que **se confirma el [ADR-003](adr/ADR-003.md)**: la abstención se decide en el prompt, no con la similitud.

## 4. Implementación

`rag/busqueda.py` expone `buscar(pregunta, k)`:

- **Base vectorial:** colección Chroma persistente en `indices/chroma`.
- **Qué indexa:** solo las 5 fuentes de InfraPilot.
- **Estrategia:** semántica por defecto; BM25 e híbrida siguen disponibles para comparar.
- **Filtros predefinidos por documento:** seguridad e IA (02 y 03), operaciones (08 y 10) y normativa.

`tests/test_busqueda.py` tiene 3 pruebas:

1. las preguntas de evaluación recuperan su fuente;
2. el filtro limita los resultados a los documentos pedidos;
3. no se recalculan los embeddings de trozos ya indexados.

## 5. Efecto en los ADR

Ninguno cambia:

- **[ADR-001](adr/ADR-001.md) (troceado por secciones):** se mantiene. Los trozos de 500 empatan, y con 1500 ninguna sección se parte, así que la cita `documento › sección` sigue funcionando.
- **[ADR-002](adr/ADR-002.md) (el catálogo fuera del RAG):** se mantiene. Si se añade el catálogo 07, R-12 baja a la 2.ª posición.
- **[ADR-003](adr/ADR-003.md) (sin umbral de similitud):** se mantiene, confirmado con R-16 y R-17.

## 6. Limitaciones y siguientes pasos

- **Muestra pequeña:** 13 preguntas, así que cada una vale casi 8 puntos. La ventaja sobre la híbrida son 2 preguntas: orienta la decisión, pero no es concluyente.
- **Preguntas propias:** las paráfrasis evitan a propósito las palabras de los documentos, y eso perjudica a BM25.
- **Solo se mide la recuperación,** no la calidad de la respuesta final.

Pendiente:

1. ~~**Resolver R-09**~~: resuelto con la regla de IA externa en el núcleo fijo del ADR-002 (Iñaki). Ver [`comparativa_busqueda.md` §6](comparativa_busqueda.md#6-resolución-de-r-09).
2. **Repetir la comparativa** con más preguntas de identificadores, que es donde la híbrida podría ganar.
