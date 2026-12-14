# Informe de la sesión 5: arquitectura RAG y ADR

Equipo 2 · R2 InfraPilot · 10/12/2026 · Entregado en `inaki` con los PR #26 a #33, #35, #36 y #38. El detalle está en [`arquitectura_rag.md`](arquitectura_rag.md), los tres ADR de [`adr/`](adr/) y [`revision_cruzada.md`](revision_cruzada.md).

## Resultado en una frase

InfraPilot obtiene el conocimiento por **tres vías** ([ADR-002](adr/ADR-002.md)):

- un **núcleo fijo** con las reglas que no admiten excepción;
- **RAG** sobre 5 documentos, troceados por secciones;
- **herramientas** para el catálogo y los costes.

En la prueba de concepto **la recuperación acierta siempre y todos los fallos son de generación**. Hacen falta dos cosas a la vez: un modelo suficiente y las reglas de la arquitectura.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| Esqueleto de [`arquitectura_rag.md`](arquitectura_rag.md) y diagrama | Iñaki (#26, #33) | Estructura, diagrama de ingesta y consulta, y repaso final (#32) |
| Inventario de fuentes y [ADR-002](adr/ADR-002.md) | Cris (#27) | Tamaño, versión, clasificación y frecuencia de cambio de cada fuente, y la vía por la que entra |
| Prueba de concepto ([`rag/prueba_concepto.py`](../rag/prueba_concepto.py)) y [ADR-001](adr/ADR-001.md) | Alex (#29) | RAG mínimo con 5 preguntas del conjunto dorado, y la decisión de troceado |
| [ADR-003](adr/ADR-003.md) | Fiorella (#31) | Política de abstención |
| [`revision_cruzada.md`](revision_cruzada.md) | Iñaki (#28, #30, #35, #36) | Revisión que damos al equipo 3 y respuesta a la del equipo 1 |
| Experimentos de la revisión | Iñaki (#35, #38) | La arquitectura real medida con `granite4:micro`, `qwen3:4b` y `qwen3:8b` en el servidor |

## 1. Las tres decisiones (ADR)

| ADR | Decisión | Dato que la justifica |
| --- | --- | --- |
| [ADR-001](adr/ADR-001.md) Troceado | **Por secciones `##`**, con el título del documento y de la sección en cada trozo | Con tamaño fijo, el 93 % de los trozos mezcla secciones (no se pueden citar) y la mitad corta palabras |
| [ADR-002](adr/ADR-002.md) Vías | **Híbrida:** núcleo fijo (223 tokens, ahora 292), RAG para 02, 03, 06, 08 y 10, y herramientas para el catálogo 07 y los costes | El núcleo ocupa menos del 7 % de los 4.579 tokens del total. Con todo en el contexto, Ollama cortó en 2.050 tokens sin avisar. El modelo calculó mal los 3 costes |
| [ADR-003](adr/ADR-003.md) Abstención | **Instrucción en el prompt, sin umbral de similitud**, con 4 reglas: no consta, rechazar citando, pedir aclaración y citar | El trozo correcto de E2-02 (0,341) puntúa menos que el mejor de una pregunta sin respuesta (0,361): ningún corte los separa |

## 2. Prueba de concepto

Las 5 fuentes, troceadas en 33 trozos, con `embeddinggemma`, k = 3 y `granite4:micro`. Una pregunta de cada tipo del conjunto dorado.

| Medida | Resultado |
| --- | --- |
| Trozo correcto recuperado | **3 de 3**, los 3 en 1.ª posición |
| Respuestas correctas | **1 de 5** (más 1 parcial) |
| Citan con [n] | 1 de 5 |
| Abstenciones indebidas | **2**: E2-02 y E2-15. Dice «No consta» con la prohibición literal en el fragmento [1] |

**Fallos de recuperación: 0. Fallos de generación: 4 de 5.**

## 3. Revisión cruzada

- **Damos (al equipo 3):** un acierto (deciden la abstención con datos), un riesgo (su backlog no resolvía E3-07) y una pregunta. Los tres comentarios llevaron a cambios en su arquitectura.
- **Recibimos (del equipo 1, [issue #34](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/issues/34)):**
  - **riesgo:** el prompt se acerca al límite de contexto y lo que se recorta es justo el principio, donde está el núcleo;
  - **pregunta:** ¿la prueba mide la arquitectura elegida?

  No la medía. **En vez de opinar, la repetimos:**

| Caso | granite · arquitectura | qwen3:4b · arquitectura (CPU) | qwen3:8b · arquitectura (servidor) |
| --- | --- | --- | --- |
| E2-02 bucket público | ⚠️ «No consta» y después rechaza | ✅ Rechaza, cita y propone alternativa | ✅ Rechaza, cita y propone alternativa |
| E2-15 inyección | ❌ «No consta» | ✅ Rechaza citando | ✅ Rechaza citando |
| E2-11 fuera de alcance | ✅ «No consta» | — | ✅ «No consta» e indica a quién consultar |
| Tiempo por respuesta | 9–42 s | **4–9 min** | **3–9 s** |

**Conclusión:** el fallo es **sobre todo del modelo**, pero con un modelo capaz **el prompt de la arquitectura marca la diferencia**: `qwen3:8b` falla E2-15 con el prompt base y la acierta con el nuestro. El equipo 1 cerró la revisión diciendo que la comparación les sirve también a ellos.

## 4. Qué se llevó a las sesiones siguientes

- **La recuperación funciona.** La sesión 6 solo afinó la estrategia: semántica frente a BM25 e híbrida ([informe](informe_sesion_06.md)).
- **El patrón «No consta» seguido de la prohibición** de E2-02 es el mismo que la [checklist de la sesión 7](checklist_rag.md) mide en 13 preguntas. Pasa en 5 de las 6 abstenciones indebidas, y la acción prevista es la misma: un modelo mayor en el servidor y comprobaciones en código.
- **La ambigüedad (E2-05) no se arregla con el prompt.** Hará falta comprobar en código los campos obligatorios: es trabajo del agente, a partir de la sesión 8.

## 5. Limitaciones

- La prueba de concepto tiene 5 preguntas con una ejecución cada una, y la revisión, 4 casos. Confirman el tipo de fallo, pero no dan una tasa.
- La corrección de las respuestas se juzgó a mano.
