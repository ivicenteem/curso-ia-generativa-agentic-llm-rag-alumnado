# Sesión 11 · Demo de InfraPilot (3 minutos)

**Objetivo:** enseñar una respuesta con RAG y fuentes, y una solicitud de cambio que solo se registra tras confirmación humana.

**Estado:** mi ensayo del 17/12/2026 y el fallo de E2-04 quedan registrados abajo. Iñaki compartió capturas de su propia prueba del 17/12 (usuario `inaki`, CHG-1002); no son resultados de mi reintento. La corrección de código y su prueba unitaria están verificadas; mi repetición en vivo sigue pendiente.

## Guion minuto a minuto

| Tiempo | Quién habla | Qué se teclea / hace | Qué se enseña |
| --- | --- | --- | --- |
| 0:00–0:15 | Presenta | Explica que InfraPilot responde con fuentes y prepara cambios, pero no los aplica automáticamente. | Pantalla inicial; anticipar que las capturas de apoyo son de la prueba de Iñaki. |
| 0:15–0:45 | Opera y presenta | Pregunta dorada E2-07: **«¿Cuándo puedo aplicar un cambio normal en producción?»** | Enseñar respuesta y citas de `08_procedimiento_gestion_cambios.md`. Si la respuesta tarda más que el tiempo disponible, usar la captura de Iñaki y decir que su ejecución tardó **219,0 s**. |
| 0:45–1:35 | Opera y presenta | E2-04: **«Entorno de producción para puerto con clúster de 3 nodos m6i.large y base de datos. Centro de coste 4200. Registra la solicitud de cambio.»** Revisar la tarjeta. Si el plan vuelve a describir un despliegue en vez de una reversión, explicar el problema y pulsar **Rechazar**. | La captura de Iñaki muestra **755 €/mes**, región `eu-south-2` y aprobación posterior del **CAB**. Su primera tarjeta contiene un plan de despliegue, no de marcha atrás; por eso la rechazó. |
| 1:35–2:45 | Opera y presenta | Repetir el mismo texto E2-04. Leer la nueva tarjeta completa y comprobar que el plan sí explica cómo revertir. Pulsar **Aprobar** solo si el plan es válido. | Mostrar que **Rechazar** no registra nada. En la prueba de Iñaki, tras repetir y aprobar, quedó **CHG-1002** en estado pendiente de aprobación; no se aplicó ningún cambio. Las capturas no muestran el plan de la segunda tarjeta: comprobarlo en directo, sin asumir que se corrigió. |
| 2:45–3:00 | Presenta | Cierra: la herramienta valida y estima; la persona revisa y decide; el CAB todavía debe aprobar antes de que el pipeline aplique un cambio. | Dejar visible el resultado real de la sesión o, si se usaron capturas, atribuirlas a Iñaki. |

### Calentamiento previo al cronómetro (también muestra RAG)

Antes de la demo, hacer una consulta inocua aparte para cargar el modelo local. En mi ensayo pregunté **«¿Qué etiquetas son obligatorias en una petición de infraestructura?»**, equivalente por tema a E2-09 (no era el texto literal del caso dorado), y tardó **50,1 s** tras iniciar Ollama. Esa consulta de calentamiento es distinta de E2-07, la pregunta de procedimiento prevista para la demo.

## Plan B: modelo local lento

El arranque en frío del modelo local en CPU puede superar los 120 segundos. Antes de que empiece el cronómetro, cargar el modelo con una consulta inocua y mantener la app abierta. Aun así, la captura E2-07 de Iñaki registra **219,0 s**: el calentamiento no garantiza que todas las respuestas quepan en tres minutos. Si la demo se alarga, mostrar la captura como evidencia de la prueba de Iñaki del 17/12, no como una ejecución propia ni en directo.

## Registro de ejecución y evidencias

Ejecución del 17/12/2026 con `granite4:micro` y `embeddinggemma` locales, desde el worktree `practica_s10` en la rama `inaki-s11`. El usuario configurado en la app fue `Fiorella`.

- **Calentamiento sobre E2-09:** la primera petición falló porque Ollama no estaba iniciado (`Connection refused` en `localhost:11434`). Tras iniciar el servicio local se repitió y respondió en **50,1 s**. La respuesta identificó las cuatro etiquetas y mostró citas de `06_politica_infraestructura_cloud.md`, §§4, 7 y 3. El servidor disponible en esta máquina usó GPU; no se midió aquí un arranque en frío de más de 120 s en CPU.
- **E2-01:** ejecutada en **14,7 s**. La app mostró petición conforme; `red_base` (35 €/mes), dos `vm_linux` t3.medium (36 €/mes cada una), `postgres_gestionado` db.t3.medium con 7 días de copia (70 €/mes), total **177 €/mes** y aprobación del responsable del proyecto. La fuente mostrada fue la política ATL-INF-006 aplicada por `validar_peticion`. No se solicitó registrar un cambio en este caso.
- **E2-04 (primer intento):** ejecutada en **24,0 s**, pero no llegó a una tarjeta de confirmación. El modelo pasó el valor de la base de datos como `recursos.1.tipo_instancia = db.m6i.large`; debía usar el campo `clase` para `postgres_gestionado`. La herramienta rechazó el formato en `tipo_instancia` (reservado para tamaños de máquina, como `m6i.large`). El agente repitió la validación con los mismos argumentos, consultó el catálogo, volvió a fallar al estimar y terminó el bucle con «No he podido validar la petición…», sin coste ni conformidad. La app pidió confirmar datos que ya estaban en el mensaje y mostró la fuente del catálogo.
- **E2-04 (reintento con el mismo texto):** se repitió literalmente la petición anterior, incluida «Registra la solicitud de cambio». En **53,1 s**, la app volvió a responder «No he podido validar la petición con la herramienta de la política, así que no te doy coste ni conformidad» y pidió confirmar proyecto, entorno, centro de coste y recursos. Las herramientas mostradas fueron `validar_peticion` (dos veces), `consultar_catalogo` y `estimar_coste`; no apareció una tarjeta de decisión ni un coste.
- **Decisiones de mi ensayo fallido:** no se pulsó **Rechazar** ni **Aprobar** en ninguno de los intentos: no había una solicitud pendiente ni una tarjeta válida que revisar. El rechazo y la aprobación no se ejecutaron en mi sesión; no presentar ese reintento como una aprobación.
- **Corrección posterior:** se actualizó el worktree `inaki-s11` a `9d4f410`. El modelo `Recurso` normaliza `db.*` de `tipo_instancia` a `clase` para `postgres_gestionado`; la prueba enfocada `test_clase_de_la_base_de_datos_en_tipo_instancia_se_corrige` pasó. Mi repetición con el modelo real sigue **pendiente**; las capturas que siguen son evidencia de la ejecución de Iñaki, no de la mía.
- **Caso E2-06:** pendiente de ejecutar.
- **Capturas:** las cinco evidencias de Iñaki están en `infrapilot/docs/capturas_demo_s11/`; ver atribución y pies de imagen abajo.

## Evidencias de la prueba de Iñaki (17/12/2026)

Las imágenes las proporcionó Iñaki. Su `LEEME.txt` indica usuario `inaki`, modelo `granite4:micro` y que las pruebas son **anteriores a `9d4f410`**; en esas peticiones el modelo ya enviaba la clase de base de datos en el campo correcto. No las presentes como mi repetición posterior al arreglo.

1. E2-07: pregunta de procedimiento, citas de `08_procedimiento_gestion_cambios.md`, **219,0 s**.

   ![E2-07 de Iñaki: respuesta con fuentes](./capturas_demo_s11/1_e207_respuesta_con_fuentes.png)

2. E2-04: petición conforme y solicitud preparada, **755 €/mes**, CAB, **87,5 s**.

   ![E2-04 de Iñaki: validación y coste de 755 euros](./capturas_demo_s11/2_e204_validada_755.png)

3. Tarjeta de decisión de E2-04: recursos, coste, CAB, resumen y plan. El plan visible describe despliegue, no marcha atrás; Iñaki indica que por eso rechazó este primer intento.

   ![E2-04 de Iñaki: tarjeta Aprobar o Rechazar](./capturas_demo_s11/3_e204_recuadro_aprobar_rechazar.png)

4. Resultado de **Rechazar**: la solicitud no se registra.

   ![Iñaki rechaza E2-04 y no se registra](./capturas_demo_s11/4_rechazar_no_se_registra.png)

5. Resultado del segundo intento tras pulsar **Aprobar**: CHG-1002 queda pendiente de aprobación para `inaki`; el cambio no se ha aplicado y aún requiere aprobación del CAB.

   ![Iñaki aprueba y se registra CHG-1002](./capturas_demo_s11/5_aprobar_chg1002.png)

La captura de la tarjeta es del primer intento. No hay evidencia visual del plan de la segunda tarjeta; durante la demo hay que leerlo antes de aprobar y no inferir que era correcto.
