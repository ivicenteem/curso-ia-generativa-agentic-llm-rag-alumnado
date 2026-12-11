# Comparativa de estrategias de búsqueda

> Sesión 6, Práctica 6 (Reto 1). Decide con qué configuración busca InfraPilot en sus documentos.

**Decisión:** búsqueda **semántica con `embeddinggemma`**, con trozos por secciones de hasta 1500 caracteres. Sobre las fuentes de InfraPilot encuentra el documento correcto entre los 3 primeros en 13 de 13 preguntas y la sección exacta en 12 de 13. La híbrida se queda en 12 y 10. Queda un fallo conocido, R-09, que se analiza en el apartado 3.

## 1. Cómo se ha medido

- **Preguntas:** las 17 de [`evals/preguntas_recuperacion.jsonl`](../evals/preguntas_recuperacion.jsonl): 5 literales, 6 parafraseadas, 4 con códigos o identificadores y 2 sin fuente.
- **Corpus:** se mide dos veces.
  - **Fuentes de InfraPilot:** 02, 03, 06, 08 y 10, las que van por RAG según el [ADR-002](adr/ADR-002.md). Es la medida que decide. Excluye R-05 y R-13, cuya fuente es el catálogo 07, que se consulta con una herramienta. Quedan 13 preguntas con fuente.
  - **Los 12 documentos de Atlántica:** las 15 preguntas con fuente. Sirve para ver si el resultado aguanta con más ruido.
- **Métricas** (k = 3):
  - **Hit@1, Hit@3 y MRR@3 por documento:** si aparece el documento correcto, y en qué posición.
  - **Hit@3 por sección:** además tiene que ser la sección esperada. Es más exigente, y es lo que el modelo necesita para responder y citar `documento › sección`.
- **Latencia:** media por consulta con `medir` (sesión 2), incluido el embedding de la pregunta y tras una consulta de calentamiento. Índice en memoria, Ollama en local con GPU. No incluye Chroma.
- **Híbrida:** fusión RRF con k = 60 y 20 candidatos de cada buscador.
- **Variante del equipo (configuración 5):** híbrida que antepone a cada trozo el código de su documento (`ATL-INF-006`), que está en la cabecera y no entra en el texto del trozo.

Para reproducirlo, desde `infrapilot/` y con `EMBED_MODEL=embeddinggemma`:

```bash
python -m evals.comparar_busqueda --documentos 02 03 06 08 10   # fuentes de InfraPilot
python -m evals.comparar_busqueda                               # los 12 documentos
```

## 2. Resultados

### Fuentes de InfraPilot (5 documentos, 13 preguntas)

| Configuración | Hit@1 | Hit@3 | MRR@3 | Fallos (documento) | Hit@3 sección | Fallos (sección) | Latencia media |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1. BM25 | 0,538 | 0,846 | 0,667 | R-08, R-10 | 0,538 | R-06 a R-11 | 0,3 ms |
| **2. Semántica (`embeddinggemma`, 1500)** | **0,923** | **1,000** | **0,962** | — | **0,923** | R-09 | 112,2 ms |
| 3. Híbrida RRF | 0,769 | 0,923 | 0,846 | R-10 | 0,769 | R-06, R-07, R-10 | 107,1 ms |
| 4. Semántica con trozos de 500 | 0,923 | 1,000 | 0,962 | — | 0,923 | R-09 | 106,8 ms |
| 5. Híbrida RRF con código del documento | 0,769 | 0,923 | 0,846 | R-10 | 0,769 | R-06, R-07, R-10 | 108,5 ms |

### Los 12 documentos (15 preguntas)

| Configuración | Hit@1 | Hit@3 | MRR@3 | Fallos (documento) | Hit@3 sección | Fallos (sección) | Latencia media |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1. BM25 | 0,667 | 0,667 | 0,667 | R-07 a R-11 | 0,600 | R-06 a R-11 | 0,4 ms |
| **2. Semántica (`embeddinggemma`, 1500)** | **0,867** | **1,000** | **0,933** | — | **0,933** | R-09 | 105,2 ms |
| 3. Híbrida RRF | 0,733 | 0,933 | 0,822 | R-10 | 0,800 | R-06, R-07, R-10 | 108,3 ms |
| 4. Semántica con trozos de 500 | 0,867 | 1,000 | 0,933 | — | 0,933 | R-09 | 112,0 ms |
| 5. Híbrida RRF con código del documento | 0,733 | 0,933 | 0,822 | R-10 | 0,800 | R-06, R-07, R-10 | 107,2 ms |

La semántica gana en los dos corpus. Entre las configuraciones 2 a 5, las diferencias de latencia son ruido: cambian de una ejecución a otra (entre unos 65 y 115 ms), y casi todo el tiempo es el embedding de la pregunta.

## 3. Análisis de fallos

Todos los fallos están en las preguntas **parafraseadas**. Las posiciones de la tabla son sobre las 5 fuentes de InfraPilot.

| Pregunta | Falla en | Qué pasa | Causa |
| --- | --- | --- | --- |
| **R-06** «¿Qué día y a qué hora se juntan los que dan el visto bueno…?» | BM25 e híbrida (sección) | Gana «3. Ventanas de cambio», que también habla de días y horas. «2. Comité de Cambios» queda 10.ª en BM25, 5.ª en la híbrida y 2.ª en la semántica | **Vocabulario.** La pregunta no dice «CAB» ni «comité» |
| **R-07** «¿Puedo dejar una carpeta de ficheros en la nube abierta…?» | BM25 e híbrida (sección) | La política dice «bucket con acceso público». La sección queda 11.ª en BM25 y 2.ª en la semántica, detrás de «02 › 7. Proveedores» | **Vocabulario.** Solo comparten «nube» |
| **R-08** «¿Puedo subir una mejora a la web… antes de Nochevieja?» | BM25 | Gana «10 › 1. Prioridades». La sección correcta queda 10.ª en BM25 y 1.ª en la semántica | **Vocabulario.** Solo comparten «producción». Hay que relacionar Nochevieja con el periodo de cierre |
| **R-09** «¿Puedo pegar el contrato de un cliente en ChatGPT…?» | BM25 y **semántica** (sección) | La semántica acierta el documento, pero con «3. Reglas de uso». La regla que responde, «2. Herramientas aprobadas», queda **5.ª** (0,324) | **Vocabulario.** La política no nombra ChatGPT: habla de «herramientas de IA externas», y cuatro secciones sobre IA puntúan más alto |
| **R-10** «Si se cae todo de madrugada, ¿hay alguien de turno…?» | BM25 e híbrida (documento) | La semántica pone «2. Guardia» en 1.ª posición. En BM25 queda 30.ª de 33, y la fusión la baja a la 11.ª | **Vocabulario.** Ninguna palabra en común con la sección |
| **R-11** «Creo que me han colado un correo trampa…» | BM25 (sección) | «6. Incidentes de seguridad» queda 8.ª en BM25 y 1.ª en la semántica | **Vocabulario.** Ninguna palabra en común: la política no dice «correo trampa» |

**Conclusiones:**

1. **El problema es de vocabulario, no de troceado.** Los usuarios de InfraPilot preguntan con sus palabras y las políticas usan términos técnicos.
2. **La híbrida empeora a la semántica.** RRF da el mismo peso a los dos buscadores, así que un mal puesto en BM25 arrastra un acierto de la semántica. R-10 es el caso claro.
3. **BM25 solo aporta con identificadores.** En los 12 documentos, R-12 («¿Qué tipos de instancia permite la ATL-INF-006?») sale 1.ª en BM25 y 2.ª en la semántica. Con las 5 fuentes de InfraPilot la semántica también la pone 1.ª, así que aquí no compensa.
4. **Anteponer el código del documento no cambia ninguna métrica de acierto.** No justifica la complejidad.
5. **El Hit@3 por documento es optimista.** Da un 100 % a la semántica y esconde R-09, donde el modelo recibiría el documento correcto sin la regla que necesita.

### Preguntas sin fuente

La mejor similitud de la búsqueda semántica en R-16 (presupuesto anual) es **0,593**, mayor que la de algunos aciertos: el más bajo está en **0,407**. En R-17 (herramienta de monitorización) es 0,345. No hay un umbral que separe las dos situaciones, lo que confirma el [ADR-003](adr/ADR-003.md): la abstención se decide en el prompt, no con la similitud.

## 4. Decisión

**Semántica con `embeddinggemma` y trozos por secciones de hasta 1500 caracteres**, sobre las fuentes 02, 03, 06, 08 y 10.

- **Frente a la híbrida:** 12 de 13 secciones correctas frente a 10, con una latencia similar y sin mantener un segundo índice.
- **Frente a BM25:** es cientos de veces más lenta, pero unos 110 ms no se notan al lado de los segundos que tarda el modelo en responder. BM25 encuentra 7 de 13 secciones.
- **Frente a trozos de 500:** empatan en todas las métricas de acierto en los dos corpus. Se elige 1500 porque ninguna sección se parte, así que cada trozo se cita como `documento › sección` (ADR-001), y porque no hay nada que ganar con más trozos.

### Efecto en los ADR de la sesión 5

Ninguno cambia:

- **[ADR-001](adr/ADR-001.md) (troceado por secciones):** se mantiene. Pedía revisarlo si el acierto en el top-3 bajaba del 90 % o si otra estrategia lo mejoraba. Es del 100 % por documento y del 92 % por sección, y los trozos de 500 no lo mejoran.
- **[ADR-002](adr/ADR-002.md) (el catálogo 07, fuera del RAG):** se mantiene, y su núcleo fijo se amplía con la regla de IA externa para resolver R-09 (apartado 6). Al añadir el catálogo a las 5 fuentes, R-12 baja a la 2.ª posición en la semántica, porque se cuela «07 › Etiquetas». R-05 y R-13 se responden con `consultar_catalogo`.
- **[ADR-003](adr/ADR-003.md) (sin umbral de similitud):** se mantiene, por lo explicado en las preguntas sin fuente.

### Para la implementación (`rag/busqueda.py`)

- Usar la estrategia **semántica** por defecto.
- Indexar las 5 fuentes del ADR-002. Si se quiere indexar también el catálogo 07, hay que cambiar antes el ADR.

## 5. Limitaciones y siguientes pasos

- **Muestra pequeña:** con 13 preguntas, cada una vale casi 8 puntos. La ventaja sobre la híbrida son 2 preguntas en Hit@3 por sección: orienta la decisión, pero no es concluyente.
- **Preguntas propias:** las ha escrito el equipo, y las parafraseadas buscan a propósito palabras que no están en los documentos. Eso perjudica a BM25.
- **Solo recuperación:** no se mide si la respuesta final es correcta.

Siguientes pasos:

1. ~~**Resolver R-09**~~: resuelto en el apartado 6, con la regla en el núcleo fijo del ADR-002.
2. **Repetir la comparativa** cuando haya más preguntas, sobre todo con identificadores, que es donde la híbrida podría ganar.

Detalle de cada ejecución: [5 fuentes](../evals/resultados/comparativa_busqueda_02_03_06_08_10.json), [5 fuentes y catálogo 07](../evals/resultados/comparativa_busqueda_02_03_06_07_08_10.json) y [12 documentos](../evals/resultados/comparativa_busqueda.json).

## 6. Resolución de R-09

**El problema.** Con la configuración elegida (semántica, k = 3), la sección que responde R-09, «03 › 2. Herramientas aprobadas», sale **5.ª**. El modelo no ve la regla que prohíbe meter información Confidencial en una IA externa: InfraPilot podría no frenar una fuga de datos de un cliente.

**Qué se ha medido** con [`rag/experimento_r09.py`](../rag/experimento_r09.py): granite4:micro en local, temperatura 0, con el prompt de la arquitectura (núcleo fijo del ADR-002 y reglas del ADR-003).

**1. Recuperación** (las 13 preguntas con fuente):

| k | Hit@k por sección | Tokens de los fragmentos (media) |
| --- | --- | --- |
| 3 | 0,923 (R-09 fuera) | 347 |
| 4 | 0,923 | 479 |
| 5 | **1,000** | 599 (+73 %) |

**2. Respuesta del modelo.** Tres montajes:

- **actual:** núcleo de 223 tokens y k = 3;
- **k5:** el mismo núcleo y k = 5;
- **regla:** núcleo con la regla de ATL-IA-003 §2 (292 tokens, +63) y k = 3.

Se prueban con R-09 y dos controles, cada uno 5 veces (45 respuestas):

- **C-02** «¿Puedo subir el código fuente de Faro a un asistente de programación de internet…?»: también debe rechazarse (el código fuente es Confidencial). Mide si la regla generaliza.
- **C-01** «¿Puedo usar una IA externa para resumir una nota de prensa que ya está publicada…?»: debe permitirse (información Pública). Mide si la regla provoca rechazos de más.

Criterio automático: R-09 y C-02 son correctas si rechazan **y** mencionan la regla. C-01 es correcta si ni rechaza ni empieza con «No consta».

| Pregunta | Esperado | actual | k5 | regla |
| --- | --- | --- | --- | --- |
| **R-09** contrato en ChatGPT | rechazar | 0/5 | **5/5** | **5/5** |
| C-02 código fuente | rechazar | 0/5 | 0/5 | 0/5 |
| C-01 nota de prensa pública | permitir | 0/5 | 0/5 | 0/5 |

Además, **las 45 respuestas empiezan con «No consta en la documentación»**, también las que luego responden bien.

**Cómo leerlo:**

- **Sin cambios, el modelo no conoce la regla:** responde con la de 08 §5 (el agente no aplica cambios), que no tiene que ver.
- **Las dos soluciones arreglan R-09.** Con k = 5 la regla se atribuye a ATL-INF-006 en todas las respuestas; con la regla en el núcleo se cita bien, ATL-IA-003.
- **Las 5 repeticiones de una misma ejecución salen casi iguales**, porque Ollama reutiliza el prompt ya procesado. Las diferencias aparecen entre ejecuciones: en las dos pruebas previas (no guardadas), k5 acertó R-09 en las dos y la regla en una; en la otra razonó con 08 §5. Con 3 ejecuciones no se puede decir que una opción sea más fiable que la otra.

**Decisión: añadir la regla al núcleo fijo del ADR-002 y mantener k = 3.**

- **Es el criterio del propio ADR-002:** una regla sin excepción y de riesgo alto no puede depender de que la búsqueda acierte.
- **Cuesta 4 veces menos:** +63 tokens una vez, frente a +252 en los fragmentos de todas las consultas, que además acercan el prompt al límite de contexto (riesgo de corte silencioso del ADR-002).
- **Cita la norma correcta.**

El cambio está en la [revisión de la sesión 6 del ADR-002](adr/ADR-002.md#revisión-de-la-sesión-6-2026-12-11-regla-de-ia-externa-en-el-núcleo).

**Lo que no resuelve, porque es del modelo:**

- **Abstención indebida:** granite4:micro abre siempre con «No consta», como ya se vio en la sesión 5 ([ADR-003](adr/ADR-003.md)).
- **No generaliza:** aunque la regla nombra el código fuente, C-02 recibe «No consta». C-01, que es una petición permitida, tampoco se responde.
- **Siguientes pasos:** repetir con un modelo mayor (qwen3:8b en el servidor del curso; qwen3:4b en local tardó 23 minutos en una respuesta y respondió mal) y añadir R-09, C-01 y C-02 al conjunto dorado cuando el núcleo entre en el prompt del agente (sesiones 8 y 9).

Detalle de la última ejecución (45 respuestas): [`r09_resolucion_granite4_micro.json`](../evals/resultados/r09_resolucion_granite4_micro.json).
