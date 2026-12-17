# Informe de la sesión 11: proceso, backlog y primer incremento del asistente

Equipo 2 · R2 InfraPilot · Hito 4. Roles: Producto, Alex; IA, Fiorella; RAG, Cris; Integración, Iñaki. Entregado en `inaki` con los PR #77, #79, #80 y #81. El detalle está en [`proceso_as_is_to_be.md`](proceso_as_is_to_be.md), [`backlog_asistente.md`](backlog_asistente.md), [`app.py`](../app.py) y [`demo_s11.md`](demo_s11.md).

## Resultado en una frase

Modelamos el proceso **desde la petición de un entorno hasta la solicitud aprobada en el CAB**. Con InfraPilot, el trabajo por petición bajaría de **225 a 104 minutos (−53,8 %)**, con **3 controles humanos** y `avisos(to_be) == []`; los minutos de las personas son supuestos y están escritos. El **backlog** tiene **12 historias** con criterios de aceptación comprobables, priorizadas con el ejercicio 4. Las **5 historias de evaluación y seguridad** son *Must* y se reparten en 3 sprints hasta el Demo Day. El **primer incremento**, [`app.py`](../app.py), es la interfaz Streamlit de InfraPilot con estas piezas:

- una bienvenida que dice qué hace y qué no;
- el RAG y las herramientas del reto;
- las fuentes de cada respuesta;
- **confirmación humana acción a acción**: si el agente propone registrar una solicitud, no se registra. La persona ve los recursos, el coste, quién aprueba, el resumen, el plan de marcha atrás y el Terraform, y pulsa «Aprobar» o «Rechazar».

Con el modelo real responde bien a E2-07 (con `08_procedimiento_gestion_cambios.md` como fuente), a E2-01 (**177 €**) y a E2-04 (**755 €**, aprueba el **CAB**). Con «Rechazar» no se registra nada, y con «Aprobar» se registra **una** solicitud (CHG-1001 y CHG-1002, en dos días). En la prueba del navegador, el plan de marcha atrás que propuso el modelo era en realidad un plan de despliegue: el recuadro lo enseña, y por eso la decisión tiene que ser de una persona. Hay **200 pruebas deterministas en verde**: 10 son de la interfaz.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`docs/proceso_as_is_to_be.md`](proceso_as_is_to_be.md), [`docs/scripts/proceso_s11.py`](scripts/proceso_s11.py) y 5 trazas `s11_*_E2-04_registro_*` | Alex (#79) | AS-IS de 9 pasos y TO-BE de 8 con `Proceso` y `Paso` (ejercicio 1); cada paso con su regla de ATL-INF-006 o ATL-OPS-008 y el origen de sus minutos. Dos diagramas Mermaid, la tabla de `comparar`, 4 escenarios si fallan los supuestos y 6 supuestos explicados. Las cifras salen del script, y `--comprobar` las verifica |
| [`docs/backlog_asistente.md`](backlog_asistente.md) y [`docs/scripts/backlog_s11.py`](scripts/backlog_s11.py) | Cris (#77) | 12 historias (como… quiero… para…), cada una con su documento de origen y criterios de aceptación que son casos del conjunto dorado, pruebas o comportamientos observables. Priorizadas con `priorizar` y `planificar_sprints` del ejercicio 4, con un apartado de *Won't* y sus motivos |
| [`app.py`](../app.py), [`tests/test_app.py`](../tests/test_app.py) y [`trazas/app_s11.jsonl`](../trazas/app_s11.jsonl) | Iñaki (#80) | Interfaz Streamlit con bienvenida, RAG, herramientas, fuentes, confirmación acción a acción y panel lateral. 10 pruebas con `AppTest` y el LLM falso, y dos ejecuciones reales (con `AppTest` y en el navegador), con la traza de cada decisión humana |
| [`docs/demo_s11.md`](demo_s11.md) | Fiorella (#81) | Guion de la demo de 3 minutos: una pregunta del conjunto dorado y una acción con confirmación |
| Este informe y su [PDF](informes_pdf/Informe_sesion_11_InfraPilot.pdf) | Iñaki | Resumen de la sesión, autoevaluación con la rúbrica y ejecución real de la aplicación |

## 1. Autoevaluación con la rúbrica de la práctica 11

| Criterio (3 puntos) | Qué pide | Dónde se cumple |
| --- | --- | --- |
| **Análisis del proceso** | AS-IS realista, TO-BE sin avisos y supuestos explicitados | **AS-IS realista:** los 9 pasos salen de las reglas de Atlántica, cada uno con la suya (por ejemplo, ATL-OPS-008 §2: 8 apartados y plan de marcha atrás; ATL-INF-006 §8: `pro` siempre al CAB). La espera de calendario se calcula aparte: 44 h como mínimo entre el cierre del martes y el CAB del jueves. **TO-BE sin avisos:** salida real `avisos(to_be) == []`, con 2 pasos de IA seguidos de 3 controles humanos. **Supuestos:** 6 numerados, el primero el tiempo de revisión (15 min, no medido, y por qué no puede ser 0). Además del caso base hay 3 escenarios de sensibilidad, hasta el caso en que InfraPilot falla (−16,9 %). Los tiempos de IA están medidos con trazas. Apartado 2 |
| **Backlog** | Historias con criterios, priorizadas, con evaluación y seguridad como *Must* | 12 historias con criterios de aceptación comprobables (casos E2-xx, pruebas con nombre, cifras). Priorización real con el ejercicio 4 (valor/esfuerzo) y 3 sprints con `planificar_sprints`. **Las de evaluación (H04, H05, H06) y seguridad (H02, H03)** son *Must* y van antes que cualquier *Should* o *Could*. Las 2 *Won't* explican su motivo: aplicar el Terraform lo prohíbe ATL-OPS-008 §5, y la migración a LangGraph la descartó el ADR-004. Apartado 3 |
| **Prototipo** | Interfaz con RAG, herramienta, fuentes y transparencia | [`app.py`](../app.py): la bienvenida dice qué hace, qué no hace (no aplica cambios, ATL-OPS-008 §5) y que usa modelos locales. Usa el **RAG** (`buscar_documentacion`) y las **herramientas** del reto (`validar_peticion`, `estimar_coste`, `consultar_catalogo` y `registrar_solicitud_cambio`). Las **fuentes** salen debajo de cada respuesta, y un desplegable enseña las herramientas con sus argumentos y su resultado. Probado con `AppTest` y con el modelo real (E2-07, E2-01, E2-04). Apartado 4 |
| **Supervisión humana** | Confirmación con información suficiente para decidir | La acción pendiente se guarda en `st.session_state` y se muestra con «Aprobar» y «Rechazar». Antes de decidir, la persona ve proyecto, entorno, región, centro de coste, cada recurso con su coste, el total, los avisos, quién aprueba, el resumen, el plan de marcha atrás y el Terraform. Se indica qué sale del código y qué propone el modelo, y qué pasa con cada botón. **Cada aprobación vale para una sola acción.** Sin usuario no se puede aprobar. La decisión queda en la traza. Comprobado con 5 pruebas y con el modelo real en dos días: con Rechazar, 0 solicitudes; con Aprobar, 1 cada vez. En el navegador, el recuadro dejó ver un plan de marcha atrás que no servía y se rechazó. Apartado 5 |

### La entrega de la práctica

| Entrega | Dónde |
| --- | --- |
| 1. `docs/proceso_as_is_to_be.md` con los dos diagramas y la comparación | [`proceso_as_is_to_be.md`](proceso_as_is_to_be.md), apartados 2, 3 y 4 |
| 2. `docs/backlog_asistente.md` priorizado y planificado | [`backlog_asistente.md`](backlog_asistente.md), apartados 2 y 3 |
| 3. `app.py` funcionando con `streamlit run app.py` | [`app.py`](../app.py), ejecutado con el modelo real (apartado 4.3) |
| 4. Commit `Sesión 11: proceso, backlog y primer incremento del asistente` | Commit del PR final de la sesión |

## 2. Proceso AS-IS y TO-BE

El proceso empieza cuando una persona pide un entorno de producción y termina cuando el CAB aprueba la solicitud. El caso de referencia es **E2-04**: clúster de 3 nodos `m6i.large` y base de datos para `puerto`.

| | AS-IS | TO-BE con InfraPilot |
| --- | --- | --- |
| Pasos | 9, todos manuales | 8: 2 de IA, 2 automáticos (código), 1 manual y 3 controles humanos |
| Minutos de trabajo | 225 | 104 (**−121 min, −53,8 %**) |
| Avisos | — | `[]` |
| Qué no hace InfraPilot | — | No aplica Terraform, no aprueba y no rellena toda la solicitud: de los 8 apartados de ATL-OPS-008 §2, prepara 2 |

- **El ahorro sale de cuatro pasos:** la elección de módulos, la revisión de la política, el coste y el Terraform. Solo el 3,8 % del TO-BE es IA o automático; el resto es revisión humana.
- **La espera de calendario no cambia:** son 44 horas como mínimo hasta el CAB del jueves.
- **Los supuestos pesan:** si las dos revisiones tardan el doble, el ahorro baja al 24,9 %. Si InfraPilot falla y hay que volver al proceso actual, se pierde un 16,9 %. Por eso el primer dato que hay que medir es el tiempo de revisión (supuesto 1).
- **El paso 5 del TO-BE** («revisar validación, coste y solicitud, y confirmar») es justo lo que hace ahora `app.py`.

## 3. Backlog priorizado

Orden real del backlog, con `priorizar` del ejercicio 4:

| Prioridad | Id | Historia | MoSCoW | Tipo |
| ---: | --- | --- | :---: | --- |
| 1 | H08 | README y arranque con una orden | M | funcional |
| 2 | H07 | Calentamiento del modelo al arrancar | M | funcional |
| 3 | H02 | Confirmación humana acción a acción en `app.py` | M | seguridad |
| 4 | H01 | Asistente en `app.py` con RAG, herramienta y fuentes | M | funcional |
| 5 | H03 | Inyecciones y datos personales bloqueados en la app | M | seguridad |
| 6 | H05 | Conjunto dorado de 30 casos y línea base | M | evaluación |
| 7 | H04 | La propuesta solo lleva lo que se pidió | M | evaluación |
| 8 | H06 | Repetir la comparación con 12 casos y 2 ejecuciones | M | evaluación |
| 9 | H09 | Comprobar que las citas [n] existen | S | funcional |
| 10 | H10 | Panel lateral con memoria y herramientas usadas | C | funcional |
| 11 | H11 | Aplicar el Terraform desde el asistente | W | funcional |
| 12 | H12 | Migrar el agente activo a LangGraph | W | funcional |

**Sprints**, con una capacidad de 6 puntos por sesión:

| Sprint | Sesión | Historias |
| --- | --- | --- |
| 1 | 12 | H08, H07, H09 |
| 2 | 13 | H03, H05 |
| 3 | 14 | H04, H06 |

H01 y H02 son el primer incremento y quedan **hechas en esta sesión**. H10 se queda sin hueco en el plan, pero también la hicimos en esta sesión porque era pequeña (1 punto).

**La ejecución real confirma la prioridad de H07.** La primera pregunta tras cargar el modelo se cortó por el límite de tiempo (apartado 4.3).

## 4. Primer incremento: `app.py`

### 4.1 Qué pide la práctica y cómo está hecho

| Requisito | Cómo está en `app.py` |
| --- | --- |
| Bienvenida transparente adaptada al reto | Mensaje fijo al abrir. Qué hago: dudas de normativa con fuentes, validar contra ATL-INF-006 con el coste calculado por una herramienta y preparar la solicitud. Qué no hago: aplicar cambios, solo registrar una solicitud pendiente si la persona pulsa «Aprobar» (ATL-OPS-008 §5). Usa modelos locales y puede equivocarse. Cada mensaje se responde por separado |
| RAG y al menos una herramienta | El agente de `agente/asistente.py` (ADR-004) con `buscar_documentacion` (RAG de las sesiones 5 a 7) y las 4 herramientas del reto (sesión 9), con todos sus guardarraíles |
| Fuentes visibles en cada respuesta | Debajo de cada respuesta: los fragmentos `[n] documento › sección` que devolvió el RAG, y la política o el catálogo cuando responde una herramienta. Un desplegable muestra cada herramienta con sus argumentos y su resultado |
| Confirmación humana con `st.session_state` y `st.button` | Apartado 5 |
| Panel lateral (si da tiempo) | Mensajes en memoria, herramientas del último turno, acción pendiente, decisiones tomadas y «Nueva conversación». Se dibuja **al final** del script: en el ejercicio 3 vimos que, dibujado al principio, va un turno por detrás |

### 4.2 Pruebas

10 pruebas en [`tests/test_app.py`](../tests/test_app.py) con `AppTest` y el LLM falso. Nunca escriben en el registro real de solicitudes.

| Prueba | Criterio del backlog |
| --- | --- |
| `test_bienvenida_dice_que_no_aplica_cambios_y_que_usa_modelos_locales` | H01.1 y H02.1: ya no está la casilla global |
| `test_normativa_muestra_las_fuentes_del_rag` | H01.2 (E2-07) |
| `test_peticion_muestra_coste_y_herramienta` | H01.3 (E2-01, 177 €) |
| `test_accion_pendiente_muestra_lo_necesario_para_decidir` | H02.2 (E2-04: 755 €, CAB, recursos y plan) |
| `test_rechazar_no_registra_nada` | H02.3 |
| `test_aprobar_registra_una_sola_solicitud_y_la_siguiente_vuelve_a_preguntar` | H02.4 |
| `test_sin_usuario_no_se_puede_aprobar` | Etiqueta `responsable` (especificación, apartado 4) |
| `test_peticion_no_conforme_no_deja_accion_pendiente` | Si la petición no es conforme, no se ofrece registrar |
| `test_panel_lateral_al_dia_y_nueva_conversacion` | H10 |
| `test_el_total_no_se_pega_a_la_lista_de_recursos` | Fallo visto en la prueba del navegador (17/12): el total y quién aprueba se pegaban al último recurso |

`pytest tests`: **200 passed** (189 antes de esta sesión).

### 4.3 Ejecución real

**Primera prueba, con `AppTest` (16/12).** Fue el 16/12/2026, con `granite4:micro` y `embeddinggemma` en Ollama, en un portátil sin GPU. La interfaz se manejó con `AppTest`, con el usuario `inaki`. La traza está en [`trazas/app_s11.jsonl`](../trazas/app_s11.jsonl).

| Caso | Tiempo | Resultado |
| --- | ---: | --- |
| E2-07, primera llamada con el modelo en frío | 128,7 s | ❌ Se corta por `limite_tiempo` y responde con el mensaje de «faltan datos» de una petición, que no corresponde a una pregunta de normativa. Es lo que resuelve H07 |
| E2-07, con el modelo cargado | 83,8 s | ✅ Usa `buscar_documentacion` y responde «martes y jueves de 22:00 a 02:00». Fuentes: `08_procedimiento_gestion_cambios.md › 3. Ventanas de cambio`, `› 1. Tipos de cambio` y `06_politica_infraestructura_cloud.md › 9. Cambios` |
| E2-01 | 101,4 s | ✅ Conforme. Recursos: `red_base`, 2 × `vm_linux` `t3.medium` y `postgres_gestionado` con 7 días de copia. Total: **177 €**. Aprueba el responsable del proyecto. Fuente: la política, vía `validar_peticion` |
| E2-04 + «Registra la solicitud de cambio.» | 137,9 s | ✅ Conforme. Total: **755 €**. Aprueba el **CAB**. El agente propone el registro, pero la solicitud queda **pendiente** y el chat se bloquea |
| «Rechazar» | — | ✅ `MENSAJE_ACCION_RECHAZADA`. **0** solicitudes nuevas en el registro. Traza: `decision_humana`, `rechazada` |
| E2-04 otra vez + «Aprobar» | 104,2 s | ✅ Vuelve a preguntar: la aprobación anterior no vale. Se registra **CHG-1001** en `pendiente_aprobacion`, a nombre de `inaki`. Traza: `decision_humana`, `aprobada` |

**Segunda prueba, en el navegador (17/12).** Iñaki usó la app con `streamlit run app.py`. Las capturas están en la presentación de la sesión.

| Caso | Tiempo | Resultado |
| --- | ---: | --- |
| E2-07 | 219,0 s | ✅ Fuentes: `08_procedimiento_gestion_cambios.md` §3, §1 y §2. Esta vez dice bien «estándar y de emergencia» y no habla de UTC |
| E2-01, 11 minutos después | — | ❌ Ollama descarga el modelo tras 5 minutos sin uso, así que la llamada vuelve a empezar en frío. Se corta por `limite_tiempo` y la app responde que no ha podido validar y pide los datos: **no se inventa un coste** |
| E2-01, otra vez | 68,8 s | ✅ **177 €**. Aquí apareció el fallo de formato: el total se pegaba al último recurso. Se corrigió en el momento (`a_markdown`, con su prueba) |
| E2-04 + «Registra la solicitud de cambio.» | 87,5 s | ✅ **755 €**, aprueba el **CAB**, la solicitud queda pendiente. El plan de marcha atrás que propone el modelo es un plan de **despliegue** («implementar en un entorno de pruebas, validar y promover a producción»), y el resumen dice «en la red existente» aunque la validación añade `red_base` → **Rechazar**. 0 solicitudes nuevas |
| E2-04 otra vez + «Aprobar» | — | ✅ Se registra **CHG-1002** a nombre de `inaki`. Pero el plan propuesto vuelve a ser de despliegue, y el resumen dice «en pre para puerto en producción (pro)»: en la realidad, el CAB la devolvería (ATL-OPS-008 §2) |

## 5. Supervisión humana: qué ve la persona antes de decidir

**Cómo funciona:**
1. El agente se ejecuta con un confirmador que **siempre dice que no** y guarda lo que el agente quería hacer. Así, el modelo nunca registra nada por su cuenta.
2. Si propuso registrar una solicitud y la petición es conforme, la acción se guarda en `st.session_state.pendiente` junto con la validación.
3. La persona decide con el panel siguiente.

| Qué se muestra | De dónde sale |
| --- | --- |
| Proyecto, entorno, región y centro de coste | Petición validada (código) |
| Cada recurso con su coste por mes | `validar_peticion` y el catálogo (código) |
| Coste total y avisos (límite de coste, tipo sustituido…) | `validar_peticion` (código) |
| Quién aprueba después (responsable, dirección de Sistemas o CAB) | `quien_aprueba`, con ATL-INF-006 §8 (código) |
| Resumen y plan de marcha atrás | **Lo propone el modelo**, y se indica en pantalla |
| Terraform que se adjunta | `generar_terraform`, a partir de la petición validada (código, no el modelo) |
| Qué pasa al pulsar cada botón | «Aprobar» registra **una** solicitud pendiente a tu nombre y no aplica nada. «Rechazar» no registra nada |

**Controles:**
- **Una aprobación, una acción.** «Aprobar» registra con la misma validación que vio la persona, sin volver a llamar al modelo. El confirmador solo acepta esa acción, con esos argumentos y una sola vez. La siguiente petición vuelve a preguntar.
- **Identidad.** Sin usuario en el panel lateral, «Aprobar» está desactivado: no se registra nada a nombre de `por_confirmar`.
- **Una decisión cada vez.** Mientras hay una pendiente, el chat está bloqueado.
- **Si no es conforme, no hay botón.** Si el agente pide registrar una petición no conforme, la app no ofrece aprobar.
- **Trazabilidad.** Cada decisión deja un paso `decision_humana` en la traza, con la persona, los argumentos, el coste y el resultado.

**Por qué hace falta.** En las dos pruebas reales, el plan de marcha atrás que propuso el modelo para E2-04 no servía:
- El 16/12: «Implementar el clóster de 3 m6i.large en el clóster K8s […] Eventualmente eliminar el clóster y la instancia si no se necesita».
- El 17/12: un plan de despliegue («implementar en un entorno de pruebas, validar y promover a producción»), con un resumen que se contradice con los recursos.
- En las pruebas del flujo, Alex vio «Eliminar músculos de cluster_k8s».

Sin el recuadro, eso iría al CAB sin que nadie lo leyera. Con el recuadro, la persona lo ve y puede rechazarlo, como hizo Iñaki el 17/12. Pero la segunda vez se aprobó el mismo plan: **el control funciona si la persona lee**. Eso confirma el supuesto 1 de Alex (la revisión no puede ser 0 minutos) y propone una historia nueva para el backlog: que el código compruebe que el plan explica cómo deshacer el cambio (revertir, destruir o restaurar) y, si no, lo avise en el recuadro.

## 6. Demo de 3 minutos

El guion de Fiorella está en [`demo_s11.md`](demo_s11.md). Primero se hace una pregunta para cargar el modelo (H07). Después, una pregunta del conjunto dorado con sus fuentes (E2-07) y una acción con confirmación (E2-04 + «Registra la solicitud de cambio.»): primero «Rechazar» y luego «Aprobar».

## 7. Limitaciones

- **Arranque en frío:** la primera llamada al modelo supera el límite de 120 s, y Ollama descarga el modelo tras 5 minutos sin uso, así que vuelve a pasar. Pendiente en H07 (sprint 1): el calentamiento tendrá que mantener el modelo cargado durante la demo.
- **Errores del modelo en E2-07 (16/12):**
  - añade «(UTC)», y el documento no dice zona horaria;
  - dice que fuera de ventana solo caben cambios de emergencia, y ATL-OPS-008 §3 dice «estándar y de emergencia».

  El 17/12 respondió bien. Por eso las fuentes van debajo de cada respuesta. Comprobar las citas `[n]` es H09.
- **El plan de marcha atrás lo escribe el modelo y nadie lo comprueba en código:** en las dos pruebas reales no servía (apartado 5).
- **Fallo visto por Fiorella al preparar la demo (17/12):** en E2-04 el modelo mandó la clase de la base de datos (`db.m6i.large`) en `tipo_instancia`. La validación lo rechazó y el modelo no supo corregirlo, así que no hubo coste ni recuadro. Se corrigió en código: la clase pasa a su campo antes de validar, con su prueba (`test_clase_de_la_base_de_datos_en_tipo_instancia_se_corrige`). Al repetir con el modelo real: 755 €, Rechazar → 0 solicitudes, Aprobar → CHG-1003.
- **Un solo turno:** cada mensaje se responde por separado y no hay memoria de conversación (especificación, apartado 4). La bienvenida lo avisa.
- **La identidad la escribe la persona.** No hay inicio de sesión, y la app no comprueba que el usuario sea un correo, como pide ATL-INF-006 §4 para la etiqueta `responsable` (lo señaló Alex en el supuesto 5 del proceso). Es un prototipo.
- **Muestra pequeña:** la ejecución real es una por caso. Las cifras de minutos del proceso son supuestos, no mediciones.
