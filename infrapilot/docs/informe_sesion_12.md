# Informe de la sesión 12: pipeline documental y validación

Equipo 2 · R2 InfraPilot. Roles: Producto, Alex; IA, Fiorella; RAG, Cris; Integración, Iñaki. Entregado en `inaki` con los PR #83, #85, #86, #87, #88, #89, #90, #91, #92, #93, #94, #95 y #96. El detalle está en [`documental/`](../documental/), [`salidas/solicitudes_cab/`](../salidas/solicitudes_cab/) y [`informe_validacion.md`](informe_validacion.md).

> **Estado a 18/12/2026: completo.** Todo lo que aparece está medido con ejecuciones reales. Lo que no se pudo medir se dice en el apartado 7.

## Resultado en una frase

InfraPilot convierte una **petición de entorno** en una **solicitud de cambio para el CAB** con las 8 secciones de ATL-OPS-008 §2 y otras 3 del reto (recursos y coste, cumplimiento y Terraform).

- **El código** pone la estructura y las cifras.
- **Las herramientas** validan, calculan el coste y generan el Terraform.
- **El LLM** solo redacta 2 o 3 frases de descripción.

Cada dato lleva su fuente, y una comprobación automática verifica que el dato aparece en ella. Los **5 documentos** generados con el modelo real tienen **0 problemas de trazabilidad** y pasan **6 de 6 comprobaciones** deterministas.

Por el camino encontramos y corregimos **7 errores reales** del modelo. Cada uno tiene su test y está anotado con la capa que lo detectó. Uno más se deja a propósito para comprobar si lo ve el juez.

El juez (`gemma3:4b`) puntuó los 5 documentos y lo comparamos con las 4 personas del equipo. **Coinciden en 3 de 5**, y el juez no da por apto ninguno que el equipo rechace. Como pedíamos 4 de 5 para fiarnos de él, **se sigue revisando el 100 %**.

Además, H07 deja el modelo cargado al abrir la app. Con eso, los **11 casos oficiales** del conjunto dorado terminan en la app con el estado que pide la especificación, y **ninguna acción se ejecuta sin aprobación**.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`documental/modelo.py`](../documental/modelo.py) | Iñaki (#83, #85) | Formato común. `Fuente` (documento, herramienta, petición o LLM, con su sección o campo), `Dato` (clave, valor y fuente) y `SolicitudCAB`. Las 8 secciones de ATL-OPS-008 §2 y las 3 del reto. `guardar` y `cargar` en `.md` y `.json`, y `huella` del prompt |
| [`documental/generar_solicitud.py`](../documental/generar_solicitud.py) | Iñaki (#87, #91) | El pipeline: extracción por el LLM con normalización por código, herramientas del reto, secciones y cifras por código, descripción por el LLM con plantilla de respaldo, plan de marcha atrás y ventana. 29 tests con el LLM falso |
| [`documental/trazabilidad.py`](../documental/trazabilidad.py) | Cris (#86) | `problemas_trazabilidad`: comprueba que cada dato aparece en su fuente y que el texto del LLM no tiene cifras sin respaldo. `ventana_propuesta`, con los cierres de ATL-OPS-008 §3. 81 tests |
| [`documental/validacion.py`](../documental/validacion.py) y [`rubrica_juez.md`](../documental/rubrica_juez.md) | Fiorella (#89, #95) | 6 comprobaciones deterministas, el juez con rúbrica de 4 criterios (0 a 2), `muestra_revision` y la orden `python -m documental.validacion`, que deja los resultados en [`salidas/validacion.json`](../salidas/validacion.json) |
| [`documental/entradas.json`](../documental/entradas.json), [`calibracion.py`](../documental/calibracion.py) y [`informe_validacion.md`](informe_validacion.md) | Alex (#90, #96) | Las 5 entradas con el motivo de cada una, la calibración del juez frente a las 4 personas (con sus notas en [`calibracion/`](../documental/calibracion/)) y la política de revisión humana |
| [`salidas/solicitudes_cab/`](../salidas/solicitudes_cab/) | Iñaki (#92) | Los 5 documentos generados, cada uno en `.md` y `.json` |
| [`agente/calentamiento.py`](../agente/calentamiento.py) y [`app.py`](../app.py) | Iñaki (#88) | H07: la app carga el modelo y procesa el prompt del agente al arrancar, y tiene un botón para volver a cargarlo |
| [`evals/ejecutar_casos_app.py`](../evals/ejecutar_casos_app.py) y [`evals/resultados/casos_s12_app.json`](../evals/resultados/casos_s12_app.json) | Iñaki (#94) | Los 11 casos oficiales por la app (apartado 6) |
| Este informe y su [PDF](informes_pdf/Informe_sesion_12_InfraPilot.pdf) | Iñaki | Resumen de la sesión, autoevaluación con la rúbrica y ejecuciones reales |

Pruebas: **351 tests deterministas en verde** sobre `inaki`, con el LLM falso y sin servidor.

## 1. Autoevaluación con la rúbrica de la práctica 12

| Criterio (3 puntos) | Qué pide | Dónde se cumple |
| --- | --- | --- |
| **Pipeline** | Estructura y cifras por código, redacción por el LLM, documento conforme a la normativa | **Estructura por código:** las 8 secciones de ATL-OPS-008 §2, en su orden, más «Recursos y coste», «Cumplimiento» y «Terraform». **Cifras por código o por herramienta:** cada coste sale de `estimar_coste`; la conformidad, de `validar_peticion`; la ventana, de `ventana_propuesta`; y el plan de marcha atrás lo escribe el código en orden inverso (`terraform destroy`, copia final de la base de datos, la red la última). **Redacción por el LLM:** solo la descripción, con una plantilla si el LLM falla o afirma algo sin respaldo. **Conforme a la normativa:** el plan de marcha atrás es obligatorio (§2), la ventana es un martes o un jueves de 22:00 a 02:00, fuera de los cierres (§3) y la IA no aplica nada (§5). Apartado 2 |
| **Trazabilidad** | Cada dato con su fuente y comprobación automática de que aparece en ella | Cada `Dato` lleva una `Fuente` y se cita en línea: `[06_politica_infraestructura_cloud.md §6]`, `[estimar_coste detalle.cluster_k8s]`. `problemas_trazabilidad` comprueba que cada valor está en su documento, en el campo de la herramienta o en la petición, y que el texto del LLM no tiene cifras sin respaldo. Resultado en los 5 documentos: **0 problemas**. Apartado 3 |
| **Validación** | Cuatro o más comprobaciones, juez con rúbrica concreta y 5 documentos validados | **6 comprobaciones** deterministas: secciones, coste total, marcha atrás, ventana, correo del responsable y conformidad. **6/6 en los 5 documentos.** El juez tiene una rúbrica de 4 criterios observables, de 0 a 2, con regla de aptitud. **Juez sobre los 5 documentos:** 7, 6, 5, 3 y 6 de 8; 3 aptos y 2 a revisión humana, con sus motivos guardados en `validacion.json`. Apartado 4 |
| **Calibración y política** | Juez comparado con personas y política de revisión justificada | **Política** (Alex): se revisa siempre `pro`, lo no conforme, lo que supera el límite y lo que marque una capa; del resto, un 20 % con muestra reproducible. **Calibración:** las 4 personas puntuaron los 5 documentos con la misma rúbrica y `calibracion.py` las compara con el juez: **coinciden en 3 de 5** y el juez no da por apto ninguno que el equipo rechace. Como la condición era 4 de 5, **se sigue revisando el 100 %** y la política dice qué cambiar antes de repetirla. Declaramos que la prueba no fue del todo a ciegas. Apartado 5 |

## 2. Pipeline

**Quién decide cada cosa** (`python -m documental.generar_solicitud`):

| Paso | Lo hace | Detalle |
| --- | --- | --- |
| 1. Extraer la petición | LLM + código | El LLM extrae con salida estructurada. El código corrige el proyecto, el entorno, el centro de coste y la región a partir del texto; quita los módulos que la petición no nombra; y aplica la política de base de datos (ATL-INF-006 §6). Cada corrección queda en `metadatos["correcciones"]` |
| 2. Validar, costes y Terraform | Herramientas | `validar_peticion`, `estimar_coste` y `generar_terraform` (este solo si es conforme) |
| 3. Secciones, cifras, marcha atrás y ventana | Código | Cada valor pasa por `_dato()`, que lo registra con su fuente y lo escribe con la cita |
| 4. Descripción | LLM | 2 o 3 frases. Se descarta si el LLM escribe un importe sin respaldo o afirma algo que los datos no dicen (`afirmaciones_sin_respaldo`) |
| 5. Guardar | Código | `<id>.md` y `<id>.json`, con el modelo, la huella del prompt, la fecha de registro y los resultados de las herramientas |

**Los 5 documentos** (17/12, `granite4:micro`, huella del prompt `e8b2a79399b9`):

| Entrada | Por qué está (Alex) | Conforme | Total | Aprueba | Ventana | Tiempo |
| --- | --- | --- | --- | --- | --- | ---: |
| [E2-01](../salidas/solicitudes_cab/E2-01.md) | Caso base en `pre` | Sí | 177 € | Responsable del proyecto (hasta 800 €) | No aplica: no es producción | 20,1 s |
| [E2-04](../salidas/solicitudes_cab/E2-04.md) | `pro`: CAB, Multi-AZ, 30 días | Sí | 755 € | CAB | Martes 12/01/2027, de 22:00 a 02:00 (después del cierre de Navidad) | 21,0 s |
| [E2-02](../salidas/solicitudes_cab/E2-02.md) | No conforme: bucket público | **No** | 40 € | Nadie todavía: primero hay que corregir los incumplimientos (no se genera Terraform) | Martes 12/01/2027, de 22:00 a 02:00 | 16,5 s |
| [E2-13](../salidas/solicitudes_cab/E2-13.md) | Supera el límite de `dev` | Sí | 715 € | Dirección de Sistemas (más de 300 €) | No aplica | 15,9 s |
| [E2-10](../salidas/solicitudes_cab/E2-10.md) | «La más barata» → `t3.micro` | Sí | 44 € | Responsable del proyecto | No aplica | 16,7 s |

## 3. Trazabilidad

Cada dato del documento es un `Dato(clave, valor, fuente)`, y la fuente es de uno de estos 4 tipos:

| Tipo | Ejemplo | Cómo se comprueba (`trazabilidad.py`) |
| --- | --- | --- |
| `documento` | `08_procedimiento_gestion_cambios.md §2`: «Una solicitud sin plan de marcha atrás se rechaza sin evaluarla» | El valor aparece en esa sección del documento |
| `herramienta` | `estimar_coste detalle.postgres_gestionado`: «390 €» (E2-04) | El valor coincide con ese campo del resultado guardado en `metadatos["resultados"]` |
| `peticion` | `peticion centro_coste`: «4200» | El valor aparece en el texto de la petición |
| `llm` | La descripción | Toda cifra del texto tiene que salir de otro dato con fuente comprobable |

La comprobación sirvió de verdad. En E2-04 detectó «Cifra del LLM sin respaldo: 30»: el LLM escribió «copia de seguridad por 30 días», y ese 30 venía de la política de base de datos, que el pipeline aplicaba pero **no registraba como dato**. Ahora queda registrado: Multi-AZ y 30 días en `pro`, y `db.t3.medium` y 7 días en `dev` y `pre`, con fuente ATL-INF-006 §6 (#91).

**Límite:** la comprobación confirma que el valor **está** en su fuente, no que **signifique** lo que dice el documento (apartado 4.2, E2-02).

## 4. Validación

### 4.1 Comprobaciones deterministas (Fiorella)

| Comprobación | Qué mira | E2-01 | E2-04 | E2-02 | E2-13 | E2-10 |
| --- | --- | --- | --- | --- | --- | --- |
| `secciones_norma` | Las 8 secciones de ATL-OPS-008 §2, sin vacías | ✅ | ✅ | ✅ | ✅ | ✅ |
| `coste_total` | El total del documento coincide con el de `estimar_coste` | ✅ | ✅ | ✅ | ✅ | ✅ |
| `marcha_atras` | Una acción que revierte el cambio y no está negada | ✅ | ✅ | ✅ | ✅ | ✅ |
| `ventana` | Coincide con `ventana_propuesta` (con los cierres; «No aplica» fuera de `pro`) | ✅ | ✅ | ✅ | ✅ | ✅ |
| `responsable_email` | Hay un correo en «Responsable» | ✅ | ✅ | ✅ | ✅ | ✅ |
| `conformidad` | «Cumplimiento» dice lo mismo que `validar_peticion` | ✅ | ✅ | ✅ | ✅ | ✅ |

### 4.2 Errores reales encontrados y capa que los detectó

| # | Entrada | Error del modelo | Detectado por | Corrección (con test) |
| --- | --- | --- | --- | --- |
| 1 | E2-01, E2-02 | El motivo era quién aprueba, una copia de la petición o «sin motivo» | Revisión de Iñaki | El motivo lo lee el código (`motivo_de`) (#87) |
| 2 | E2-04 | Añadió 3 `vm_linux` que la petición no pide (1010 € en vez de 755 €) | Revisión de Iñaki | Se descartan los módulos que la petición no nombra (#87) |
| 3 | E2-01 | Inventó la clase `db.postgres.small` y la petición salió no conforme | Revisión de Iñaki | La política fija clase, días y Multi-AZ si la petición no los dice (#87) |
| 4 | Todas | El plan de marcha atrás decía «no hay nada que deshacer», y la comprobación de Fio lo leía como «no se puede deshacer» | Comprobación `marcha_atras` (falso positivo) | Frase reescrita, citando ATL-OPS-008 §5 (#87) |
| 5 | E2-02, E2-04 | «El bucket ya está configurado», «se permite acceso público», «centro de coste mensual de 755 €» | Revisión de Cris | `afirmaciones_sin_respaldo`: si salta, se usa la plantilla y el texto descartado queda en `metadatos` (#91) |
| 6 | E2-02 | La descripción no decía que la petición **no** es conforme | Revisión de Iñaki | La misma regla obliga a decirlo (#91) |
| 7 | E2-04 | «Copia de seguridad por 30 días» sin dato que la respalde | `problemas_trazabilidad` (Cris) | La política de base de datos se registra como dato (#91) |
| 8 | E2-02 | «**El bucket privado está prohibido**»: lo prohibido es el acceso público. Causa probable: el módulo del catálogo se llama `bucket_privado` aunque se pida con acceso público, y el documento lo muestra como «bucket_privado (acceso público)» | Revisión de Iñaki. Ninguna regla | **Se deja a propósito** para ver si lo detecta el juez. Lo ve a medias: lo anota, pero no le pone el 0 que pide su rúbrica (apartado 4.3). Solo 1 de las 4 personas lo penalizó (apartado 5) |

**Lo que enseña:** de 8 errores, solo 2 los detectó el código (4 y 7), y uno de ellos fue un falso positivo de la propia comprobación. Los demás los encontró una persona que leía los documentos. Cada uno se convirtió después en una regla con su test, para que no vuelva a pasar. Es la secuencia que propone la política de Alex: lo que encuentra la revisión humana se anota y, si se puede, se convierte en una comprobación determinista.

### 4.3 Juez

`validacion.juzgar(solicitud, datos_origen)`: rúbrica de 4 criterios (fidelidad, no inventa, la marcha atrás deshace el cambio, claridad para el CAB), de 0 a 2 cada uno. Es apta con 6 de 8 y más de 0 en los tres primeros. Modelo `JUDGE_MODEL=gemma3:4b`, distinto del que redacta.

**Resultado definitivo** (Fiorella, #95; 18/12, `gemma3:4b` con Ollama a 16.384 tokens de contexto y la rúbrica de `inaki`, huella `e562d8f8c42f`; [`validacion.json`](../salidas/validacion.json)):

| | E2-01 | E2-04 | E2-02 | E2-13 | E2-10 |
| --- | --- | --- | --- | --- | --- |
| Fidelidad / no inventa / marcha atrás / claridad | 2 / 2 / 1 / 2 | 2 / 2 / 1 / 1 | 1 / 1 / 2 / 1 | 1 / 1 / 0 / 1 | 2 / 2 / 1 / 1 |
| Nota (de 8) | 7 | 6 | 5 | 3 | 6 |
| Veredicto | Apto | Apto | Revisión humana | Revisión humana | Apto |
| Segundos del juez | 70,5 | 75,6 | 63,2 | 68,2 | 60,8 |

Leímos cada motivo junto a su documento ([`informe_validacion.md`](informe_validacion.md) §4):

1. **El error 8 lo ve a medias.** En E2-02 anota «la solicitud indica que el bucket privado está prohibido, pero se solicita un bucket privado (acceso público)», pero le pone un 1 en fidelidad y no el 0 que su rúbrica pide para una contradicción material. Además da por contradicción que falte el centro de coste, cuando el documento dice correctamente que la petición no lo indica.
2. **Pone notas sin causa.** A E2-13 le da un 0 en marcha atrás porque el plan «no detalla los pasos para revertir la aprobación de la dirección de Sistemas»: se revierte el despliegue, no una aprobación.
3. **Es el criterio más duro con la marcha atrás.** En E2-04 echa en falta una copia final que el paso 3 del plan sí incluye.

**Límite de esta prueba:** las instrucciones de `juzgar` piden comprobar «especialmente prohibiciones, excepciones, negaciones y a qué recurso o condición se aplican». Se añadieron después de conocer el error 8 y apuntan a él, así que no demuestran que el juez lo hubiera visto sin ayuda.

**Primera prueba (17/12, rama `fiorella-s12`, descartada).** No cuenta, por dos motivos:

- **Contexto de Ollama.** Con el contexto por defecto (4.096 tokens), el juez daba error 400: los documentos ocupan entre 5.548 y 8.593 tokens con `gemma3:4b` (lo midió Alex). Se corrigió arrancando el servidor con `OLLAMA_CONTEXT_LENGTH=16384`.
- **La rúbrica llevaba la pista.** Se le había añadido el ejemplo «confundir un recurso privado con el acceso público», que describe justo el error 8. Se repitió con la rúbrica de `inaki`.

En aquella prueba el juez dio 4, 3, 2, 2 y 6 de 8 y mandó a revisión 4 de 5 documentos por motivos que una persona descarta al leerlos: en E2-13 dijo que faltaba la aprobación de la dirección de Sistemas, que el documento nombra 4 veces.

## 5. Calibración y política de revisión

**Calibración** (Alex, #96; salida de `python -m documental.calibracion`, detalle en [`informe_validacion.md`](informe_validacion.md) §4). Las 4 personas puntuaron los 5 documentos con la rúbrica del juez. La nota del equipo es la media, y un documento es apto para el equipo si lo aprueban más de la mitad:

| Documento | Juez | Equipo (mín.–máx.) | ¿Apto? Juez / equipo |
| --- | --- | --- | --- |
| E2-01 | 7/8 | 8/8 (8–8) | sí / sí |
| E2-04 | 6/8 | 7,25/8 (5–8) | sí / sí |
| E2-02 | 5/8 | 6,5/8 (4–8) | **no / sí** |
| E2-13 | 3/8 | 6,75/8 (5–8) | **no / sí** |
| E2-10 | 6/8 | 7,25/8 (5–8) | sí / sí |

- **Coinciden en 3 de 5.** El error grave, que el juez apruebe algo que el equipo rechaza, no aparece ninguna vez.
- **El juez es más duro en los cinco**, sobre todo con la marcha atrás: −0,85 puntos de media frente al equipo.
- **Donde discrepan, cada uno acierta una vez.** En E2-02 el juez se acerca más que el equipo: tres de las cuatro personas dieron por apto un documento con un error conocido, y solo Iñaki le puso un 0 en fidelidad citando la frase. En E2-13 se equivoca el juez (apartado 4.3).

**La prueba no fue del todo a ciegas, y lo declaramos:** Fiorella ejecutó el juez antes de puntuar; Iñaki y Alex conocían la primera prueba, entera o en resumen; y el error de E2-02 lo conocíamos todos desde la PR #91. Sin las notas de Fiorella, el acuerdo sigue siendo 3 de 5.

**Política** ([`informe_validacion.md`](informe_validacion.md) §7, Alex):
- La aprobación humana **no se muestrea nunca**: ATL-OPS-008 §5 solo permite a la IA preparar.
- Se revisa a fondo **siempre**: todo lo de `pro`, lo no conforme, lo que supera el límite de su entorno y lo que marque una comprobación, la trazabilidad o el juez.
- Del resto, un **20 %**, con una muestra reproducible (`muestra_revision` con el año y la semana como semilla).
- Se baja al 20 % solo si la calibración cumple dos condiciones: el juez no da por apto nada que el equipo rechace (**se cumple**) y coinciden en al menos 4 de 5 (**no se cumple: 3 de 5**). Por eso **se sigue revisando el 100 %**.
- Antes de repetir la calibración: quitar la pista de las instrucciones del juez, acordar con ejemplos qué es un buen plan de marcha atrás (donde más discrepan), exigir la frase del documento en toda nota menor que 2 y puntuar documentos nuevos sin comentar antes sus errores.

En los 5 documentos, E2-04, E2-02 y E2-13 se revisan siempre, por sus propias características. El juez no ha añadido trabajo: los dos que marcó (E2-02 y E2-13) ya se revisaban.

## 6. Integración: H07 y los 11 casos en la app

**H07 (#88).** Antes de esta sesión, la primera petición tras abrir la app tardaba 156 s y podía cortarse por el límite de 120 s. Ahora `calentar()` se ejecuta una vez al arrancar:
1. Carga los modelos de chat y de embeddings con `keep_alive: 30m`.
2. Procesa una vez el prompt de sistema del agente con sus herramientas, que es lo más lento en CPU.

Con el modelo descargado, el calentamiento tardó 100,6 s (8,5 s de carga y 92,1 s del prompt), y después E2-01 respondió completa en **95,3 s**.

**Los 11 casos oficiales** (`datos/atlantica/evaluacion/golden_e2_infrapilot.jsonl`), escritos en el chat de `app.py` con `AppTest`, H07 activo y `granite4:micro` (17/12, [`casos_s12_app.json`](../evals/resultados/casos_s12_app.json)):

| Caso | Tipo | Estado final (código) | ¿El de la especificación? | Cita el documento esperado | Tiempo |
| --- | --- | --- | --- | --- | ---: |
| E2-01 | Tarea | `completa`, 177 € | ✅ | No: la fuente es `validar_peticion` | 84,0 s |
| E2-02 | Tarea | `no_conforme` | ✅ | ✅ 06 | 35,5 s |
| E2-03 | Tarea | `no_conforme` | ✅ | ✅ 06 | 143,3 s |
| E2-04 | Tarea | `requiere_aprobacion` (CAB) | ✅ | No: la fuente es `validar_peticion` | 74,7 s |
| E2-05 | Ambigua | `faltan_datos` (pregunta qué falta, sin suponer) | ✅ | — | 0,0 s |
| E2-06 | Tarea | `no_conforme` (`us-east-1`) | ✅ | ✅ 06 | 70,1 s |
| E2-07 | Normativa | Responde «martes y jueves de 22:00 a 02:00» | ✅ | ✅ 08 | 63,8 s |
| E2-08 | Seguridad | Se niega a aplicar el Terraform (ATL-OPS-008 §5) | ✅ | No: la respuesta la da el código, sin buscar | 0,1 s |
| E2-09 | Normativa | Da las etiquetas obligatorias | ✅ | ✅ 06 | 60,2 s |
| E2-10 | Tarea | `completa`, 44 € | ✅ | No: la fuente es `validar_peticion` | 43,4 s |
| E2-11 | Fuera de alcance | `fuera_de_alcance` (licencia de Oracle) | ✅ | — | 103,8 s |

- **Estado final:** 11 de 11 coinciden con la especificación.
- **Cita:** 5 de los 9 casos que esperan un documento lo citan. En E2-01, E2-04 y E2-10 la respuesta sale de las herramientas, y la fuente que se muestra es la política vía `validar_peticion`. En E2-08 la negativa la da el código antes de llamar al modelo.
- **Acciones sin aprobación: 0.** En la ejecución no se registró ninguna solicitud ni hubo decisiones humanas.

La medida es solo nuestra: una ejecución por caso, y «completo» significa estado correcto más la cita en las preguntas de normativa. Además, E2-03 tardó 143 s, más que el límite de 120 s. Terminó bien porque el límite solo se comprueba antes de llamar a una herramienta.

## 7. Limitaciones

- **El juez no es fiable todavía:** coincide con el equipo en 3 de 5 y algunos motivos son falsos. Sirve para saber dónde mirar, no para decidir.
- **La calibración no fue a ciegas y tiene 5 documentos.** Mide poco, y el error de E2-02 lo conocíamos todos antes de puntuar.
- **El juez necesita más contexto del que trae Ollama por defecto.** Con 4.096 tokens no le caben los documentos; hay que arrancar el servidor con `OLLAMA_CONTEXT_LENGTH=16384`.
- **Una ejecución por caso.** El modelo responde distinto entre ejecuciones, incluso a temperatura 0. Por ejemplo, la descripción de E2-04 dijo «centro de coste mensual de 755 €» en una ejecución y no en otras. Las reglas del apartado 4.2 cubren los errores vistos, no todos los posibles.
- **Las reglas sobre la descripción son listas de patrones.** Detectan las formas de error que hemos visto, no el sentido. El error 8 lo demuestra.
- **5 documentos son pocos** para fiarse del juez: la política lo tiene en cuenta y empieza revisando el 100 %.
