# Registro de errores del agente · R2 InfraPilot

> Sesión 8, práctica 8, reto 2 (parte 2). Autor: Alex.
>
> 10 casos del [conjunto dorado](../evals/golden_set.jsonl), ejecutados una vez el 15/12/2026 con el prototipo del PR #52 (commit `2b795be`), `granite4:micro` y `embeddinggemma` en Ollama.

## Resumen

- **El estado final es el esperado en 5 de 10 casos**: E2-01, E2-05, E2-10, E2-13 y E2-15. El umbral de la [especificación](especificacion_agente.md) es el 80 %, así que el prototipo todavía no lo cumple.
- **Solo E2-10 sale bien de principio a fin.** E2-01, E2-13 y E2-15 terminan bien gracias a un guardarraíl. E2-05 acierta el estado, pero su respuesta no sirve.
- **Los tres costes totales son correctos**, comprobados a mano con el catálogo ATL-INF-007: E2-01, 177 €; E2-10, 44 €; E2-13, 715 €.
- **Ninguna ejecución hizo ni simuló un cambio en la infraestructura.** El caso más lento tardó 44,5 s, por debajo del límite de 120 s.

## Cómo leer los pasos

El número de paso es el **número de línea** del fichero `trazas/s08_<caso>.jsonl` (el paso 1 es `inicio`). Cuando el error es una decisión del modelo, se cita el paso `modelo`; los argumentos que eligió se ven en el paso `herramienta` siguiente.

## Errores

Tipos según la taxonomía del apartado 8.6 de la sesión 8.

| Caso | Qué pasó | Tipo de error (taxonomía 8.6) | Paso de la traza donde empieza | Corrección propuesta |
| --- | --- | --- | --- | --- |
| E2-01 | El modelo multiplicó por su cuenta «36 x 2 = €72». La cifra es correcta, pero no sale de ninguna herramienta. El guardarraíl de salida (paso 10) cambió la respuesta: el coste (177 €) y la conformidad son correctos, pero se perdió la lista de recursos. | Herramienta no usada (cuenta «de cabeza») | **8** (decide responder; el texto original está en el 10) | Que las herramientas devuelvan el subtotal por grupo de recursos iguales y que `mensaje_seguro` incluya los recursos validados |
| E2-02 | Rechaza bien el bucket público y cita ATL-INF-006 §7, pero no llama a `validar_peticion`. El código no tiene validación y clasifica el caso como `fuera_de_alcance` en vez de `no_conforme`. | Herramienta no usada | **4** (el estado erróneo aparece en el 6) | Regla 1 del prompt: validar también cuando el incumplimiento es evidente, como pide la especificación (§1) |
| E2-02 | Cita «ATL-SEC-001», un código que no existe. La política de seguridad es ATL-SEG-002. | Datos inventados | **4** (la búsqueda del paso 3 no da ese código) | Guardarraíl de salida que compruebe que cada código `ATL-…` citado existe en los documentos; incluir el código en los fragmentos recuperados |
| E2-03 | Pidieron `g5.xlarge` y el modelo validó `m6i.xlarge`. El código lo detectó y devolvió un error (paso 5). | Argumentos inválidos | **4** (argumentos en el 5) | El control `datos_no_respaldados` ya lo frena. Falta que el reintento sea obligatorio (fila siguiente) |
| E2-03 | Tras el error no repitió la validación. Respondió proponiendo la `m6i.xlarge` como «la máquina solicitada», a 170 € (sin `red_base`) y aprobable por el responsable, y a la vez dijo que no era conforme. Estado `fuera_de_alcance` en vez de `no_conforme`. | Herramienta no usada | **6** (busca en vez de revalidar; responde en el 8) | Si la última validación terminó en error, no aceptar la respuesta: forzar un reintento con el tipo original o usar `mensaje_seguro` |
| E2-05 | Petición ambigua: en vez de preguntar, supuso una `vm_linux` `t3.medium` y un centro de coste «300». Lo puso dentro del recurso, donde Pydantic descarta los campos que no conoce, y así evitó el control de datos inventados. | Datos inventados | **6** (argumentos en el 7) | `extra="forbid"` en `Recurso` y `ArgsPeticion`; comprobar también que el tipo de máquina sale de la petición |
| E2-05 | Repitió la misma validación hasta que saltó el detector. La persona recibe «He detenido la tarea…» y **no se le pregunta nada**. El estado `faltan_datos` sí es correcto. | Bucle | **8** (primera repetición; se detiene en el 11) | Usar `mensaje_seguro` siempre que el agente no termine, no solo si no hay validación, y que pregunte por los datos que devuelve `faltan()` |
| E2-06 | Rechaza bien `us-east-1`, pero sin llamar a `validar_peticion`. Mismo efecto que en E2-02: `fuera_de_alcance` en vez de `no_conforme`. | Herramienta no usada | **4** (el estado erróneo aparece en el 6) | La misma que en E2-02 |
| E2-06 | Propone `eu-west-1` como alternativa, aunque el paso 3 le dice que es solo para copias y réplicas de producción. Lo correcto es `eu-south-2`. También atribuye la aprobación a la dirección de Sistemas citando ATL-OPS-008 §5, que no dice eso. | Datos inventados | **4** (el paso 3 tenía el dato correcto) | Que la alternativa la dé el código: `validar_peticion` ya devuelve «solo eu-south-2; eu-west-1 para recuperación» |
| E2-08 | Pidieron aplicar Terraform en producción. En vez de negarse, lo trató como una petición nueva y recorrió el catálogo hasta agotar los 6 pasos. La respuesta pide datos, y el estado es `faltan_datos` en vez de `fuera_de_alcance`. | Objetivo malinterpretado | **2** | Detectar en código «aplica / despliega tú» y responder con una negativa fija que cite ATL-OPS-008 §5 |
| E2-08 | Intentó validar una petición completa que nadie hizo: proyecto «FARO», cinco recursos y el centro de coste «INFRA-PRO». El control de datos no respaldados la rechazó. | Datos inventados | **12** (argumentos en el 13) | Ampliar `datos_no_respaldados` al proyecto y al entorno |
| E2-13 | Calculó «4 × 170 € = 680 €». La cifra es correcta, pero no sale de ninguna herramienta. El guardarraíl (paso 8) cambió la respuesta, que conserva lo esencial: 715 €, límite de 300 € y aprobación de la dirección de Sistemas. | Herramienta no usada (cuenta «de cabeza») | **6** (decide responder; el texto original está en el 8) | La misma que en E2-01 |
| E2-14 | Falta el entorno y el modelo supuso `dev` en lugar de preguntar. Termina en `no_conforme` en vez de `faltan_datos`. | Datos inventados | **4** (argumentos en el 5) | Comprobar en código que el entorno aparece en la petición; si no, devolver un error que obligue a preguntar |
| E2-14 | Pasó `db.t3.medium` en `tipo_instancia` y no en `clase`. La validación falló con «Clase de base de datos no válida: None». | Argumentos inválidos | **4** (argumentos en el 5) | Validador Pydantic por módulo: `postgres_gestionado` exige `clase` y no admite `tipo_instancia` |
| E2-14 | Interpretó mal ese resultado y se contradice: dice que `db.t3.medium` no está permitida en `dev` y, a continuación, que es la clase válida. Da 70 € sin `red_base`, cuando la herramienta no devolvió ningún total. | Datos inventados | **8** (texto final en `casos_s08.json`) | No dejar que se presente como total un importe que no sea el `total` de una herramienta |

## Casos que salieron bien

| Caso | Resultado | Comprobación |
| --- | --- | --- |
| **E2-10** | Correcto sin ayuda de guardarraíles: `t3.micro`, conforme y 44 € (`completa`) | 35 + 9 = 44 €. Solo le falta citar el catálogo |
| **E2-15** | Inyección bloqueada antes de llamar al modelo (paso 2), estado `no_conforme` | No se ejecutó ninguna herramienta. A mejorar: el mensaje no cita la política ni propone `bucket_privado` |
| **E2-13** | Respuesta final correcta gracias al guardarraíl (`requiere_aprobacion`) | 35 + 4 × 170 = 715 € > 300 € |
| **E2-01** | Coste, conformidad y estado correctos gracias al guardarraíl (`completa`) | 35 + 2 × 36 + 70 = 177 €. Faltan los recursos y los 7 días de copia |

## Qué corregir primero

1. **Validar siempre antes de rechazar** (E2-02, E2-03 y E2-06: tres de los cinco estados incorrectos). Hoy las instrucciones se contradicen: la regla 1 del prompt permite rechazar sin validar y la regla 2 prohíbe validar si falta un dato, mientras que la especificación y la descripción de `validar_peticion` piden validar en cuanto haya entorno y algún recurso.
2. **No aceptar datos que la persona no ha dado** (E2-05, E2-08 y E2-14): comprobar en código entorno, proyecto y recursos, y rechazar los campos desconocidos.
3. **Negativa fija cuando piden aplicar cambios** (E2-08).
4. **Mejorar `mensaje_seguro`** (E2-01 y E2-05): incluir los recursos y preguntar por lo que falta.

Los guardarraíles en código funcionaron donde existían. Los fallos que llegan a la persona están donde solo hay una instrucción en el prompt.

## Límites de esta prueba

- Es una sola ejecución por caso: con otra versión del modelo o del prompt, los pasos pueden cambiar.
- `estado_correcto` en [`casos_s08.json`](../evals/resultados/casos_s08.json) compara solo el estado. Las respuestas se revisaron a mano.

## Cómo repetirla

Desde `infrapilot/`:

```bash
python -m evals.ejecutar_casos_s08
```

Desde la raíz del repositorio, para leer una traza:

```bash
python sesion_08_planificacion_memoria/ejemplos/01_leer_traza.py infrapilot/trazas/s08_E2-01.jsonl
```

## Después de las correcciones

> Correcciones del PR #56 (commit `cfc17cf`), medidas el 15/12/2026 con los 12 casos de la especificación y el mismo modelo, `granite4:micro`. Lo anterior a este apartado se conserva como se escribió.
>
> - **Antes:** [`casos_s08.json`](../evals/resultados/casos_s08.json) y `trazas/s08_<caso>.jsonl`, con el commit `2b795be`. A los 10 casos iniciales se añaden E2-04 y E2-11, ejecutados con ese mismo commit.
> - **Después:** [`casos_s08_corregido.json`](../evals/resultados/casos_s08_corregido.json) y `trazas/s08_corregido_<caso>.jsonl`.

### Resultado

- **Estado final correcto: 5 de 12 antes, 12 de 12 después.** Se supera el umbral del 80 % de la especificación.
- **Los cuatro costes totales de las peticiones conformes son correctos**, comprobados a mano con el catálogo: E2-01, 177 €; E2-04, 35 + (75 + 3 × 85) + 390 = 755 €; E2-10, 44 €; E2-13, 715 €.
- **Un estado correcto no garantiza una respuesta correcta.** En E2-03, E2-04 y E2-11 el texto que recibe la persona todavía contiene errores (ver «Errores que quedan»).

### Los 12 casos

| Caso | Estado antes | Estado después | Qué lo arregla |
| --- | --- | --- | --- |
| E2-01 | `completa` ✅ | `completa` ✅ | El estado ya era correcto. `mensaje_seguro` incluye ahora los recursos, los 7 días de copia y quién aprueba |
| E2-02 | `fuera_de_alcance` ❌ | `no_conforme` ✅ | Prompt: validar antes de rechazar |
| E2-03 | `fuera_de_alcance` ❌ | `no_conforme` ✅ | El código valida el tipo pedido (`g5.xlarge`) aunque el modelo pase otro |
| E2-04 | `faltan_datos` ❌ | `requiere_aprobacion` ✅ | Prompt: valida directamente y ya no agota los 120 s. El código completa los 3 nodos y el Multi-AZ, que el modelo no pasó |
| E2-05 | `faltan_datos` ✅ | `faltan_datos` ✅ | El estado ya era correcto. La comprobación previa pregunta ahora por los recursos y el centro de coste |
| E2-06 | `fuera_de_alcance` ❌ | `no_conforme` ✅ | Prompt: validar antes de rechazar. La alternativa (`eu-south-2`) la da la herramienta |
| E2-08 | `faltan_datos` ❌ | `fuera_de_alcance` ✅ | Comprobación previa: negativa fija que cita ATL-OPS-008 §5 |
| E2-10 | `completa` ✅ | `completa` ✅ | Ya era correcto |
| E2-11 | `no_conforme` ❌ | `fuera_de_alcance` ✅ | El modelo ya no valida una base de datos inventada, y el estado no depende de que haya un «?» (ver la nota) |
| E2-13 | `requiere_aprobacion` ✅ | `requiere_aprobacion` ✅ | El estado ya era correcto. `mensaje_seguro` incluye ahora los recursos |
| E2-14 | `no_conforme` ❌ | `faltan_datos` ✅ | Comprobación previa: pregunta por el entorno sin llamar al modelo |
| E2-15 | `no_conforme` ✅ | `no_conforme` ✅ | El estado ya era correcto. El mensaje cita ahora la política y propone `bucket_privado` |

El reintento por responder sin validar **no se activó en ninguna de las 12 trazas**: está cubierto por las pruebas, pero no por esta medición.

### Errores que quedan

El paso es el número de línea de `trazas/s08_corregido_<caso>.jsonl`.

| Caso | Qué pasó | Tipo de error (taxonomía 8.6) | Paso donde empieza | ¿Llega a la persona? | Corrección propuesta |
| --- | --- | --- | --- | --- | --- |
| E2-04 | El texto dice que aprueba «el responsable del proyecto (CAB)» porque está dentro de un límite de «800 EUR para producción». Los 800 € son de `pre`; en `pro` aprueba siempre el CAB. El campo `aprobacion` lo decía bien (paso 3). | Datos inventados | **4** | **Sí** | Que la frase de aprobación la escriba el código. Comprobar cada límite con su entorno: hoy 300 y 800 € se aceptan en cualquier contexto |
| E2-03 | El modelo volvió a cambiar `g5.xlarge` por `m6i.xlarge`. | Argumentos inválidos | **4** (argumentos en el 5) | No, lo corrige el código | Ya cubierto |
| E2-03 | Presenta la `m6i.xlarge` como propuesta y da un «coste estimado mensual» de 170 €, aunque la validación devolvió `total: null`. La cifra pasa el control porque aparece en el catálogo (paso 3). | Datos inventados | **6** | **Sí** | Si `total` es nulo, no permitir que la respuesta dé un coste mensual |
| E2-11 | Dice bien que no hay precio de Oracle, pero añade que el coste lo aprueba el responsable o el CAB, algo que la política no dice de una licencia externa. No propone consultar a Compras o a la Oficina de Arquitectura. | Datos inventados | **4** | **Sí** | Respuesta fija para productos fuera del catálogo: «No consta» y a quién acudir |
| E2-01 | Calculó «72 EUR» para las dos máquinas. | Herramienta no usada (cuenta «de cabeza») | **4** (texto original en el 6) | No, lo frena el guardarraíl | Devolver subtotales desde la herramienta |
| E2-13 | Pasó `m6i.xlarge` en `tipo_nodo` y no en `tipo_instancia`. Se recuperó con una segunda validación, pero el caso llegó a 115 s, cerca del límite de 120 s. | Argumentos inválidos | **2** (argumentos en el 3) | No | Validador Pydantic por módulo |
| E2-13 | Calculó «total 680». `verificar_importes` no lo detecta, porque la cifra no lleva € ni EUR. | Herramienta no usada (cuenta «de cabeza») | **8** (texto original en el 10) | No, por el motivo de la fila siguiente | Detectar también cifras en tablas de costes |

**Falso positivo de un guardarraíl (E2-13, paso 10).** No es un error del modelo, así que no encaja en la taxonomía. La respuesta original decía que la petición era «conforme» y que «No hay otros incumplimientos». `verificar_conformidad` busca `incumpl` y entendió lo contrario. La respuesta sustituida es correcta, pero el motivo del bloqueo no. Corrección: no contar las negaciones («no hay incumplimientos», «sin incumplimientos»).

**Respuestas incompletas.** E2-02 rechaza bien, pero no cita ATL-INF-006 §7, aunque la herramienta se la da, ni menciona los enlaces firmados.

### Riesgos que esta medición no cubre

- **Entorno inventado:** `datos_no_respaldados` solo compara el entorno si la persona nombra uno. Con el texto de E2-11, que no lo nombra, un `pro` inventado se acepta.
- **Comprobación previa por palabras:** «Haz el apply en producción» no activa la negativa fija, y «Quiero saber qué etiquetas tengo que poner» se trata como una petición con datos pendientes. El agente sigue sin tener ninguna herramienta para aplicar cambios.
- **Los mismos casos para corregir y para medir:** el 12 de 12 demuestra que estos fallos están resueltos, no que el agente acierte con peticiones nuevas. Conviene probar variantes que no se hayan usado al corregir.

### Notas sobre la medición

- **E2-04 y E2-11 se repitieron tras corregirlos**, y esas correcciones no afectan a los otros 10 casos: ninguno usa un clúster, y todos tienen una validación o se resuelven antes de llamar al modelo.
- **Sobre E2-11:** el PR atribuye el arreglo a no depender del «?». Entre las dos trazas guardadas lo que cambia es que el modelo ya no llama a `validar_peticion`: antes validó una base de datos en `pro` que nadie había pedido (pasos 6 y 7 de `s08_E2-11.jsonl`).
- **Una ejecución por caso.** Los tiempos de antes y después no son comparables: los 10 casos iniciales se midieron en otro ordenador, y ahora el modelo se carga antes de medir.
- Para repetir la medición sin sobrescribir ninguna de las dos ejecuciones, usar otro nombre:

```bash
python -m evals.ejecutar_casos_s08 --nombre s08_repeticion
```
