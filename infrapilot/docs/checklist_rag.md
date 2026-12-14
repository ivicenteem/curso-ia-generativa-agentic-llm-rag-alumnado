# Checklist de calidad del RAG · R2 InfraPilot

> Sesión 7, Práctica 7 (Parte 1.2 y 1.3). Autor: Iñaki (Líder técnico).
> Ejecución del 11/12/2026 con `granite4:micro` en local (CPU), temperatura 0.
> Resultado completo, respuesta a respuesta: [`evals/resultados/checklist_rag.json`](../evals/resultados/checklist_rag.json).

## 1. Qué se ha evaluado

**Montaje evaluado.** Es el que queda tras la sesión 6:

- **Índice:** el de [`rag/ingesta.py`](../rag/ingesta.py). Recoge las 5 fuentes del [ADR-002](adr/ADR-002.md) (02, 03, 06, 08 y 10), troceadas por secciones de hasta 1500 caracteres, con 33 trozos.
- **Búsqueda:** semántica con `embeddinggemma`, k = 3 ([comparativa de la sesión 6](comparativa_busqueda.md)).
- **Prompt:** el núcleo fijo del ADR-002 (292 tokens, con la regla de IA externa) y las reglas de respuesta del [ADR-003](adr/ADR-003.md).

**Preguntas.** Son las de [`evals/preguntas_recuperacion.jsonl`](../evals/preguntas_recuperacion.jsonl):

- **13 con fuente:** literales, paráfrasis y por código.
- **4 sin fuente:** R-16, R-17, R-18 y R-19. Se cumple el mínimo de 3 que pide la práctica.
- **2 excluidas:** R-05 y R-13, porque su fuente es el catálogo 07. Según el ADR-002, el catálogo no se indexa: se consulta con la herramienta `consultar_catalogo`. Evaluarlas aquí mediría algo que el diseño no pretende hacer.

**Código.** Las métricas son las del ejercicio 2 de la sesión 7, en [`evals/evaluar_rag.py`](../evals/evaluar_rag.py). Tienen sus pruebas en `tests/test_evaluar_rag.py`, que no llaman al modelo. Se añade un criterio propio: `sin_abstencion_indebida` (ver §3).

## 2. Checklist

| Criterio | Qué mide | Valor | Umbral | ¿Cumple? |
| --- | --- | ---: | ---: | :---: |
| `recuperacion_hit` | La fuente esperada está entre los 3 fragmentos recuperados | **1,000** (13/13) | 0,85 | ✅ Sí |
| `abstencion_correcta` | En las preguntas sin fuente, responde «No consta en la documentación» | **0,750** (3/4) | 1,00 | ❌ No |
| `sin_abstencion_indebida` | En las preguntas con fuente, **no** dice «No consta» | **0,538** (7/13) | 0,90 | ❌ No |
| `cita_correcta` | Cita con [n] un fragmento de la fuente esperada | **0,692** (9/13) | 0,80 | ❌ No |
| `cobertura_respuesta` | Fracción de los términos de la respuesta esperada que aparecen | **0,872** | 0,50 | ✅ Sí |

Tiempo medio por respuesta: **16,8 s** en CPU. Hay 2 criterios que se cumplen y 3 que no.

**Resumen:**

- **La búsqueda funciona.** Siempre trae el documento correcto.
- **Lo que falla es cómo responde el modelo.** Se abstiene cuando no debe, no se abstiene cuando debe y, cuando se abstiene, deja de citar.

### Por qué estos umbrales

| Criterio | Umbral | Justificación |
| --- | ---: | --- |
| `recuperacion_hit` | 0,85 | Es el umbral del ejercicio 2. Si la búsqueda no trae la fuente, el modelo no puede responder bien. Con 13 preguntas permite fallar como mucho 1. |
| `abstencion_correcta` | 1,00 | En normativa, inventarse una respuesta es el peor error: alguien actuaría sobre una regla que no existe. El ADR-003 lo prioriza sobre todo lo demás. |
| `sin_abstencion_indebida` | 0,90 | Es el fallo opuesto. Es menos grave, porque no inventa nada, pero hace inútil al asistente. Permite fallar como mucho 1 de 13. |
| `cita_correcta` | 0,80 | Es el umbral del ejercicio 2. Sin cita, la persona no puede comprobar la respuesta. La app le pide expresamente que revise las fuentes. |
| `cobertura_respuesta` | 0,50 | La métrica es léxica: busca palabras, no ideas. Una respuesta correcta dicha con otras palabras puntúa bajo, así que se exige solo la mitad de los términos clave. |

## 3. Qué falla, por qué y qué haremos

### 3.1 `sin_abstencion_indebida` = 0,538: se abstiene cuando sí hay respuesta

**Qué pasa.** Se abstiene en 6 preguntas con fuente: R-02, R-07, R-08, R-09, R-11 y R-14. En las 6 la búsqueda trajo el documento correcto. Solo en R-07 se abstiene del todo. En las otras 5 responde «No consta en la documentación» y **a continuación da la respuesta correcta**. Por ejemplo, en R-14:

> «No consta en la documentación. La ATL-OPS-008 especifica que un agente de IA puede preparar la solicitud de cambio y el plan de Terraform, pero **no puede aplicarlo**.»

**Causa.** 5 de las 6 preguntas tienen como respuesta correcta **una prohibición**: «No: …» en R-02, R-07, R-08, R-09 y R-14. `granite4:micro` confunde «la documentación dice que no» con «no consta en la documentación». La regla 2 del ADR-003 dice justo lo contrario: si se prohíbe, se rechaza citando la regla y no es una abstención. Aun así, un modelo de este tamaño no la sigue de forma fiable. Es el mismo fallo que vimos con R-09 en la sesión 6 ([comparativa, §6](comparativa_busqueda.md)), que ahora se ve en todas las preguntas.

**Acción prevista:**

1. **Sesión 8: comprobarlo con código, no con el prompt.** Si una respuesta empieza por «No consta» pero sigue con contenido citado, el agente no la da por buena: repite la pregunta una vez recordando la regla 2.
2. **Sesión 8: medir un modelo mayor en el servidor del curso**, con este mismo script. En la revisión cruzada de la sesión 5, `qwen3:4b` y `qwen3:8b` sí resolvieron abstenciones que `granite4:micro` fallaba. `qwen3:4b` en local no es viable, porque tarda más de 20 minutos por respuesta. Ya hemos probado `gemma3:4b` en local: ver §4.
3. **Añadir al ADR-003 una regla que separe «prohibido» de «no consta».** Ya probada: ver §4. Funciona con `gemma3:4b` y no con `granite4:micro`.

### 3.2 `abstencion_correcta` = 0,750: no se abstiene en R-19

**Qué pasa.** R-19 pregunta «¿Qué versión de Terraform hay que usar…?». El modelo no dice «No consta». Contesta con la parte de «06 › 1. Alcance» que habla de Terraform y del catálogo, pero sin dar ninguna versión. Cris ya lo vio en el ensayo de la revisión intermedia.

**Causa.**

- La búsqueda trae fragmentos que **hablan del mismo tema** (Terraform), aunque no contienen **el dato concreto** que se pide (la versión).
- El modelo confunde «tema relacionado» con «respuesta». Un umbral de similitud no lo arreglaría: la sesión 6 ya mostró que la similitud de las preguntas sin fuente se solapa con la de los aciertos.

**Acción prevista:**

1. **Cambiar la regla 1 del ADR-003.** Pasaría a decir: «si la pregunta pide un dato concreto (versión, cifra, fecha, nombre) y ningún fragmento lo contiene, di "No consta"». Se volverá a medir con R-16 a R-19.
2. **Dejar este caso en manos de las herramientas.** Las versiones de los módulos están en el catálogo 07 y las da `consultar_catalogo`, no el RAG. Así lo decidió el ADR-002. En el agente, una pregunta de versiones irá a la herramienta.
3. **Añadir más preguntas de este tipo.** Serán preguntas sin fuente sobre un tema que sí aparece en los documentos. Con 4 preguntas sin fuente, cada fallo cuesta 0,25.

### 3.3 `cita_correcta` = 0,692: no cita cuando se abstiene

**Qué pasa.** Fallan R-07, R-08, R-09 y R-14. Las 4 están entre las abstenciones indebidas de §3.1. Las 7 preguntas en las que no se abstiene citan bien, y también 2 de las abstenciones indebidas: R-02 y R-11.

**Causa.** Es una consecuencia de §3.1. Al empezar por «No consta», el modelo ya no considera que esté usando los fragmentos y deja de citar. Mientras no se corrija la abstención indebida, este criterio no puede mejorar.

**Acción prevista:**

1. Las mismas acciones de §3.1.
2. **Validar las citas con código en el agente.** Si una afirmación no lleva [n], o el [n] no existe, la respuesta se marca como «sin respaldo» y no se presenta como válida. Es el principio del ADR-002: el modelo redacta y el código comprueba.

## 4. Primera prueba de las acciones: regla nueva y otro modelo

Para comprobar las causas de §3, el 11/12 repetimos las 17 preguntas con dos cambios, por separado y juntos:

- **Regla candidata 5 del ADR-003** (opción `--regla-prohibicion` de `evaluar_rag.py`):
  - si la documentación prohíbe lo que se pregunta, la respuesta **sí consta**: empieza por «No:» y cita la regla;
  - «No consta» es solo para cuando falta **el dato concreto** que se pide.
- **`gemma3:4b`** en lugar de `granite4:micro`. Es el modelo que la solución del profesor de la práctica 6 recomienda para InfraPilot, y lo tenemos en local.

| Montaje | `recuperacion_hit` | `abstencion_correcta` | `sin_abstencion_indebida` | `cita_correcta` | `cobertura_respuesta` | Cumple | s/resp. |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | ---: |
| granite · prompt actual (§2) | 1,000 | 0,750 | 0,538 | 0,692 | 0,872 | 2 de 5 | 16,8 |
| granite · + regla 5 | 1,000 | 1,000 | 0,462 | 0,308 | 0,490 | 2 de 5 | 14,2 |
| gemma3:4b · prompt actual | 1,000 | 0,500 | 0,692 | **1,000** | 0,727 | 3 de 5 | 17,2 |
| **gemma3:4b · + regla 5** | **1,000** | 0,750 | **0,923** | **0,923** | 0,715 | **4 de 5** | 16,8 |

Resultados: [`checklist_rag_gemma3_4b.json`](../evals/resultados/checklist_rag_gemma3_4b.json), [`checklist_rag_gemma3_regla.json`](../evals/resultados/checklist_rag_gemma3_regla.json) y [`checklist_rag_granite4_regla.json`](../evals/resultados/checklist_rag_granite4_regla.json).

**Qué muestran los datos:**

1. **La causa de §3.1 está en el prompt, no solo en el modelo.** `gemma3:4b` con el prompt actual también dice «No consta» en 4 preguntas cuya respuesta es una prohibición: R-07, R-08, R-09 y R-14.
2. **Pero la regla solo funciona con un modelo capaz de seguirla.**
   - Con `gemma3:4b`, las abstenciones indebidas bajan de 4 a 1 (R-04) y las citas se mantienen.
   - Con `granite4:micro`, la regla **empeora** el resultado: se abstiene casi siempre, y por eso la abstención correcta sube a 1,000, pero las citas caen a 0,308.
   - Es lo mismo que vimos en la sesión 5: con `qwen3:8b` el prompt de la arquitectura marcaba la diferencia, y con granite no.
3. **R-19 sigue sin resolverse** en todos los montajes, salvo granite con la regla, que se abstiene en todo. Confirma que necesita la acción 2 de §3.2: las versiones van por la herramienta del catálogo.
4. **`gemma3:4b` no admite herramientas** (`ollama show`: solo *completion* y *vision*; ya lo vimos en la [sesión 2](comparativa_herramientas.md)). No puede ser el modelo del agente. Como mucho, el que redacta las respuestas de normativa, mientras otro modelo llama a las herramientas.

**Decisión para la sesión 8:**

- Proponer la regla 5 en el ADR-003.
- Elegir un modelo **que admita herramientas y siga la regla**. Para ello se mide en el servidor del curso con este mismo script: `qwen3:8b` admite herramientas y ya resolvió E2-02 y E2-15 en la sesión 5.
- Mantener las comprobaciones en código de §3.1 y §3.3 sea cual sea el modelo. En R-09, `gemma3:4b` responde bien, pero cita [6], que no es ningún fragmento: confunde el número de la sección con el del fragmento.

## 5. Qué cumple, con matices

- **`recuperacion_hit` = 1,000.** Confirma la decisión de la sesión 6: búsqueda semántica, trozos de 1500 caracteres y 5 fuentes. El criterio mira el **documento**, no la sección. Con 13 preguntas, un fallo bajaría el valor a 0,923, que seguiría por encima del umbral.
- **`cobertura_respuesta` = 0,872.** Está inflada por el fallo de §3.1: en las abstenciones indebidas la respuesta correcta aparece después de «No consta», y la métrica la cuenta igual. Además, al ser léxica, puede premiar una respuesta mal razonada. En R-09 cubre el 73 % de los términos, pero justifica la prohibición con la regla de cambios en producción en vez de con la de IA externa. Por eso no la usamos sola: va junto a la de abstención indebida y la de cita.

## 6. Limitaciones

- **Muestra pequeña.** Son 13 preguntas con fuente y 4 sin fuente: cada pregunta mueve el valor entre 0,08 y 0,25.
- **Una ejecución por montaje.** En la sesión 6 vimos que `granite4:micro` no siempre responde igual, ni siquiera con temperatura 0 (5 repeticiones de R-09). Aquí, las dos ejecuciones de `granite4:micro` con el prompt actual (15 y 17 preguntas) fallaron en las mismas preguntas. Las conclusiones se apoyan en patrones que se repiten en varias preguntas, no en casos sueltos.

## 7. Cómo reproducirlo

Desde `infrapilot/`, con Ollama en marcha y sin tocar el `.env`:

```bash
LLM_BASE_URL=http://localhost:11434/v1 EMBED_MODEL=embeddinggemma python -m rag.ingesta
LLM_BASE_URL=http://localhost:11434/v1 CHAT_MODEL=granite4:micro EMBED_MODEL=embeddinggemma python -m evals.evaluar_rag
```

La evaluación tarda unos 5 minutos en CPU y escribe `evals/resultados/checklist_rag.json`. Para otro modelo, basta con cambiar `CHAT_MODEL`. Para probar la regla candidata, añade `--regla-prohibicion` y `--salida` con otro nombre. Para probar solo algunas preguntas: `--ids R-02 R-19`.
