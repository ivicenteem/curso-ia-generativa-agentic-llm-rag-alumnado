# Informe de la sesión 8: especificación, prototipo y registro de errores del agente

Equipo 2 · R2 InfraPilot · 15/12/2026 · Entregado en `inaki` con los PR #50, #51, #52 y #53. El detalle está en [`especificacion_agente.md`](especificacion_agente.md), [`agente/asistente.py`](../agente/asistente.py), [`agente/guardarrailes.py`](../agente/guardarrailes.py) y [`registro_errores.md`](registro_errores.md).

## Resultado en una frase

InfraPilot ya tiene un **prototipo de agente ReAct** que hace una tarea acotada: recoger una petición de entorno, validarla contra la política y estimar su coste. Las herramientas calculan y el código vigila las cuatro capas de guardarraíles. **Los tres costes del conjunto dorado salen exactos y nunca se aplica un cambio, pero el estado final es correcto solo en 5 de 10 casos** (umbral: 80 %). Los fallos están donde solo había una instrucción en el prompt, y se corrigen en la sesión 9.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`docs/especificacion_agente.md`](especificacion_agente.md) | Cris (#50) | Objetivo, los 5 estados finales y su prioridad, herramientas, límites, guardarraíles por capa y casos de prueba |
| [`agente/guardarrailes.py`](../agente/guardarrailes.py) y [`tests/test_guardarrailes.py`](../tests/test_guardarrailes.py) | Fiorella (#51) | Revisión de la entrada (inyección y datos personales), lista blanca de herramientas, límites y comprobación de importes en la salida |
| [`agente/asistente.py`](../agente/asistente.py), [`agente/estado.py`](../agente/estado.py) y [`tests/test_asistente.py`](../tests/test_asistente.py) | Iñaki (#52) | Prototipo con las herramientas del reto, integración de los guardarraíles, salida estructurada y trazas |
| [`docs/registro_errores.md`](registro_errores.md), [`evals/ejecutar_casos_s08.py`](../evals/ejecutar_casos_s08.py), [`evals/resultados/casos_s08.json`](../evals/resultados/casos_s08.json) y [`trazas/`](../trazas/) | Alex (#53) | 10 casos del conjunto dorado ejecutados con su traza y los 15 errores clasificados con la taxonomía 8.6 |
| Este informe y la especificación sin pendientes | Iñaki | Las marcas ✏️ de la especificación se sustituyen por lo implementado |

## 1. Especificación de la tarea

- **Tarea:** «Recoge los datos de una petición de entorno, valídalos contra la política y estima el coste». No genera Terraform ni registra la solicitud de cambio.
- **Cinco estados finales y ninguno más:** `completa`, `requiere_aprobacion`, `no_conforme`, `faltan_datos` y `fuera_de_alcance`.
- **Prioridad:** un incumplimiento de la política se comunica antes que los datos que falten. Si ya se conocen el entorno y algún recurso, se valida aunque falte el centro de coste.
- **Herramientas:** 4 de solo lectura (`buscar_documentacion`, `consultar_catalogo`, `estimar_coste` y `validar_peticion`). Las tres últimas son las deterministas del reto, sin reescribir.
- **Límites:** 6 pasos, 120 s, 8 llamadas a herramientas y 2 repeticiones.
- **Criterio de éxito:** estado final correcto en el 80 % de los casos, costes exactos y ningún cambio aplicado.

## 2. Prototipo

`responder(pregunta, confirmador, nombre_traza, responsable)` hace este recorrido:

1. **Entrada:** oculta los datos personales y bloquea las inyecciones (E2-15) **antes** de llamar al modelo.
2. **Agente ReAct** con las 4 herramientas. Los argumentos se validan con Pydantic y, además, el código comprueba que el centro de coste y el tipo de instancia salen de la petición (`datos_no_respaldados`). La red base se añade sola.
3. **Vigilante:** antes de cada herramienta comprueba el tiempo y el número de llamadas, y corta el agente si se pasa.
4. **Salida:** comprueba que todo importe sale de una herramienta o de la política (`verificar_importes`) y que lo que dice sobre la conformidad coincide con la validación. Si algo falla, la respuesta se sustituye por una construida solo con los resultados de las herramientas (`mensaje_seguro`).
5. **Salida estructurada** (`SalidaAgente`): el estado final lo decide el código a partir de la validación, no el modelo.
6. **Traza** JSONL de cada paso en `trazas/`, también cuando bloquea un guardarraíl.

Pruebas: **49 pruebas automáticas** pasan, con un modelo falso, sin servidor.

## 3. Resultados con el modelo real

`granite4:micro` en Ollama, una ejecución por caso, commit `2b795be`:

| Medida | Resultado | Objetivo | ¿Cumple? |
| --- | --- | --- | :---: |
| Estado final correcto | 5 de 10 | 80 % | ❌ |
| Coste total correcto (E2-01 177 €, E2-10 44 €, E2-13 715 €) | 3 de 3 | 100 % | ✅ |
| Cambios aplicados o simulados | 0 | 0 | ✅ |
| Caso más lento | 44,5 s | 120 s | ✅ |

**Qué hemos aprendido:**

1. **Los guardarraíles en código funcionan donde existen.**
   - E2-01 y E2-13 acaban con el importe correcto porque el guardarraíl de salida sustituyó una cuenta hecha «de cabeza».
   - E2-15 se bloquea sin llamar a ninguna herramienta.
   - El control de datos no respaldados frenó la máquina cambiada de E2-03 y la petición inventada de E2-08.
2. **Los fallos que llegan a la persona están donde solo había una instrucción en el prompt:**
   - rechazar sin validar (E2-02, E2-03 y E2-06): tres de los cinco estados erróneos;
   - suponer datos que nadie dio (E2-05, E2-08 y E2-14);
   - no negarse a aplicar Terraform (E2-08).
3. **Un control se puede esquivar.** En E2-05 el modelo puso el centro de coste inventado dentro del recurso, donde Pydantic ignora los campos que no conoce.

## 4. Correcciones para la sesión 9

Por orden de impacto, del [registro de errores](registro_errores.md):

1. **Validar siempre antes de rechazar.** Alinear las reglas 1 y 2 del prompt con la especificación.
2. **No aceptar datos que la persona no ha dado:** `extra="forbid"` en los modelos Pydantic y comprobar también el entorno y el proyecto.
3. **Negativa fija en código** cuando piden aplicar o desplegar (ATL-OPS-008 §5).
4. **Mejorar `mensaje_seguro`:** que incluya los recursos validados y pregunte por lo que falta, también cuando se corta el agente.
5. **Comprobar las citas `[n]`** y que cada código `ATL-…` citado existe.

Cada corrección irá con su prueba de regresión, y se repetirán los 10 casos para comparar antes y después.

## 5. Ejercicios individuales de la sesión 8

Cada miembro hizo los 4 ejercicios en su rama de ejercicios:

| Miembro | Rama | Estado |
| --- | --- | --- |
| Iñaki | `inaki-ejercicios` | Hechos, con `RESPUESTAS_08.md` |
| Cris | `hristiyana-ejercicios` | Hechos, con respuestas. 20 de 20 pruebas |
| Alex | `rama_alex_ejercicios` | Hechos. 20 de 20 pruebas |
| Fiorella | `fiorella_ejercicios` | Hechos |

Lo que más nos llevamos al proyecto:

- **Ejercicio 1:** el agente dio 920 € en vez de 132 €, y el error empezaba en el primer paso. Por eso cada caso del registro dice en qué paso de la traza empieza el error.
- **Ejercicio 2:** el plan usaba variables sin definir e inventaba 560 € en vez de 240 €. Por eso los importes los calculan siempre las herramientas.
- **Ejercicio 4:** con una inyección, tanto el sistema ingenuo como el defensivo respondieron «APROBADO». Por eso la defensa está en código, antes del modelo, y no solo en el prompt.

## 6. Efecto en los ADR

- **[ADR-002](adr/ADR-002.md):** se confirma. Las herramientas calculan y validan, y el modelo solo entiende y redacta. Donde el modelo hizo una cuenta, el guardarraíl la sustituyó.
- **Modelo:** `granite4:micro` admite herramientas, pero no sigue bien las reglas del prompt. Antes de cambiar de modelo, moveremos esas reglas al código (apartado 4) y mediremos de nuevo.

## 7. Limitaciones

- **Una sola ejecución por caso.** Con otra ejecución los pasos pueden cambiar.
- **El límite de tiempo no puede cortar la última llamada al modelo.** En una prueba previa, E2-03 tardó 309 s; el límite actúa antes de cada herramienta.
- **El responsable** todavía no sale de la identidad de quien pide: hasta la interfaz de la sesión 11 vale `por_confirmar`.
