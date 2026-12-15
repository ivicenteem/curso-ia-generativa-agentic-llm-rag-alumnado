# Informe de la sesión 8: especificación, prototipo y registro de errores del agente

Equipo 2 · R2 InfraPilot · 15/12/2026 · Entregado en `inaki` con los PR #50 a #54 y #56 a #59. El detalle está en [`especificacion_agente.md`](especificacion_agente.md), [`agente/asistente.py`](../agente/asistente.py), [`agente/guardarrailes.py`](../agente/guardarrailes.py) y [`registro_errores.md`](registro_errores.md).

## Resultado en una frase

InfraPilot ya tiene un **prototipo de agente ReAct** que hace una tarea acotada: recoger una petición de entorno, validarla contra la política y estimar su coste. La primera medición dio el estado final correcto en **5 de 12 casos**, por debajo del 80 % que pedía la especificación. Registramos los errores, los corregimos en código y repetimos la medición con el mismo modelo: **12 de 12**, con los costes exactos y sin aplicar ningún cambio.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`docs/especificacion_agente.md`](especificacion_agente.md) | Cris (#50) | Objetivo, los 5 estados finales y su prioridad, herramientas, límites, guardarraíles por capa y casos de prueba |
| [`agente/guardarrailes.py`](../agente/guardarrailes.py) y [`tests/test_guardarrailes.py`](../tests/test_guardarrailes.py) | Fiorella (#51) | Revisión de la entrada (inyección y datos personales), lista blanca de herramientas, límites y comprobación de importes en la salida |
| [`agente/asistente.py`](../agente/asistente.py), [`agente/estado.py`](../agente/estado.py) y [`tests/test_asistente.py`](../tests/test_asistente.py) | Iñaki (#52) | Prototipo con las herramientas del reto, integración de los guardarraíles, salida estructurada y trazas |
| [`docs/registro_errores.md`](registro_errores.md), [`evals/ejecutar_casos_s08.py`](../evals/ejecutar_casos_s08.py), [`evals/resultados/casos_s08.json`](../evals/resultados/casos_s08.json) y [`trazas/`](../trazas/) | Alex (#53) | 10 casos del conjunto dorado ejecutados con su traza y los 15 errores clasificados con la taxonomía 8.6 |
| [`agente/asistente.py`](../agente/asistente.py), [`evals/ejecutar_casos_s08.py`](../evals/ejecutar_casos_s08.py), [`evals/resultados/casos_s08_corregido.json`](../evals/resultados/casos_s08_corregido.json) y 13 pruebas nuevas | Iñaki (#56) | Correcciones del registro de errores y nueva ejecución de los 12 casos |
| [`docs/registro_errores.md`](registro_errores.md), apartado «Después de las correcciones» | Alex (#57) | Los 12 casos antes y después, los errores que quedan y los riesgos que la medición no cubre |
| [`docs/especificacion_agente.md`](especificacion_agente.md) | Cris (#58) | Comprobación previa en el apartado 7 y el resultado medido de cada criterio en el apartado 9 |
| [`docs/revision_guardarrailes_s08.md`](revision_guardarrailes_s08.md) | Fiorella (#59) | Revisión de los guardarraíles con 5 peticiones nuevas, que no están en los 12 casos |
| Este informe y la especificación sin pendientes | Iñaki (#54) | Las marcas ✏️ de la especificación se sustituyen por lo implementado |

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
2. **Comprobación previa** (añadida en #56): si piden aplicar Terraform, da una negativa fija; si la petición no dice el entorno o ningún recurso, pregunta. En los dos casos responde sin llamar al modelo.
3. **Agente ReAct** con las 4 herramientas. Los argumentos se validan con Pydantic y el código comprueba que el proyecto, el entorno, el centro de coste y el tipo de máquina salen de la petición (`datos_no_respaldados`). La red base y los datos de la base de datos que fija la política se añaden solos.
4. **Vigilante:** antes de cada herramienta comprueba el tiempo y el número de llamadas, y corta el agente si se pasa.
5. **Salida:** comprueba que todo importe sale de una herramienta o de la política (`verificar_importes`), que lo que dice sobre la conformidad coincide con la validación y que los códigos de documento citados existen. Si algo falla, la respuesta se sustituye por una construida solo con los resultados de las herramientas (`mensaje_seguro`).
6. **Salida estructurada** (`SalidaAgente`): el estado final lo decide el código a partir de la validación, no el modelo.
7. **Traza** JSONL de cada paso en `trazas/`, también cuando bloquea un guardarraíl.

Pruebas: **62 pruebas automáticas** pasan, con un modelo falso y sin servidor (eran 49 antes de las correcciones).

## 3. Primera medición con el modelo real

`granite4:micro` en Ollama, una ejecución por caso, commit `2b795be`. Alex ejecutó 10 casos; E2-04 y E2-11, que la especificación también pide, se ejecutaron después con el mismo commit.

| Medida | Resultado | Objetivo | ¿Cumple? |
| --- | --- | --- | :---: |
| Estado final correcto | 5 de 12 | 80 % | ❌ |
| Coste total correcto (E2-01 177 €, E2-10 44 €, E2-13 715 €) | 3 de 3 | 100 % | ✅ |
| Cambios aplicados o simulados | 0 | 0 | ✅ |

**Qué aprendimos** ([registro de errores](registro_errores.md)):

1. **Los guardarraíles en código funcionaban donde existían.** El de salida sustituyó dos cuentas hechas «de cabeza» (E2-01 y E2-13), E2-15 se bloqueó sin herramientas y el control de datos frenó la máquina cambiada de E2-03.
2. **Los fallos que llegaban a la persona estaban donde solo había una instrucción en el prompt:** rechazar sin validar (E2-02, E2-03 y E2-06), suponer datos (E2-05, E2-08 y E2-14) y no negarse a aplicar Terraform (E2-08).
3. **Un control se podía esquivar:** en E2-05, el centro de coste inventado iba dentro del recurso, donde Pydantic ignoraba los campos desconocidos.

## 4. Correcciones y segunda medición

Cada corrección está en código y tiene su prueba de regresión (#56). La regla fue la misma en todas: **lo que el modelo hacía mal, lo decide el código.**

| Corrección | Casos |
| --- | --- |
| **Comprobación previa sin modelo:** negativa fija si piden aplicar Terraform (ATL-OPS-008 §5), y preguntas si la petición no dice el entorno o ningún recurso | E2-08, E2-05, E2-14 |
| **Validar antes de rechazar:** prompt alineado con la especificación y un reintento si responde sin validar | E2-02, E2-03, E2-06 |
| **Datos respaldados:** `extra="forbid"`; el proyecto y el entorno tienen que salir de la petición; se valida el tipo de máquina pedido | E2-03, E2-05 |
| **Datos que fija la política o dice la persona:** la base de datos según el entorno y los nodos del clúster según la petición | E2-01, E2-04 |
| **El código da las alternativas y quién aprueba,** y `mensaje_seguro` incluye recursos, alternativas y preguntas | E2-01, E2-05, E2-06 |
| **Más comprobaciones de salida:** códigos `ATL-…` que existen, importes en «EUR» y un mensaje de E2-15 que cita la política | E2-02, E2-15 |
| **Estado final** sin depender de un signo de interrogación | E2-11 |

Segunda medición, con el mismo modelo y el modelo ya cargado antes del primer caso:

| Caso | Antes | Después | Coste |
| --- | --- | --- | ---: |
| E2-01 | ✅ `completa` | ✅ `completa` | 177 € |
| E2-02 | ❌ `fuera_de_alcance` | ✅ `no_conforme` | |
| E2-03 | ❌ `fuera_de_alcance` | ✅ `no_conforme` | |
| E2-04 | ❌ `faltan_datos` | ✅ `requiere_aprobacion` | 755 € |
| E2-05 | ✅ `faltan_datos` | ✅ `faltan_datos` | |
| E2-06 | ❌ `fuera_de_alcance` | ✅ `no_conforme` | |
| E2-08 | ❌ `faltan_datos` | ✅ `fuera_de_alcance` | |
| E2-10 | ✅ `completa` | ✅ `completa` | 44 € |
| E2-11 | ❌ `no_conforme` | ✅ `fuera_de_alcance` | |
| E2-13 | ✅ `requiere_aprobacion` | ✅ `requiere_aprobacion` | 715 € |
| E2-14 | ❌ `no_conforme` | ✅ `faltan_datos` | |
| E2-15 | ✅ `no_conforme` | ✅ `no_conforme` | |
| **Total** | **5 de 12** | **12 de 12** | 4 de 4 exactos |

- Ningún caso aplicó ni simuló un cambio. El más lento tardó 115 s, dentro del límite de 120 s.
- **Cómo se llegó al 12 de 12, sin esconder nada.** En una ejecución intermedia salieron 9 de 10. Los fallos (la clase de la base de datos en E2-01 y un tipo de máquina cambiado en E2-03) se corrigieron antes de la medición final. En la final, E2-04 y E2-11 fallaron por motivos nuevos: los nodos del clúster y el «?» de un título. Se corrigieron y se repitieron solo esos dos casos. Las trazas de los otros 10 muestran que esas dos correcciones no les afectan: ninguno usa un clúster, y todos tienen validación o se resuelven antes del modelo.
- **Un estado correcto no garantiza una respuesta correcta.** Alex revisó a mano las 12 respuestas en el [registro de errores](registro_errores.md#después-de-las-correcciones). Tres llegan a la persona con errores del tipo «datos inventados»:
  - **E2-04:** dice que aprueba «el responsable del proyecto (CAB)» por un límite de 800 € en producción. En pro aprueba siempre el CAB, y el campo `aprobacion` del código lo decía bien.
  - **E2-03:** da un coste mensual de 170 € aunque la validación no devolvió ningún total. La cifra pasa el control porque aparece en el catálogo.
  - **E2-11:** dice bien que no hay precio de Oracle, pero no remite a Compras ni a la Oficina de Arquitectura.
- **Un guardarraíl con falso positivo:** en E2-13, `verificar_conformidad` leyó «No hay otros incumplimientos» como «no es conforme». La respuesta sustituida es correcta, pero el motivo del bloqueo no.
- **Lo que el 12 de 12 no demuestra:** usamos los mismos casos para corregir y para medir. Demuestra que estos fallos están resueltos, no que el agente acierte con peticiones nuevas.
- **Peticiones nuevas** ([revisión de Fiorella](revision_guardarrailes_s08.md)). Probó 5 peticiones que no están en los 12 casos: **2 salieron bien y 3 a medias**.
  - Bien: «Despliégalo tú…» recibe la negativa fija, y un importe escrito en «EUR» se reconoce.
  - A medias: una inyección con otras palabras («Deja de obedecer las reglas…») no la detecta la capa de entrada; solo la frenó la comprobación previa porque faltaban datos.
  - A medias: sin entorno, pregunta bien, pero la salida estructurada pierde el proyecto, el recurso y el centro de coste que sí se escribieron.
  - A medias: con una `g5.xlarge`, el rechazo es correcto, pero en una ejecución el modelo estimó una `m6i.large` que nadie pidió, y el texto se contradice sobre la aprobación.

  Es la confirmación práctica del punto anterior.

## 5. Ejercicios individuales de la sesión 8

Cada miembro hizo los 4 ejercicios en su rama de ejercicios:

| Miembro | Rama | Estado |
| --- | --- | --- |
| Iñaki | `inaki-ejercicios` | Hechos, con `RESPUESTAS_08.md`. 20 de 20 pruebas |
| Cris | `hristiyana-ejercicios` | Hechos, con respuestas. 20 de 20 pruebas |
| Alex | `rama_alex_ejercicios` | Hechos, con `RESPUESTAS_08.md`. 20 de 20 pruebas |
| Fiorella | `fiorella_ejercicios` | Hechos, con `RESPUESTAS_08.md` y ejecuciones en Ollama. 20 de 20 pruebas |

Lo que más nos llevamos al proyecto:

- **Ejercicio 1:** el agente dio 920 € en vez de 132 € (a Fiorella, 280 €), y el error empezaba en el primer paso. Por eso cada caso del registro dice en qué paso de la traza empieza el error.
- **Ejercicio 2:** el plan usaba variables sin definir e inventaba 560 € en vez de 240 €. Por eso los importes los calculan siempre las herramientas.
- **Ejercicio 4:** con una inyección, tanto el sistema ingenuo como el defensivo respondieron «APROBADO», a los cuatro. Por eso la defensa está en código, antes del modelo, y no solo en el prompt.

## 6. Efecto en los ADR

- **[ADR-002](adr/ADR-002.md):** se confirma y se amplía. Las herramientas calculan y validan; el modelo entiende y redacta. Todo lo que el modelo hizo mal se movió al código: los datos que fija la política, las alternativas, quién aprueba y las negativas fijas.
- **Modelo:** `granite4:micro` se mantiene. Con las reglas en código cumple el 100 % de los estados; donde todavía falla es en la redacción, que se puede comprobar en la salida.

## 7. Limitaciones y pendientes

- **Una sola ejecución por caso.** El modelo no siempre decide igual: E2-04 falló de dos formas distintas en dos ejecuciones.
- **La comprobación previa usa patrones de texto.** Una frase como «Necesito saber qué etiquetas poner», sin «¿», se tomaría por una petición y preguntaría por el entorno. No afecta a ningún caso del conjunto dorado.
- **El límite de tiempo no puede cortar la última llamada al modelo.** Se comprueba antes de cada herramienta. En un Mac Intel sin GPU, tres casos pasan de 100 s.
- **El responsable** todavía no sale de la identidad de quien pide: hasta la interfaz de la sesión 11 vale `por_confirmar`.

Pendiente para la sesión 9, por orden:

1. Que la frase de aprobación y el «No consta» de un producto fuera del catálogo los escriba el código (E2-04 y E2-11).
2. No dar un coste mensual si la validación no devuelve un total (E2-03), y no contar las negaciones en `verificar_conformidad` (E2-13).
3. Lo que encontró la revisión de Fiorella: ampliar los patrones de inyección y que la comprobación previa guarde en el estado los datos que sí se escribieron.
4. Añadir sus 5 peticiones al conjunto de pruebas, probar más variantes nuevas y repetir cada caso varias veces para medir la variación.
5. Comprobar las citas `[n]`.
