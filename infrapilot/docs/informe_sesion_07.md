# Informe de la sesión 7: índice, checklist de calidad y patrón del agente

Equipo 2 · R2 InfraPilot · 11/12/2026 · Entregado en `inaki` con los PR #44, #45, #46 y el de la checklist. El detalle está en [`checklist_rag.md`](checklist_rag.md), [`clasificacion_soluciones.md`](clasificacion_soluciones.md) y [`ficha_patron_agente.md`](ficha_patron_agente.md).

## Resultado en una frase

El índice de InfraPilot se mantiene solo: `python -m rag.ingesta` procesa únicamente lo que cambia. **La búsqueda cumple el checklist (13 de 13), pero `granite4:micro` no**: cumple 2 de 5 criterios, porque confunde «la norma lo prohíbe» con «no consta». El agente será un **agente con herramientas (ReAct)** en el que el modelo redacta, el código comprueba y una persona aprueba.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`rag/ingesta.py`](../rag/ingesta.py), [`tests/test_ingesta.py`](../tests/test_ingesta.py) y el apartado «Índice» del [README](../README.md) | Alex (#45) | Ingesta incremental con huella SHA-256 y manifiesto. Cómo actualizar el índice y cómo reconstruirlo |
| [`docs/clasificacion_soluciones.md`](clasificacion_soluciones.md), R-18 y R-19 en [`preguntas_recuperacion.jsonl`](../evals/preguntas_recuperacion.jsonl) y [`docs/revision_intermedia.md`](revision_intermedia.md) | Cris (#44) | Las 8 situaciones clasificadas, 2 preguntas sin fuente más y el guion de la revisión del lunes |
| [`docs/ficha_patron_agente.md`](ficha_patron_agente.md) y [`rag/indice.py`](../rag/indice.py) | Fiorella (#46) | Ficha del patrón del agente y el asistente conectado al buscador de las 5 fuentes |
| [`evals/evaluar_rag.py`](../evals/evaluar_rag.py), [`tests/test_evaluar_rag.py`](../tests/test_evaluar_rag.py) y [`docs/checklist_rag.md`](checklist_rag.md) | Iñaki | Evaluación con el código del ejercicio 2, checklist con causas y acciones, y este informe |

## 1. Índice consultable

`rag/ingesta.py` adapta el ejercicio 1 a InfraPilot con la configuración ganadora de la sesión 6:

- **Qué indexa:** las 5 fuentes del [ADR-002](adr/ADR-002.md) (02, 03, 06, 08 y 10), troceadas por secciones de hasta 1500 caracteres con `embeddinggemma`. Son 33 trozos.
- **Base vectorial:** la misma colección Chroma que consulta `rag/busqueda.py`, con los mismos identificadores de trozo. Así la ingesta y la búsqueda no se pisan.
- **Incremental:** guarda la huella de cada documento en `indices/infrapilot_manifiesto.json`. Solo vuelve a procesar los documentos nuevos y los modificados, y borra los eliminados.
- **Robusta:**
  - si la carpeta no tiene fuentes, falla en vez de vaciar el índice;
  - el manifiesto se escribe al final, así que una ingesta interrumpida se repite entera la siguiente vez.

Comprobado en local (11/12):

- **Primera ejecución:** «nuevos: 5 · trozos indexados: 33 · total: 33».
- **Segunda ejecución:** «sin cambios: 5 · trozos indexados: 0».

## 2. Checklist de calidad

Evaluación de 17 preguntas: 13 con fuente y las 4 sin fuente (R-16 a R-19). Se excluyen R-05 y R-13, porque su fuente es el catálogo, que va por herramienta. El montaje es el actual: búsqueda semántica k=3, núcleo fijo del ADR-002 y reglas del [ADR-003](adr/ADR-003.md). El modelo es `granite4:micro`.

| Criterio | Valor | Umbral | ¿Cumple? |
| --- | ---: | ---: | :---: |
| `recuperacion_hit` | 1,000 | 0,85 | ✅ |
| `abstencion_correcta` | 0,750 | 1,00 | ❌ |
| `sin_abstencion_indebida` (criterio propio) | 0,538 | 0,90 | ❌ |
| `cita_correcta` | 0,692 | 0,80 | ❌ |
| `cobertura_respuesta` | 0,872 | 0,50 | ✅ |

**Qué hemos aprendido:**

1. **El fallo no está en la búsqueda, sino en el modelo.** Siempre llega el documento correcto.
2. **Se abstiene cuando la respuesta es una prohibición.**
   - En 5 de las 6 abstenciones indebidas, la respuesta esperada es «No: …». El modelo dice «No consta en la documentación» y después da la respuesta correcta.
   - Es lo que en la sesión 6 parecía un fallo solo de R-09.
3. **Cuando se abstiene, deja de citar.** Las 4 citas que fallan son de esas preguntas.
4. **No se abstiene cuando el tema aparece pero el dato no.** Pasa en R-19: los fragmentos hablan de Terraform, pero ninguno dice la versión.

Las causas, los umbrales justificados y las acciones están en [`checklist_rag.md`](checklist_rag.md).

**Primera prueba de las acciones** ([checklist §4](checklist_rag.md)). Se probó una regla nueva para el ADR-003: «si se prohíbe, sí consta: empieza por "No:" y cita la regla». Con **`gemma3:4b` y la regla, se cumplen 4 de 5 criterios**: las abstenciones indebidas pasan de 6 a 1 y las citas, de 0,69 a 0,92. Solo falla R-19. Con `granite4:micro`, la misma regla empeora el resultado. Hace falta un modelo que siga las reglas, y `gemma3:4b` no admite herramientas: el modelo se decide en la sesión 8.

## 3. Clasificación de soluciones

**Criterio: el sistema más simple que basta.** Solo 2 de las 8 situaciones son agentes:

- la 3, investigar un fallo intermitente, en solo lectura;
- la 5, InfraPilot, con aprobación humana.

En el resto, los pasos se pueden escribir de antemano. Hay 5 workflows (encadenamiento, enrutador, paralelización y evaluador-optimizador) y 1 chatbot con RAG.

## 4. Ficha de patrón del agente

- **Patrón:** agente con herramientas (ReAct).
- **Por qué no uno más simple:** un workflow fijo no sirve, porque el camino depende de la petición. Si falta un dato, pregunta; si incumple, rechaza; si es de `pro`, va al CAB.
- **Herramientas:**
  - **5 de solo lectura:** `buscar_documentacion`, `consultar_catalogo`, `estimar_coste`, `validar_peticion` y `generar_terraform`, que genera el código pero no lo aplica;
  - **1 con efectos:** `registrar_solicitud_cambio`, que solo se llama con confirmación explícita.
- **Bucle:** máximo 6 llamadas. Si una herramienta falla, reintenta una vez y después se detiene sin registrar nada. Nunca toma un error por una validación correcta.
- **Personas:**
  - el solicitante aclara los datos y confirma el registro;
  - el CAB aprueba todo lo de `pro`;
  - el pipeline aplica. **El agente nunca ejecuta Terraform** (ATL-OPS-008 §5).

## 5. Efecto en los ADR

- **[ADR-001](adr/ADR-001.md) y [ADR-002](adr/ADR-002.md):** no cambian. La búsqueda cumple su criterio con las 5 fuentes, y las preguntas del catálogo siguen por herramienta.
- **[ADR-003](adr/ADR-003.md):** se mantiene la decisión de no usar umbral de similitud. Se propondrá añadir la **regla 5**, ya medida en la [checklist §4](checklist_rag.md): una prohibición **sí consta**, y «No consta» es solo para cuando falta el dato concreto.
- **Criterio de revisión del modelo** (ADR-002): se cumple. `granite4:micro` no sigue las reglas de abstención. Hay que elegir otro modelo que **admita herramientas**, y medirlo en el servidor con `evaluar_rag.py`.

## 6. Limitaciones y pendientes

- **Muestra pequeña:** 13 + 4 preguntas. Cada pregunta mueve el valor entre 0,08 y 0,25.
- **Una ejecución por modelo.** `granite4:micro` no siempre responde igual, como ya vimos con R-09.

Pendiente para la sesión 8:

1. Comprobar con código las respuestas que empiezan por «No consta» y siguen con contenido, y validar las citas.
2. Decidir el modelo con los datos de la [checklist §4](checklist_rag.md) y de §7: `qwen3:8b` en el servidor (admite herramientas) frente a `gemma3:4b` solo para redactar.
3. Añadir más preguntas sin fuente sobre temas que sí aparecen en los documentos, como R-19.

## 7. Comparación con la solución del profesor

El 11/12 el profesor publicó su solución de la práctica 6 para los tres retos, en `soluciones_profesor/sesion_06/practica/`, con una versión para InfraPilot (`e2_infrapilot`). La hemos comparado con la nuestra.

| Decisión | Solución del profesor | Nuestra solución | Valoración |
| --- | --- | --- | --- |
| Estrategia de búsqueda | Semántica con `embeddinggemma`, k = 3 | Igual | ✅ Coincide. Los dos vemos que la híbrida resta y que BM25 es la más débil |
| Abstención | «Ningún umbral separa» las preguntas sin fuente; se decide en la generación y en las herramientas | Igual ([ADR-003](adr/ADR-003.md)) | ✅ Coincide |
| Qué se indexa | Los 12 documentos | Solo las 5 fuentes del [ADR-002](adr/ADR-002.md); el catálogo va por herramienta | Distinto, y lo mantenemos: con nuestras fuentes, la búsqueda acierta 13 de 13. Su mayor problema (E2-R11, el precio de `m6i.large`) es una pregunta de catálogo, que en nuestro diseño responde `consultar_catalogo` |
| Tamaño de trozo | 500 caracteres | 1500 | Distinto, y lo mantenemos. A ellos los 500 les sirven para separar los precios del catálogo, que nosotros no indexamos. Con nuestras 5 fuentes, 500 y 1500 empatan (sesión 6) |
| Código del documento delante de cada trozo | Sí: resuelve «Según ATL-INF-006…» con 12 documentos | No | Con nuestras 5 fuentes no mejoraba ninguna métrica ([sesión 6](informe_sesion_06.md)). Lo anotamos para el día en que se añadan más documentos al índice |
| Modelo de generación | Recomienda **`gemma3:4b` con salida estructurada**: cumple el checklist en InfraPilot | `granite4:micro`; probado `gemma3:4b` en texto libre | **Lo hemos comprobado nosotros:** con `gemma3:4b` y la regla nueva cumplimos 4 de 5 criterios ([checklist §4](checklist_rag.md)). Añadimos un matiz que su solución no menciona: `gemma3:4b` **no admite herramientas**, y nuestro agente las necesita |
| Comprobación de citas | Sustituir por «No consta» toda respuesta sin cita válida. Concluyen que con granite «descarta lo bueno» | Prevista para la sesión 8 | Tomamos su aviso. Nuestra comprobación no descartará la respuesta: la repetirá una vez y, si sigue sin cita válida, la marcará «sin respaldo» |

**Conclusión:** coincidimos en lo esencial (búsqueda semántica, sin umbral de similitud y el problema está en el modelo de generación). Las diferencias se explican por una decisión nuestra anterior y justificada: el catálogo va por herramienta (ADR-002). De su solución nos llevamos dos ideas para la sesión 8: la **salida estructurada** para las citas y el **código del documento en el trozo** si se amplía el índice.
