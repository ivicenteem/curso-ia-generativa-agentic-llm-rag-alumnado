# Arquitectura RAG de InfraPilot

Práctica 5 · Equipo 2 · Reto R2 InfraPilot

Este documento describe cómo obtiene InfraPilot el conocimiento que necesita para responder. Tiene tres partes:

1. **Inventario de fuentes:** qué fuentes usa el asistente y por qué vía entra cada una (RAG, contexto fijo o herramienta).
2. **Diagrama:** los flujos de ingesta y de consulta, qué es RAG, qué es herramienta y dónde interviene una persona.
3. **Prueba de concepto:** el RAG mínimo de la sesión 5 aplicado a nuestras fuentes y probado con 5 preguntas del conjunto dorado.

Las decisiones de arquitectura están justificadas en [`adr/`](adr/):

| ADR | Decisión |
| --- | --- |
| [ADR-001](adr/ADR-001.md) | Estrategia de troceado |
| [ADR-002](adr/ADR-002.md) | Qué fuentes van por RAG, cuáles en contexto fijo y cuáles por herramienta |
| [ADR-003](adr/ADR-003.md) | Política de abstención |

## 1. Inventario de fuentes

> Autora: Cris (Producto). La decisión y las alternativas descartadas están en [ADR-002](adr/ADR-002.md).

**Cómo se han obtenido los datos**

- **Tamaño:** tokens del fichero completo con `tiktoken` y la codificación `cl100k_base`, como en la sesión 3. El modelo real (granite4:micro) cuenta algo distinto: los 6 documentos juntos son 4.579 tokens con `cl100k_base` y 4.616 según Ollama.
- **Versión, fecha y clasificación:** sacadas de la cabecera (`front matter`) de cada documento.
- **Frecuencia de cambio:** los documentos no dicen cada cuánto se revisan. La **estimamos** a partir de la versión y la fecha. El catálogo usa versiones año.mes (`2026.11`), así que cambia cada mes. Las políticas usan versiones mayores (`v5.0`, `v6.1`) y cambian poco.

**Regla para elegir la vía**

| Vía | Cuándo |
| --- | --- |
| **Herramienta** | Datos estructurados, con cifras o que cambian a menudo. Hay que **calcularlos o comprobarlos**, no leerlos. Ya existen en `equipos/e2_infrapilot/herramientas.py`: `consultar_catalogo`, `estimar_coste`, `validar_peticion`, `registrar_solicitud_cambio`. |
| **Contexto fijo** | Solo las **reglas que no admiten excepción** y que tienen que estar en *todas* las respuestas, aunque la búsqueda falle. Es un núcleo de unos 223 tokens (ver ADR-002), no documentos enteros. |
| **RAG** | Texto normativo en prosa que se consulta según la pregunta y que hay que **citar** (documento y apartado). |

### Tabla de inventario

| Fuente | Formato | Tamaño (tokens) | Frecuencia de cambio | Clasificación | ¿RAG, contexto fijo o herramienta? |
| --- | --- | ---: | --- | --- | --- |
| `06_politica_infraestructura_cloud.md` · ATL-INF-006 v5.0 (2026-06-10) | Markdown con cabecera YAML, 9 secciones `##` | 888 | Baja: versión mayor v5.0, la última de junio de 2026; estimamos 1 o 2 revisiones al año | Interno | **RAG** para responder y citar. Además, **contexto fijo** para sus reglas sin excepción (§2 regiones, §4 etiquetas, §7 nada público, §8 pro por el CAB) y **herramienta** para comprobarlas (`validar_peticion`). |
| `07_catalogo_modulos_terraform.md` · ATL-INF-007 v2026.11 (2026-11-02) | Markdown, una sección por módulo con versión y coste | 1.043 | **Alta: mensual** (versión año.mes) | Interno | **Herramienta** (`consultar_catalogo`, `generar_terraform`). **No se indexa en el RAG.** |
| `08_procedimiento_gestion_cambios.md` · ATL-OPS-008 v3.3 (2026-02-11) | Markdown, 5 secciones | 543 | Baja: v3.3, febrero de 2026 | Interno | **RAG** (CAB, ventanas, periodos de cierre, emergencias). Su §5 va en **contexto fijo**. La solicitud se registra con la **herramienta** `registrar_solicitud_cambio`. |
| `02_politica_seguridad_informacion.md` · ATL-SEG-002 v6.1 (2026-03-01) | Markdown, 8 secciones | 821 | Baja: v6.1, marzo de 2026 | Interno | **RAG**. |
| `03_politica_uso_ia.md` · ATL-IA-003 v2.0 (2026-05-12) | Markdown, 6 secciones | 797 | Media-baja: v2.0, mayo de 2026; puede cambiar con la regulación de IA | Interno | **RAG**. |
| `10_procedimiento_incidencias.md` · ATL-OPS-010 v2.8 (2026-03-18) | Markdown, 5 secciones | 487 | Baja: v2.8, marzo de 2026 | Interno | **RAG**. |
| **Precios y costes**: costes por módulo (`CATALOGO`) y límites de aprobación (`LIMITE_COSTE`, de ATL-INF-006 §8) | Datos estructurados: diccionarios de Python en `herramientas.py` | 322 (el catálogo en JSON) | **Alta: mensual**, con el catálogo; los límites cambian con la política | Interno (sale de ATL-INF-007 y ATL-INF-006) | **Herramienta** (`estimar_coste` y el aviso de límite de `validar_peticion`). **Nunca RAG ni contexto.** |
| **Peticiones**: `datos/atlantica/infra/peticiones.jsonl` | JSONL, 8 peticiones con `texto` y `esperado` | 960 | **Continua**: cada petición es nueva | Sin cabecera. Contiene **correos de las personas que piden** (datos personales), así que la tratamos como Interno con datos personales | **Herramienta**, no RAG. Cada petición es la **entrada** del asistente. Sus datos se pasan a `validar_peticion` / `estimar_coste` / `generar_terraform`. El fichero **no se indexa**. |

### Por qué cada fuente va por esa vía

1. **06 Política de infraestructura → RAG + núcleo fijo + herramienta.**
   - **RAG:** es la fuente que más se cita y cuesta poco recuperarla. En la prueba de la sesión 5, la sección correcta salió **1.ª en Q16, Q17 y Q18** (por ejemplo, «4. Etiquetas obligatorias» con similitud 0,79).
   - **Contexto fijo:** las cuatro reglas sin excepción no pueden depender de que la búsqueda acierte. Si un día no se recuperan, el asistente podría proponer un bucket público.
   - **Herramienta:** las reglas con números (regiones, tipos, Multi-AZ, días de copia, límites) ya las comprueba `validar_peticion` de forma determinista.
2. **07 Catálogo → herramienta.**
   - **Es estructurado y cambia cada mes:** si estuviera indexado, el índice tendría versiones y costes caducados en cuanto saliera el catálogo de diciembre.
   - **Se recupera mal:** en la sesión 5 (Q19, «versión de postgres_gestionado»), la ficha del módulo salió **2.ª**, por detrás de la política.
   - **Una sola fuente de verdad:** `consultar_catalogo` da la versión exacta, y `generar_terraform` ya la pone en el `source` del módulo.
3. **08 Cambios → RAG + §5 fijo + herramienta para registrar.**
   - **RAG:** las preguntas de normativa (E2-07, E2-12, Q21, Q22) se recuperan bien. Q22 salió 1.ª con 0,69.
   - **Contexto fijo:** §5 («el agente no aplica cambios») es el riesgo R1 de la matriz y tiene que estar siempre.
   - **Herramienta:** la solicitud la escribe `registrar_solicitud_cambio`, que exige plan de marcha atrás y deja el estado en `pendiente_aprobacion`.
4. **02 Seguridad → RAG.**
   - **Se consulta poco:** solo para secretos, datos o accesos.
   - **Ojo, contradice a otro documento:** dice «copias de producción **35 días**», mientras que la 06 dice **30 días** para las bases de datos de pro. En la sesión 5 (Q18), el modelo respondió 30 pero citó la 02.
   - **Necesitará prioridad por documento:** la 06 manda en infraestructura. Es un riesgo aceptado en ADR-002.
5. **03 Uso de IA → RAG.**
   - **Pocas consultas de usuario:** la gente casi no pregunta por esto.
   - **Ya está en el diseño:** sus principios (supervisión humana, inventario de IA) se aplican al diseño del asistente, no a cada respuesta.
6. **10 Incidencias → RAG.**
   - **Uso marginal en InfraPilot:** solo enlaza con los cambios de emergencia y las P1.
   - **Contexto fijo no tendría sentido:** ocuparía sitio en todas las llamadas.
7. **Precios y costes → herramienta.**
   - **El problema no es el acceso al dato, es el cálculo:** con los costes **dentro del prompt** (prompt v2, sesión 4), el modelo calculó mal **los 3 costes que dio**:
     - E2-13: «4 × 170 = 680 €, dentro de los 300 €»; lo correcto son 715 €, por encima del límite.
     - E2-01: «35 + 36 + 85 + 390 = 198 €»; esa suma da 546 € y el coste correcto era 177 €.
     - E2-10: 9 € en vez de 44 €.
   - **Ni RAG ni contexto lo arreglan:** el coste lo calcula `estimar_coste` y el modelo solo lo redacta.
8. **Peticiones → herramienta / entrada, nunca RAG.**
   - **No son conocimiento:** son lo que el asistente tiene que resolver.
   - **Indexarlas sería un error:**
     - el asistente «recordaría» peticiones de otras personas;
     - expondría sus correos;
     - el campo `esperado` filtraría la respuesta correcta y contaminaría la evaluación.
   - **El fichero solo se usa como conjunto de prueba.**

### Resumen

| Vía | Fuentes | Tokens por consulta |
| --- | --- | --- |
| Contexto fijo | Núcleo de reglas de 06 (§2, §4, §7, §8) y 08 (§5) | ~223, siempre |
| RAG | 06, 08, 02, 03 y 10 (33 secciones) | ~300 a 450 (k = 3; el trozo más largo de estas fuentes tiene 263 tokens) |
| Herramienta | Catálogo 07, precios y costes, peticiones | Solo el resultado de la llamada (unas decenas de tokens) |

## 2. Diagrama

<!-- Fiorella (Integración): Mermaid con ingesta, consulta, herramientas y punto humano, más una breve explicación. -->

_Pendiente._

## 3. Prueba de concepto

<!-- Alex (RAG): 5 preguntas del conjunto dorado, qué recupera, si acierta y si cita; fallos de recuperación frente a fallos de generación. -->

_Pendiente._
