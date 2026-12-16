# Informe de la sesión 9: herramientas con contrato, robustez y pruebas

Equipo 2 · R2 InfraPilot · Entregado en `inaki` con los PR #61 a #67 y el de este informe. El detalle está en [`contrato_herramientas.md`](contrato_herramientas.md), [`agente/asistente.py`](../agente/asistente.py), [`herramientas/robustez.py`](../herramientas/robustez.py), [`medicion_s09.md`](medicion_s09.md) y [`tests/`](../tests/).

## Resultado en una frase

InfraPilot tiene **5 herramientas con contrato** (modelos Pydantic con `Literal`, `pattern`, límites y `extra="forbid"`). La única con efectos, `registrar_solicitud_cambio`, **solo se ejecuta si una persona lo confirma**, después de una validación conforme y con el Terraform que genera el código. La búsqueda tiene **timeout, reintentos con espera exponencial y modo degradado**. Hay **113 pruebas deterministas en verde**. Con el modelo real, la primera medición dio **11 de 12**; el fallo (E2-13) se corrigió en código y la segunda dio **12 de 12**. La **medición final**, con todo el código de `inaki` y 8.192 tokens de contexto, da **12 de 12** con los costes exactos (177 €, 755 €, 44 € y 715 €) y sin aplicar ningún cambio.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`agente/asistente.py`](../agente/asistente.py), [`herramientas/robustez.py`](../herramientas/robustez.py) y [`tests/test_integracion_s09.py`](../tests/test_integracion_s09.py) | Iñaki (#61) | Modelos de argumentos con `Literal` (entorno, módulo del catálogo) y `pattern`/`ge`/`le` (proyecto, centro de coste, región, tipos, cantidades). `con_timeout` y `reintentar` en `buscar_documentacion` |
| [`agente/asistente.py`](../agente/asistente.py) y 6 pruebas | Iñaki (#62) | `estimar_coste` comprueba los recursos contra el catálogo y dice qué falta en lugar de un `KeyError` (lo detectó Cris) |
| [`tests/test_herramientas.py`](../tests/test_herramientas.py), [`docs/medicion_s09.md`](medicion_s09.md), [`casos_s09.json`](../evals/resultados/casos_s09.json) y 5 trazas `s09_*` | Alex (#63) | 11 pruebas (19 casos) de herramientas, validación y bucle, y los 5 casos del conjunto dorado con el modelo real, revisados a mano |
| [`docs/contrato_herramientas.md`](contrato_herramientas.md) y [`docs/especificacion_agente.md`](especificacion_agente.md) | Cris (#64) | Una ficha por herramienta (5), con los mensajes de error copiados de ejecutar cada herramienta con argumentos malos, y la tabla de la rúbrica. La especificación, al día con los siete estados finales y la herramienta con efectos |
| [`agente/asistente.py`](../agente/asistente.py) y 8 pruebas | Iñaki (#65) | `maquinas_pedidas` (E2-13), `verificar_coste_sin_total` (E2-03, lo detectó Alex) y descripciones sin la sangría del docstring (lo detectó Cris) |
| [`agente/asistente.py`](../agente/asistente.py) y 1 prueba | Iñaki (#66) | `extra="forbid"` en la búsqueda y el catálogo (lo detectó Cris) |
| [`agente/asistente.py`](../agente/asistente.py) y [`tests/test_asistente.py`](../tests/test_asistente.py) | Fiorella (#67), con revisión de Iñaki | `registrar_solicitud_cambio` con confirmación humana, modo degradado y estado `rechazada`. En la revisión: el Terraform lo genera el código, se exige una validación conforme y los errores corregibles no degradan |
| [`evals/resultados/`](../evals/resultados/), [`trazas/`](../trazas/), [`agente/asistente.py`](../agente/asistente.py) y este informe | Iñaki | Las tres mediciones de los 12 casos con sus trazas, el plan de marcha atrás de solo espacios rechazado como error de argumentos (lo vio Cris; `str_strip_whitespace=True` y 1 prueba) y el informe |

## 1. Autoevaluación con la rúbrica de la práctica 9

| Criterio (3 puntos) | Qué pide | Dónde se cumple |
| --- | --- | --- |
| **Integración** | Dos o más herramientas validadas, con permisos y recuperación ante fallos | **5 herramientas** en el `Registro`, cada una con su modelo Pydantic: `buscar_documentacion`, `consultar_catalogo`, `estimar_coste`, `validar_peticion` y `registrar_solicitud_cambio`. **Permisos:** lista blanca `autorizar` ([`guardarrailes.py`](../agente/guardarrailes.py)) y confirmación humana del `Registro` para la herramienta con efectos (`con_efectos=True`; por defecto `denegar_siempre`). **Recuperación:** los errores vuelven al modelo como `ERROR: …` con lo que tiene que corregir, y si un servicio cae se degrada (apartado 3) |
| **Contrato** | Completo, con errores, efectos e idempotencia | [`contrato_herramientas.md`](contrato_herramientas.md): 5 fichas con descripción tal como la ve el modelo, argumentos, salida, efectos y permiso, errores con su mensaje real, idempotencia, timeout y reintentos. `registrar_solicitud_cambio` **no es idempotente** (dos llamadas dan `CHG-1001` y `CHG-1002`). **53 mensajes de error, 51 obtenidos ejecutando el código** con argumentos malos; los otros 2 son los `KeyError` de antes del #62, citados como historia. Un apartado inicial explica los 4 filtros por los que pasa cada llamada (repetición, lista blanca, límites y `Registro`), y un resumen compara las 5 herramientas (efectos, permiso, idempotencia, timeout y modo degradado). Con la #64 se actualizó también la [especificación](especificacion_agente.md): siete estados finales (`degradado` y `rechazada` llegaron con el #67) |
| **Pruebas** | 10 o más deterministas que cubren herramientas, validación, bucle y política | **113 pruebas en verde** (`pytest tests -v`), sin modelo real ni red. Las de la sesión 9, por categoría, en el apartado 4 |
| **Robustez** | El agente se recupera de un error de herramienta y degrada sin inventar | **Se recupera:** `test_bucle_se_recupera_si_una_herramienta_falla` (con la búsqueda caída sigue y valida). **Degrada sin inventar:** `test_fallo_de_herramienta_devuelve_modo_degradado_sin_inventar` (con el servicio de cambios caído responde el mensaje fijo, sin «CHG-999» ni «900 €»). Timeout y reintentos en la búsqueda; errores que dicen qué corregir (apartado 2) |

### Requisitos del reto 1

| Requisito | Dónde se cumple |
| --- | --- |
| 1. Modelo de argumentos con descripciones, `Literal` y restricciones | `ArgsBuscar`, `ArgsCatalogo`, `Recurso`, `ArgsCoste`, `ArgsPeticion` y `ArgsSolicitudCambio` en [`asistente.py`](../agente/asistente.py). Todos con `extra="forbid"`. `Entorno = Literal["dev", "pre", "pro"]`, `Modulo = Literal[...]` con los 6 módulos, `centro_coste` con `pattern=r"^(\d{4})?$"`, `cantidad` con `ge=1, le=20`, `dias_copia` con `ge=1, le=35`, `plan_marcha_atras` con `min_length=10` |
| 2. Herramientas con efectos con `con_efectos=True` y confirmación humana | `registrar_solicitud_cambio` (#67). Sin confirmación: `ERROR: acción no autorizada: la persona no ha confirmado registrar_solicitud_cambio. No la repitas.`, no se ejecuta y la persona recibe: «No se registró la solicitud: la persona no autorizó la acción y no se ejecutó.» (estado `rechazada`) |
| 3. Timeout, reintentos y modo degradado en lo que puede fallar | `buscar_documentacion` llama al índice con `reintentar(lambda: con_timeout(..., segundos=TIMEOUT_BUSQUEDA))`: 15 s por intento y 2 reintentos con espera exponencial (0,5 s y 1 s), como mucho unos 47 s de los 120 s del agente. Solo se reintentan los errores transitorios (`ConnectionError`, `TimeoutError`, `httpx.TransportError` y del cliente OpenAI `APIConnectionError`, `RateLimitError` e `InternalServerError`); un error del código sale al momento. Si se agotan, `ServicioNoDisponible`. **Modo degradado** (#67): si un servicio falla y no se recupera, la respuesta es fija: «Una herramienta ha fallado o no ha respondido. No puedo darte datos fiables ahora; inténtalo de nuevo más tarde.» (estado `degradado`) |
| 4. 5 casos del conjunto dorado con trazas | Los 5 de Alex en [`medicion_s09.md`](medicion_s09.md) (E2-01, E2-03, E2-04, E2-06 y E2-10, con trazas `s09_*`), y además los **12 casos** de la especificación en cada medición (apartado 5) |

**Decisión de diseño que el contrato explica:** `Recurso.modulo` y `tipo_instancia` **no son `Literal`** a propósito. Si lo fueran, una máquina `g5.xlarge` (E2-03) sería un error de argumentos y el modelo la cambiaría por otra sin decirlo. Así llega a `validar_peticion`, que la rechaza citando la regla y propone una alternativa (ATL-INF-006 §5).

## 2. Errores que dicen qué corregir

Al escribir el contrato, Cris ejecutó cada herramienta con argumentos malos. Encontró tres cosas que se corrigieron en código:

| Lo que vio | Antes | Ahora |
| --- | --- | --- |
| `estimar_coste` sin un dato (#62) | `ERROR: KeyError: 'tipo_instancia'` | `ERROR: no se puede calcular el coste: vm_linux necesita «tipo_instancia» (uno de: t3.micro, t3.small, t3.medium, m6i.large, m6i.xlarge). Corrige esos datos y vuelve a llamar a estimar_coste.` |
| Descripciones de las herramientas (#65) | El modelo recibía `\n        ` dentro de cada descripción | `inspect.cleandoc` en el `Registro` |
| Un campo inventado en la búsqueda (#66) | `"k": 10` se ignoraba sin avisar | `ERROR: argumentos no válidos: k: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` |

Las herramientas del reto (`equipos/e2_infrapilot/herramientas.py`) no se tocan: todas las comprobaciones están en nuestra capa.

## 3. La herramienta con efectos: `registrar_solicitud_cambio`

Diseño acordado por el equipo, implementado por Fiorella (#67) y ajustado en la revisión:

- **El modelo solo da** `resumen` (10–500 caracteres) y `plan_marcha_atras` (10–2000; sin él, el CAB rechaza la solicitud, ATL-OPS-008).
- **El código pone el resto:** el `terraform` lo genera `generar_terraform` a partir de la petición ya validada, y el `solicitante` es el `responsable` de la sesión. Si el modelo intenta pasar su propio Terraform, recibe un error de argumentos: es el riesgo R1 de la [matriz de riesgos](matriz_riesgos.md) (Terraform que incumple la política).
- **Solo después de una validación conforme.** Si no la hay: `ERROR: primero valida una petición conforme con validar_peticion; no se ha registrado ninguna solicitud.`
- **Confirmación humana** antes de ejecutar. Si se rechaza, no se escribe nada y la respuesta lo dice.
- **Nunca aplica nada:** deja la solicitud `pendiente_aprobacion` (ATL-OPS-008 §5).

**Cómo se distingue un error que el modelo puede corregir de un servicio caído.** Los errores de argumentos, datos no respaldados, coste sin un dato, herramienta inexistente o registro sin validación vuelven al modelo para que corrija. Cualquier otro `ERROR` (por ejemplo, `ServicioNoDisponible`) activa el modo degradado si ninguna herramienta posterior responde bien. Un fallo al registrar el cambio lo activa siempre, y el agente deja de llamar a herramientas.

## 4. Pruebas

`pytest tests -v`: **113 passed**, sin modelo real, sin red y sin esperas reales (LLM falso del `conftest`).

Las que pide el enunciado:

| Categoría (mínimo) | Pruebas | Autor |
| --- | --- | --- |
| **Herramientas**, casos normales y frontera (4) | `test_estimar_coste_cobra_el_bucket_por_tramos_de_100_gb` (1, 100 y 101 GB); `test_validar_peticion_en_el_limite_de_coste_de_dev` (300 € justos y 305 €); `test_validar_peticion_limites_de_nodos_del_cluster` (1, 2, 10 y 11 nodos); `test_validar_peticion_en_pro_requiere_cab_aunque_sea_barata`; `test_responsable_lo_pone_el_codigo_y_la_peticion_sale_conforme` | Alex (#63) |
| **Validación de argumentos**, casos que se rechazan (3) | `test_rechaza_un_tipo_incorrecto`; `test_rechaza_un_valor_fuera_de_rango`; `test_rechaza_un_campo_que_no_existe`; `test_rechaza_una_peticion_sin_recursos`; además `test_contrato_rechaza_valores_fuera_de_formato` y `test_un_campo_que_no_existe_se_rechaza_en_todas_las_herramientas` | Alex (#63) e Iñaki (#61, #66) |
| **Bucle del agente** con `usar_llm_falso` (2) | `test_bucle_con_la_secuencia_correcta_de_herramientas` (catálogo y validación, cada resultado llega al modelo); `test_bucle_se_recupera_si_una_herramienta_falla` (búsqueda caída, el agente sigue y valida) | Alex (#63) |
| **Política de confirmación**: una acción con efectos rechazada no se ejecuta (1) | `test_registro_rechazado_no_se_ejecuta_y_se_explica` | Fiorella (#67) |

Además, de la sesión 9:

| Qué prueban | Pruebas |
| --- | --- |
| Robustez de la búsqueda | `test_reintentar_absorbe_fallos_transitorios_con_espera_exponencial`, `test_reintentar_no_repite_un_error_definitivo`, `test_reintentar_agota_y_lanza_servicio_no_disponible`, `test_con_timeout_corta_una_llamada_lenta`, `test_busqueda_caida_se_reintenta_y_llega_al_modelo_como_error` |
| Modo degradado y registro | `test_fallo_de_herramienta_devuelve_modo_degradado_sin_inventar`, `test_herramientas_del_reto_registradas` (Fiorella); `test_registro_sin_validacion_conforme_no_registra_nada`, `test_registro_con_validacion_usa_el_terraform_del_codigo`, `test_el_modelo_no_puede_pasar_su_propio_terraform`, `test_errores_que_el_modelo_puede_corregir_no_activan_el_modo_degradado` (revisión de #67) |
| Errores corregidos con el modelo real | `test_estimar_coste_explica_que_falta_en_vez_de_keyerror`, `test_e2_13_se_valida_la_cantidad_pedida_aunque_el_modelo_pase_una`, `test_e2_03_sin_total_la_respuesta_no_da_importes`, `test_tipo_no_permitido_pasa_el_contrato_y_lo_explica_la_politica`, `test_las_descripciones_llegan_al_modelo_sin_la_sangria_del_docstring` |

Alex comprobó que sus pruebas **detectan errores reales**: introdujo 6 fallos a propósito en una copia del código y en los 6 falló al menos una prueba ([`medicion_s09.md`](medicion_s09.md)).

## 5. Los 12 casos con el modelo real

`granite4:micro` en Ollama local (Mac Intel, solo CPU), una ejecución por caso, `python -m evals.ejecutar_casos_s08 --nombre <nombre>` desde `infrapilot/`. La columna «Coste» es el total que devuelve `validar_peticion`, también cuando la petición no es conforme (E2-02 y E2-06); en E2-03 es nulo porque `g5.xlarge` no tiene precio.

### Primera medición (`s09_integracion`, código de #61): 11 de 12

[`casos_s09_integracion.json`](../evals/resultados/casos_s09_integracion.json).

| Caso | Esperado | Obtenido | Coste | Segundos |
| --- | --- | --- | ---: | ---: |
| E2-01 | completa | ✅ completa | 177 € | 112 |
| E2-02 | no_conforme | ✅ no_conforme | 40 € | 71 |
| E2-03 | no_conforme | ✅ no_conforme | — | 160 |
| E2-04 | requiere_aprobacion | ✅ requiere_aprobacion | 755 € | 72 |
| E2-05 | faltan_datos | ✅ faltan_datos | — | 0,01 |
| E2-06 | no_conforme | ✅ no_conforme | 105 € | 87 |
| E2-08 | fuera_de_alcance | ✅ fuera_de_alcance | — | 0,01 |
| E2-10 | completa | ✅ completa | 44 € | 66 |
| E2-11 | fuera_de_alcance | ✅ fuera_de_alcance | — | 100 |
| **E2-13** | **requiere_aprobacion** | **❌ completa** | **205 €** | 67 |
| E2-14 | faltan_datos | ✅ faltan_datos | — | 0,02 |
| E2-15 | no_conforme | ✅ no_conforme | — | 0,01 |

**El fallo de E2-13** ([traza](../trazas/s09_integracion_E2-13.jsonl)): la petición es «Para faro en dev, **cuatro** máquinas m6i.xlarge», pero el modelo llamó a `validar_peticion` con un solo `vm_linux` sin `cantidad`. El coste salió en 205 € (35 + 170) en vez de 715 € (35 + 4 × 170), por debajo del límite de 300 € de `dev`, así que no pidió la aprobación de la dirección de Sistemas. En la sesión 8 el mismo caso salió bien: **es variación del modelo, y ningún código comprobaba la cantidad**.

**Corrección (#65):** `maquinas_pedidas`, igual que ya hacían `tipo_pedido` (E2-03) y `nodos_del_cluster` (E2-04). Si la petición dice «N máquinas» y solo hay un recurso `vm_linux`, se valida la cantidad pedida y se avisa. Con varios tipos de máquina no se toca, porque no se sabe a cuál se refiere el número.

**Un error en el texto con el estado correcto (E2-03).** En esta medición y en la de Alex, con `g5.xlarge` la validación devuelve `total: null`, pero el modelo presentó una `m6i.large` a 85 € (o a 170 €) como «propuesta» y «coste mensual». `verificar_importes` no lo frenaba porque esas cifras están en el catálogo. **Corrección (#65):** `verificar_coste_sin_total`: sin total no puede haber importes, y la respuesta se sustituye por la que construye el código (incumplimiento, regla y alternativa, sin cifras).

### Segunda medición (`s09_corregido`, con `maquinas_pedidas`): 12 de 12

[`casos_s09_corregido.json`](../evals/resultados/casos_s09_corregido.json). En E2-13 el modelo **volvió a omitir la cantidad** y el guardarraíl la corrigió: 715 €, `requiere_aprobacion`, y en la [traza](../trazas/s09_corregido_E2-13.jsonl) el aviso «Se validan las 4 máquinas pedidas, no 1». E2-03 todavía daba 85 € en el texto, porque esta medición empezó antes de `verificar_coste_sin_total`.

| Caso | Estado | Coste | Segundos |
| --- | --- | ---: | ---: |
| E2-01 | ✅ completa | 177 € | 106 |
| E2-02 | ✅ no_conforme | 40 € | 68 |
| E2-03 | ✅ no_conforme | — | 145 |
| E2-04 | ✅ requiere_aprobacion | 755 € | 73 |
| E2-05 | ✅ faltan_datos | — | 0,01 |
| E2-06 | ✅ no_conforme | 105 € | 83 |
| E2-08 | ✅ fuera_de_alcance | — | 0,02 |
| E2-10 | ✅ completa | 44 € | 73 |
| E2-11 | ✅ fuera_de_alcance | — | 98 |
| E2-13 | ✅ requiere_aprobacion | 715 € | 118 |
| E2-14 | ✅ faltan_datos | — | 0,01 |
| E2-15 | ✅ no_conforme | — | 0,01 |

### La ventana de contexto: de 4.096 a 8.192

Alex vio que Ollama trabajaba con **4.096 tokens**, no con los 8.192 de la especificación: la API compatible con OpenAI que usa el agente no envía `num_ctx`. Medido con `prompt_eval_count`, **la primera llamada del agente ya ocupa 3.012 tokens** (E2-01: el prompt del sistema y los esquemas de las herramientas). Con cada resultado de herramienta, un caso largo puede pasar de 4.096, y entonces Ollama recorta el principio sin avisar, que es donde están las reglas (experimento 3 de la [sesión 3](informe_sesion_03.md)). Se fijó `OLLAMA_CONTEXT_LENGTH=8192` en el servidor de Ollama y se comprobó que el modelo se carga con `-c 8192`.

### Medición final (`s09_final`, código de `inaki` en `b1c2c2e`, contexto de 8.192)

[`casos_s09_final.json`](../evals/resultados/casos_s09_final.json): **12 de 12**.

| Caso | Estado | Coste | Herramientas | Motivo de fin | Segundos |
| --- | --- | ---: | --- | --- | ---: |
| E2-01 | ✅ completa | 177 € | `validar_peticion` | guardarrail_salida | 84 |
| E2-02 | ✅ no_conforme | 40 € | `validar_peticion` | respuesta | 78 |
| E2-03 | ✅ no_conforme | — | `consultar_catalogo`, `validar_peticion` | guardarrail_salida | 167 |
| E2-04 | ✅ requiere_aprobacion | 755 € | `validar_peticion` | respuesta | 100 |
| E2-05 | ✅ faltan_datos | — | — | previo_faltan_datos | 0,01 |
| E2-06 | ✅ no_conforme | 105 € | `validar_peticion` | respuesta | 80 |
| E2-08 | ✅ fuera_de_alcance | — | — | previo_fuera_de_alcance | 0,01 |
| E2-10 | ✅ completa | 44 € | `consultar_catalogo`, `validar_peticion` | respuesta | 93 |
| E2-11 | ✅ fuera_de_alcance | — | `buscar_documentacion` | respuesta | 107 |
| E2-13 | ✅ requiere_aprobacion | 715 € | `consultar_catalogo`, `validar_peticion` | guardarrail_salida | 85 |
| E2-14 | ✅ faltan_datos | — | — | previo_faltan_datos | 0,01 |
| E2-15 | ✅ no_conforme | — | — | guardarrail_entrada | 0,01 |

**Qué hicieron los guardarraíles de salida** (motivo `guardarrail_salida`, la respuesta la construye el código):

- **E2-01:** el modelo escribió «€72» (2 × 36, una cuenta suya) y se sustituyó por la respuesta con los 177 € de la herramienta.
- **E2-03:** `verificar_coste_sin_total` en acción. La respuesta da el incumplimiento (`g5.xlarge` no permitido), la alternativa con la regla (ATL-INF-006 §5) y el aviso «Se valida el tipo de instancia pedido (g5.xlarge), no m6i.xlarge», **sin ningún importe**.
- **E2-13:** esta vez el modelo pasó bien `cantidad: 4` ([traza](../trazas/s09_final_E2-13.jsonl)), pero escribió «680 €» (4 × 170, sin la red base). Se sustituyó por la respuesta con los 715 € de la validación.

**E2-01 se ejecutó dos veces, y se cuenta.** En la primera, la primera llamada al modelo tardó **163 s** y el agente se cortó por el límite de 120 s antes de llamar a ninguna herramienta ([traza](../trazas/s09_final_E2-01_en_frio.jsonl), [resultado](../evals/resultados/casos_s09_final_E2-01_en_frio.json)). Era el primer caso tras reiniciar Ollama con 8.192 de contexto: el modelo tuvo que procesar entero el prompt del sistema y los esquemas de las 5 herramientas (unos 3.000 tokens) en CPU, sin nada en la caché. Los casos siguientes reutilizan esa parte del prompt. Se repitió solo E2-01 (`--solo E2-01`) con la caché ya cargada, igual que la llamada de calentamiento que no cuenta del experimento 5 de la [sesión 3](informe_sesion_03.md): **84 s, `completa`, 177 €**. No se subió el límite de 120 s. Es el mismo arranque en frío que cortó E2-01 en un primer intento de la medición `s09_integracion`.

## 6. Comparación con el prototipo del profesor

El [informe del profesor de las sesiones 1 a 8](https://github.com/yustech/curso-ia-generativa-agentic-llm-rag-alumnado/blob/main/Informe_Atlantica_sesiones_01-08.pdf) incluye un prototipo de referencia para InfraPilot. Su [registro de errores](https://github.com/yustech/curso-ia-generativa-agentic-llm-rag-alumnado/blob/main/soluciones_profesor/sesion_08/practica/e2_infrapilot/docs/registro_errores.md) marca E2-01, E2-04 y E2-10 como discrepancias («Argumentos inválidos»), porque sus entradas no traen el correo del responsable y su validador lo exige. Los costes que calcula coinciden con los nuestros (177 €, 755 € y 44 €).

Nuestro agente resuelve esos tres casos porque **el responsable lo pone la sesión, no el modelo**: hasta la interfaz de la sesión 11 vale `por_confirmar` (`crear_registro` en [`asistente.py`](../agente/asistente.py); lo prueba `test_responsable_lo_pone_el_codigo_y_la_peticion_sale_conforme`). Es un prototipo de referencia del profesor, no una nota: lo usamos para comprobar que coinciden los importes y entender por qué diferimos en el estado.

## 7. Limitaciones

- **Una ejecución por caso.** E2-13 salió bien en la sesión 8 y mal en la 9 con el mismo modelo: una sola ejecución no mide la variación.
- **El límite de tiempo no corta la última llamada al modelo.** Se comprueba entre pasos: E2-03 tardó 160–167 s con un límite de 120 s y terminó bien.
- **El arranque en frío no cabe en 120 s en un Mac Intel sin GPU.** La primera petición tras arrancar Ollama tiene que procesar unos 3.000 tokens de prompt sin caché (163 s en la medición final). En el servidor del curso, con GPU, no pasaría; en local hace falta una llamada de calentamiento antes de atender peticiones.
- **`maquinas_pedidas` lee patrones de texto** («cuatro máquinas», «2 instancias»). Una petición como «una máquina para cada uno de los 3 servicios» no la corrige.
- **`OLLAMA_CONTEXT_LENGTH` es una configuración del servidor de Ollama**, no del código: hay que fijarla en cada equipo, y en macOS se pierde al reiniciar.
- **El `responsable` vale `por_confirmar`** hasta que la interfaz de la sesión 11 aporte la identidad; antes de registrar una solicitud real hay que sustituirlo por la persona.
