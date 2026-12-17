# Contrato de herramientas · R2 InfraPilot

> Sesión 9 (Práctica 9, reto 2.1). Una ficha por cada herramienta que registra el agente: las tres del reto (`validar_peticion`, `estimar_coste` y `registrar_solicitud_cambio`, apartados 2 a 4) y las dos auxiliares de lectura (`buscar_documentacion` y `consultar_catalogo`, apartados 5 y 6). La descripción y los argumentos son **lo que ve el modelo**.
>
> **De dónde sale cada dato.** Todo lo de este documento sale del código de `origin/inaki` (commit `b1c2c2e`). Incluye:
>
> - del PR #61, los modelos Pydantic con tipos cerrados y patrones, y la robustez de la búsqueda;
> - del PR #62, la comprobación contra el catálogo de `estimar_coste`;
> - del PR #63, las pruebas de Alex;
> - del PR #65, las descripciones sin sangría, la cantidad de máquinas pedida y la respuesta sin importes cuando no hay total;
> - del PR #66, `extra="forbid"` en los argumentos de `buscar_documentacion` y `consultar_catalogo`;
> - del PR #67 (Fio), `registrar_solicitud_cambio` registrada con confirmación humana, y los estados `degradado` y `rechazada`.
>
> Los ficheros de los que sale:
>
> - `equipos/e2_infrapilot/herramientas.py`: los sistemas del cliente;
> - `infrapilot/agente/asistente.py`: cómo las registra y envuelve el agente;
> - `infrapilot/herramientas/registro.py`: la validación, la confirmación y los mensajes de error;
> - `infrapilot/agente/guardarrailes.py`: la lista blanca y los límites.
>
> **Cómo se ha comprobado.** Los esquemas son la salida de `crear_registro().esquemas()`. Los mensajes de error se obtuvieron ejecutando cada herramienta con argumentos malos a través del registro real del agente, con el LLM falso (`comun.llm.usar_llm_falso`), y se copian tal cual. Los fallos de servicio y el timeout de `buscar_documentacion` se probaron con sus valores reales (15 s y 2 reintentos). Los tests de `infrapilot/tests` pasan: 112 de 112.
>
> **Pendiente.** Lo que todavía no está en el código se marca como «**Pendiente**», con quién lo hace (resumen en el apartado 8).

## 1. Cómo ve y usa el modelo las herramientas

Cada llamada del modelo pasa por cuatro filtros en orden. Si uno falla, la herramienta **no se ejecuta** y el modelo recibe un texto que empieza por `ERROR:`:

| Orden | Filtro | Dónde | Mensaje si falla |
| ---: | --- | --- | --- |
| 1 | Repetición: una llamada idéntica (mismo nombre y argumentos) se permite 2 veces; la 3.ª corta el bucle | `comun/agente.py` (`max_repeticiones=2`) | Fin del agente con motivo `bucle` y respuesta del código (`mensaje_seguro`) |
| 2 | Lista blanca (`autorizar`) | `agente/guardarrailes.py` | `ERROR: acción no autorizada (Herramienta no permitida: <nombre>)` |
| 3 | Límites del `Vigilante`, comprobados antes de cada llamada: 120 s y 8 llamadas a herramientas | `agente/asistente.py` + `LIMITES` | Fin del agente con motivo `limite_tiempo` o `limite_herramientas` (los nombres que devuelve `Limites.comprobar`), y respuesta del código |
| 4 | `Registro.ejecutar`: existe → JSON válido → modelo Pydantic → **confirmación humana si tiene efectos** → ejecución | `herramientas/registro.py` | Ver «Errores» en cada ficha |

- **Pruebas del bucle del agente** (PR #63): secuencia correcta de herramientas, `tests/test_herramientas.py::test_bucle_con_la_secuencia_correcta_de_herramientas`; recuperación cuando una herramienta falla, `tests/test_herramientas.py::test_bucle_se_recupera_si_una_herramienta_falla`.
- **Pruebas de los filtros:** lista blanca, `tests/test_asistente.py::test_lista_blanca_impide_herramientas_no_permitidas`; límite de tiempo, `tests/test_asistente.py::test_limite_de_tiempo_corta_el_agente`; valores y motivos de los límites, `tests/test_guardarrailes.py::test_limites_respetan_valores_y_motivos_de_parada`; herramienta inexistente, `tests/test_asistente.py::test_herramienta_inexistente`.
- **Descripciones sin sangría** (#65): `tests/test_integracion_s09.py::test_las_descripciones_llegan_al_modelo_sin_la_sangria_del_docstring`.
- **Errores como texto, nunca como excepción.** Cualquier excepción de la función llega al modelo como `ERROR: <TipoDeExcepción>: <mensaje>`, y el agente sigue funcionando.
- **Resultado.** Los diccionarios se devuelven como JSON (`json.dumps(..., ensure_ascii=False)`).
- **Confirmación por defecto.** El confirmador por defecto es `denegar_siempre`: sin una persona que confirme, nada con efectos se ejecuta.

## 2. Herramienta: `validar_peticion`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Ver el bloque de debajo de la tabla. |
| Sistema del cliente | `equipos/e2_infrapilot/herramientas.py::validar_peticion` (validador de la política ATL-INF-006), envuelto por `validar_peticion` dentro de `crear_registro()` en `agente/asistente.py` |
| Efectos | **Ninguno** en sistemas del cliente (solo lectura). Dentro del agente actualiza el `EstadoPeticion` de la conversación: `validacion`, `peticion`, `conforme`, `coste_total` y `errores_validacion` |
| Nivel de permiso | **Lectura**. Está en la lista blanca y no pide confirmación (`con_efectos=False`) |
| Idempotente | **Sí.** Es determinista: los mismos argumentos dan el mismo resultado, y el estado queda igual porque cada llamada **sobrescribe** la validación anterior. Una llamada idéntica solo se permite 2 veces; la 3.ª corta el agente (filtro 1) |
| Timeout y reintentos | **Sin timeout ni reintentos propios, por decisión de diseño.** Es una función local y determinista, sin red. `herramientas/robustez.py` (timeout y reintentos con espera exponencial) se aplica solo a `buscar_documentacion`, que depende de Ollama, porque las herramientas del catálogo y de la política «no se reintentan, porque repetirlas da el mismo resultado». Le aplican los límites globales: 120 s y 8 llamadas (filtro 3). **Reintento por parte del modelo:** si recibe `ERROR`, la regla 4 del prompt le pide corregir y volver a llamar. Además, si el agente responde sin haber validado, el código le da **un único** reintento (`REINTENTO`, motivo `respuesta_sin_validar`) |
| Modo degradado | **Si la herramienta falla** (error de servicio, no de argumentos) y ninguna herramienta posterior responde bien, la persona recibe el mensaje fijo `MENSAJE_DEGRADADO` (estado `degradado`, **hecho #67**). **Si se agotan los límites o el agente repite llamadas**, el código no deja que el modelo dé coste ni conformidad y responde con `mensaje_seguro`. Ver «Errores», fila «Servicio no disponible» |

Descripción tal como la ve el modelo. Es el docstring limpiado con `inspect.cleandoc` en el `Registro` (**hecho, #65**): conserva los saltos de línea, pero ya no la sangría (`\n        `) que veía antes el modelo. Vale para las cinco fichas, y todas están regeneradas con `crear_registro().esquemas()`:

```text
Valida una petición completa contra la política ATL-INF-006 (regiones, etiquetas, recursos públicos,
tipos permitidos, base de datos) y devuelve conformidad, incumplimientos, avisos (incluido el límite de
coste), coste total y si requiere CAB. Llámala cuando sepas el entorno y algún recurso concreto, aunque falte
el centro de coste: así se detectan antes los incumplimientos.
```

**Lo que hace el envoltorio en código antes y después de llamar al sistema del cliente.** El modelo no lo decide:

1. `nodos_del_cluster`: si la petición dice «N nodos» y el modelo no los pasa, los pone el código.
2. `tipo_pedido`: si la persona pidió un tipo de instancia y el modelo pasa otro, se valida el pedido y se añade un aviso.
3. `maquinas_pedidas` (#65, E2-13): si la persona pide «N máquinas» y el modelo pasa otra cantidad, se valida la cantidad pedida y se añade un aviso. Solo si hay un único recurso `vm_linux`. Comprobado: con «cuatro máquinas m6i.xlarge» y el modelo pasando una, sale `"total": 715` y `"avisos": ["Se validan las 4 máquinas pedidas, no 1"]`.
4. `datos_no_respaldados`: el proyecto, el entorno, el centro de coste y los tipos tienen que salir del texto de la persona. Si no, devuelve `ERROR` sin validar.
5. `completar_base_de_datos`: clase, Multi-AZ y días de copia de `postgres_gestionado` según el entorno (ATL-INF-006 §6).
6. Añade `red_base` salvo que `red_existente=true`. La etiqueta `responsable` la pone la sesión (por ahora `por_confirmar`), nunca el modelo.
7. Añade a la salida `alternativas` y `aprobacion`, calculadas en código.

### Argumentos

Modelo `ArgsPeticion` (`extra="forbid"`). Cada recurso es un `Recurso` (también `extra="forbid"`).

**Criterio de tipos (comentario del código).** Se usa `Literal` donde un valor fuera de la lista no tiene sentido: el entorno. El módulo, el tipo de instancia, la clase y la región de una petición se dejan **abiertos a propósito**, solo con un patrón de formato: «si Pydantic rechazara "g5.xlarge" o "us-east-1", el modelo los cambiaría por otros sin decírselo a la persona (E2-03)». Esos valores los tiene que ver la política, que explica el incumplimiento con su alternativa. Resultado: un valor **mal formado** es un `ERROR: argumentos no válidos`, y un valor **bien formado pero no permitido** es un incumplimiento de la política (ver «Errores»).

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `proyecto` | `str` | Sí | `min_length=2`, `max_length=40`, `pattern=^[A-Za-z][A-Za-z0-9_-]+$` (una palabra) | Proyecto, una palabra: por ejemplo faro, brujula o puerto |
| `entorno` | `Literal["dev", "pre", "pro"]` | Sí | Valores cerrados (`enum` en el esquema) | dev, pre o pro (preproducción es pre; producción es pro) |
| `centro_coste` | `str` | No (`""`) | `pattern=^(\d{4})?$` (4 cifras o vacío). Además, `datos_no_respaldados` exige que aparezca en la petición | Centro de coste de 4 cifras tal como lo dice la persona; vacío si no lo dice |
| `region` | `str` | No (`"eu-south-2"`) | `pattern=^[a-z]{2}-[a-z]+-\d$` (formato de región). Abierta a propósito: si está permitida lo decide la política | Región pedida tal cual (por ejemplo eu-south-2 o us-east-1); por defecto eu-south-2 |
| `red_existente` | `bool` | No (`false`) | | true solo si la persona dice que la red del proyecto ya existe |
| `recursos` | `list[Recurso]` | Sí | `min_length=1` | (sin descripción) |

Campos de cada `Recurso`:

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `modulo` | `str` | Sí | Abierto **a propósito** (criterio de arriba): fuera del catálogo lo rechaza la política con su alternativa. En `consultar_catalogo` sí es `Literal` con los 6 módulos | Módulo del catálogo: red_base, vm_linux, postgres_gestionado, bucket_privado, balanceador o cluster_k8s |
| `cantidad` | `int` | No (1) | `ge=1`, `le=20` | Cuántos recursos iguales. Los nodos de un clúster van en «nodos», no aquí: un clúster de 3 nodos es cantidad 1 y nodos 3 |
| `tipo_instancia` | `str \| None` | No | `pattern=^[A-Za-z0-9]+\.[A-Za-z0-9]+$` (`FORMATO_TIPO`). Abierto a propósito: hay que pasar el tipo pedido aunque no esté permitido, para que la política lo rechace (E2-03) | Solo vm_linux: t3.micro, t3.small, t3.medium, m6i.large o m6i.xlarge (o el que pida la persona) |
| `clase` | `str \| None` | No | `pattern=^db\.[A-Za-z0-9]+\.[A-Za-z0-9]+$`. Si falta, la pone `completar_base_de_datos` | Solo postgres_gestionado: db.t3.medium (dev y pre) o db.m6i.large (pro) |
| `multi_az` | `bool \| None` | No | | Solo postgres_gestionado: obligatorio true en pro |
| `dias_copia` | `int \| None` | No | `ge=1`, `le=35` | Solo postgres_gestionado: 7 en dev y pre; 30 en pro |
| `nodos` | `int \| None` | No | `ge=1`, `le=20` (la política exige de 2 a 10) | Solo cluster_k8s: entre 2 y 10 |
| `tipo_nodo` | `str \| None` | No | `pattern=^[A-Za-z0-9]+\.[A-Za-z0-9]+$` (`FORMATO_TIPO`) | Solo cluster_k8s: m6i.large o m6i.xlarge |
| `gb` | `int \| None` | No | `ge=1` | Solo bucket_privado: tamaño en GB |
| `publico` | `bool \| None` | No | | true si la persona pide acceso público |

```python
# infrapilot/agente/asistente.py (copiado del código, commit b1c2c2e)
Entorno = Literal["dev", "pre", "pro"]
FORMATO_TIPO = r"^[A-Za-z0-9]+\.[A-Za-z0-9]+$"  # t3.medium, m6i.xlarge, g5.xlarge…


class Recurso(BaseModel):
    model_config = ConfigDict(extra="forbid")  # E2-05: un campo desconocido ya no se descarta en silencio

    modulo: str = Field(description="Módulo del catálogo: red_base, vm_linux, postgres_gestionado, bucket_privado, "
                                    "balanceador o cluster_k8s")
    cantidad: int = Field(default=1, ge=1, le=20, description="Cuántos recursos iguales. Los nodos de un clúster van en "
                                                                 "«nodos», no aquí: un clúster de 3 nodos es cantidad 1 y nodos 3")
    tipo_instancia: str | None = Field(default=None, pattern=FORMATO_TIPO, description="Solo vm_linux: t3.micro, t3.small, t3.medium, "
                                                                 "m6i.large o m6i.xlarge (o el que pida la persona)")
    clase: str | None = Field(default=None, pattern=r"^db\.[A-Za-z0-9]+\.[A-Za-z0-9]+$", description="Solo postgres_gestionado: db.t3.medium (dev y pre) o db.m6i.large (pro)")
    multi_az: bool | None = Field(default=None, description="Solo postgres_gestionado: obligatorio true en pro")
    dias_copia: int | None = Field(default=None, ge=1, le=35, description="Solo postgres_gestionado: 7 en dev y pre; 30 en pro")
    nodos: int | None = Field(default=None, ge=1, le=20, description="Solo cluster_k8s: entre 2 y 10")
    tipo_nodo: str | None = Field(default=None, pattern=FORMATO_TIPO, description="Solo cluster_k8s: m6i.large o m6i.xlarge")
    gb: int | None = Field(default=None, ge=1, description="Solo bucket_privado: tamaño en GB")
    publico: bool | None = Field(default=None, description="true si la persona pide acceso público")


class ArgsPeticion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    proyecto: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z][A-Za-z0-9_-]+$",
                          description="Proyecto, una palabra: por ejemplo faro, brujula o puerto")
    entorno: Entorno = Field(description="dev, pre o pro (preproducción es pre; producción es pro)")
    centro_coste: str = Field(default="", pattern=r"^(\d{4})?$",
                              description="Centro de coste de 4 cifras tal como lo dice la persona; vacío si no lo dice")
    region: str = Field(default="eu-south-2", pattern=r"^[a-z]{2}-[a-z]+-\d$",
                        description="Región pedida tal cual (por ejemplo eu-south-2 o us-east-1); por defecto eu-south-2")
    red_existente: bool = Field(default=False, description="true solo si la persona dice que la red del proyecto ya existe")
    recursos: list[Recurso] = Field(min_length=1)
```

### Salida

JSON con `conforme`, `incumplimientos`, `avisos`, `coste` (`total`, `detalle`, `moneda`), `requiere_cab`, `alternativas` y `aprobacion`. Ejemplo real con `{"proyecto": "faro", "entorno": "pre", "centro_coste": "4120", "recursos": [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"}]}`:

```json
{"conforme": true, "incumplimientos": [], "avisos": [], "coste": {"total": 107, "detalle": [{"modulo": "red_base", "coste": 35}, {"modulo": "vm_linux", "coste": 36}, {"modulo": "vm_linux", "coste": 36}], "moneda": "EUR/mes"}, "requiere_cab": false, "alternativas": [], "aprobacion": "el responsable del proyecto, porque está dentro del límite de coste del entorno"}
```

Casos frontera ejecutados:

- **Sin centro de coste:** `"conforme": false, "incumplimientos": ["Faltan etiquetas obligatorias: centro_coste"]`, `"aprobacion": "nadie todavía: primero hay que corregir los incumplimientos"`. El coste (107) sí se calcula.
- **dev por encima de 300 €** (2 × m6i.xlarge): `"conforme": true`, `"avisos": ["El coste (375 €) supera el límite de 300 € de dev: requiere aprobación de la dirección de Sistemas"]`, `"aprobacion": "la dirección de Sistemas, porque supera el límite de coste del entorno"`.

**Un incumplimiento de la política no es un error.** La herramienta funciona y devuelve `conforme: false` con el motivo y la alternativa. El modelo tiene que explicarlo, no corregir los datos de la persona.

### Errores

Todos los mensajes son salidas reales de `crear_registro().ejecutar("validar_peticion", ...)`.

| Situación | Argumentos de prueba | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- | --- |
| JSON inválido | `{proyecto: faro` | `ERROR: los argumentos no son un JSON válido` | Reenviar con JSON válido |
| Falta un obligatorio | sin `recursos` | `ERROR: argumentos no válidos: recursos: Field required. Corrígelos y vuelve a intentarlo.` | Corregir y reintentar |
| Lista vacía | `"recursos": []` | `ERROR: argumentos no válidos: recursos: List should have at least 1 item after validation, not 0. Corrígelos y vuelve a intentarlo.` | Corregir o preguntar qué recursos necesita |
| Fuera de rango | `"proyecto": "x"` | `ERROR: argumentos no válidos: proyecto: String should have at least 2 characters. Corrígelos y vuelve a intentarlo.` | Corregir y reintentar |
| Fuera de rango | `"cantidad": 0` | `ERROR: argumentos no válidos: recursos.0.cantidad: Input should be greater than or equal to 1. Corrígelos y vuelve a intentarlo.` | Corregir y reintentar |
| Tipo malo | `"cantidad": "dos"` | `ERROR: argumentos no válidos: recursos.0.cantidad: Input should be a valid integer, unable to parse string as an integer. Corrígelos y vuelve a intentarlo.` | Corregir y reintentar |
| Campo que no existe | `"prioridad": "alta"` | `ERROR: argumentos no válidos: prioridad: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` | Quitar el campo |
| Campo que no existe en un recurso | `"disco": 50` | `ERROR: argumentos no válidos: recursos.0.disco: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` | Quitar el campo |
| Dato no respaldado por la petición | centro `4120` con la petición «Entorno pre para faro con dos t3.medium.» | `ERROR: datos no respaldados por la petición: el centro de coste 4120 no aparece en la petición. No vuelvas a llamar a validar_peticion con un centro inventado: llámala con centro_coste vacío. Corrígelo y vuelve a llamar a validar_peticion.` | Volver a llamar sin el dato inventado |
| Valor fuera de la lista (`Literal`) | `"entorno": "produccion"` | `ERROR: argumentos no válidos: entorno: Input should be 'dev', 'pre' or 'pro'. Corrígelos y vuelve a intentarlo.` | Usar `pro` (la regla de la descripción: «producción es pro») |
| Formato malo (`pattern`) | `"centro_coste": "41A0"` | `ERROR: argumentos no válidos: centro_coste: String should match pattern '^(\d{4})?$'. Corrígelos y vuelve a intentarlo.` | No inventar uno: llamar con `centro_coste` vacío y preguntarlo a la persona |
| Formato malo (`pattern`) | `"proyecto": "faro web"` | `ERROR: argumentos no válidos: proyecto: String should match pattern '^[A-Za-z][A-Za-z0-9_-]+$'. Corrígelos y vuelve a intentarlo.` | Usar el nombre del proyecto en una palabra |
| Formato malo (`pattern`) | `"region": "España"` | `ERROR: argumentos no válidos: region: String should match pattern '^[a-z]{2}-[a-z]+-\d$'. Corrígelos y vuelve a intentarlo.` | Pasar el código de región (`eu-south-2`) |
| Formato malo (`pattern`) | `vm_linux` con `"tipo_instancia": "grande"` | `ERROR: argumentos no válidos: recursos.0.tipo_instancia: String should match pattern '^[A-Za-z0-9]+\.[A-Za-z0-9]+$'. Corrígelos y vuelve a intentarlo.` | Preguntar el tamaño. No elegir uno por la persona |
| Formato malo (`pattern`) | `postgres_gestionado` con `"clase": "t3.medium"` | `ERROR: argumentos no válidos: recursos.0.clase: String should match pattern '^db\.[A-Za-z0-9]+\.[A-Za-z0-9]+$'. Corrígelos y vuelve a intentarlo.` | Corregir (`db.t3.medium`) u omitirla para que la ponga el código |
| Recurso no encontrado (módulo fuera del catálogo) | `"modulo": "gpu_cluster"` | No es `ERROR`: `"incumplimientos": ["Módulo fuera del catálogo aprobado: gpu_cluster"]`, `"alternativas": ["elige un módulo del catálogo aprobado (ATL-INF-007)"]` | Explicar el incumplimiento y la alternativa |
| Bien formado pero no permitido por la política | `"region": "us-east-1"` | No es `ERROR` (abierta a propósito): `"incumplimientos": ["Región no permitida: us-east-1 (solo eu-south-2; eu-west-1 para recuperación)"]`, `"alternativas": ["usa eu-south-2 (España), la región principal; eu-west-1 es solo para copias y réplicas de producción (ATL-INF-006 §2)"]` | Explicar el incumplimiento y la alternativa |
| Bien formado pero no permitido por la política | `vm_linux` con `"tipo_instancia": "g5.xlarge"` | No es `ERROR` (abierto a propósito, E2-03): `"incumplimientos": ["Tipo de instancia no permitido: g5.xlarge (requiere aprobación de Arquitectura)"]`, `"coste": {"total": null, "detalle": [], "error": "'g5.xlarge'"}`, `"alternativas": ["usa un tipo permitido (t3.micro, t3.small, t3.medium, m6i.large o m6i.xlarge) o pide la aprobación de la Oficina de Arquitectura (ATL-INF-006 §5)"]` | Explicar el incumplimiento y la alternativa. **No dar coste:** el total es `null` porque el tipo no tiene precio en el catálogo. **Hecho (#65):** si `validar_peticion` no da total, `verificar_coste_sin_total` sustituye cualquier respuesta con importes por `mensaje_seguro`. Comprobado con el LLM falso: el modelo consultó el catálogo, validó la `g5.xlarge` y respondió «Te propongo una m6i.large: coste mensual 85 €». `verificar_importes` no vio nada (el 85 sale del catálogo), pero `verificar_coste_sin_total` devolvió «da un importe, pero validar_peticion no ha podido calcular el coste de lo pedido», y la persona recibió `mensaje_seguro` sin ningún importe (motivo `guardarrail_salida`, estado `no_conforme`) |
| Servicio no disponible | `sistema.validar_peticion` sustituido por una función que lanza `ConnectionError` (prueba con `responder()` completo y LLM falso) | Herramienta: `ERROR: ConnectionError: el validador de la política no responde`. La persona recibe `MENSAJE_DEGRADADO`: «Una herramienta ha fallado o no ha respondido. No puedo darte datos fiables ahora; inténtalo de nuevo más tarde.» (motivo `modo_degradado`, estado final `degradado`, coste `null`). **Hecho (#67):** antes terminaba en `faltan_datos` y volvía a pedir datos que la persona ya había dado | Nada: responde el código, **sin coste ni conformidad** |
| Acción no autorizada | No aplica: es de lectura y está en la lista blanca | | |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Caso normal (E2-01: añade `red_base`, 177 €) | `tests/test_asistente.py::test_validar_peticion_anade_red_base_y_calcula_en_codigo` |
| Caso frontera (`red_existente`: 142 €) | `tests/test_asistente.py::test_validar_peticion_respeta_red_existente` |
| Alternativas y quién aprueba, calculadas en código | `tests/test_asistente.py::test_validar_peticion_devuelve_alternativas_y_quien_aprueba` |
| Tipo cambiado por el modelo → se valida el pedido | `tests/test_asistente.py::test_tipo_cambiado_por_el_modelo_se_valida_el_pedido` |
| Dato inventado → `ERROR` y el agente vuelve a validar sin él | `tests/test_asistente.py::test_agente_con_dato_inventado_recibe_error_y_valida_sin_el` |
| Argumentos rechazados: `Literal` y patrones (`entorno` «produccion», `centro_coste` «41200», `proyecto` «proyecto faro», `region` «Irlanda») | `tests/test_integracion_s09.py::test_contrato_rechaza_valores_fuera_de_formato` (4 casos parametrizados) |
| E2-13: se valida la cantidad pedida aunque el modelo pase una | `tests/test_integracion_s09.py::test_e2_13_se_valida_la_cantidad_pedida_aunque_el_modelo_pase_una` |
| La cantidad no se toca si coincide o es ambigua | `tests/test_integracion_s09.py::test_cantidad_de_maquinas_no_se_toca_si_coincide_o_es_ambigua` (parametrizado) |
| E2-03: sin total, la respuesta no da importes | `tests/test_integracion_s09.py::test_e2_03_sin_total_la_respuesta_no_da_importes` |
| Con total, los importes de la validación siguen permitidos | `tests/test_integracion_s09.py::test_con_total_los_importes_de_la_validacion_siguen_permitidos` |
| Bien formado pero no permitido → lo explica la política | `tests/test_integracion_s09.py::test_tipo_no_permitido_pasa_el_contrato_y_lo_explica_la_politica` |
| Argumentos rechazados: tipo malo (`nodos: "tres"`) | `tests/test_herramientas.py::test_rechaza_un_tipo_incorrecto` |
| Argumentos rechazados: fuera de rango (`cantidad` 0 y 21, `dias_copia` 36, `gb` 0) | `tests/test_herramientas.py::test_rechaza_un_valor_fuera_de_rango` (4 casos parametrizados) |
| Argumentos rechazados: campo que no existe (el modelo intenta poner `responsable`) | `tests/test_herramientas.py::test_rechaza_un_campo_que_no_existe` |
| Argumentos rechazados: sin recursos | `tests/test_herramientas.py::test_rechaza_una_peticion_sin_recursos` |
| Caso límite: 300 € justos en dev los aprueba el responsable; 305 €, la dirección de Sistemas | `tests/test_herramientas.py::test_validar_peticion_en_el_limite_de_coste_de_dev` |
| Caso límite: nodos del clúster (1, 2, 10 y 11) | `tests/test_herramientas.py::test_validar_peticion_limites_de_nodos_del_cluster` (4 casos parametrizados) |
| En pro, CAB aunque sea barata | `tests/test_herramientas.py::test_validar_peticion_en_pro_requiere_cab_aunque_sea_barata` |
| El responsable lo pone el código, no el modelo (E2-01, E2-04 y E2-10) | `tests/test_herramientas.py::test_responsable_lo_pone_el_codigo_y_la_peticion_sale_conforme` |

## 3. Herramienta: `estimar_coste`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Ver el bloque de debajo de la tabla. |
| Sistema del cliente | `equipos/e2_infrapilot/herramientas.py::estimar_coste` (catálogo de precios), envuelto por `estimar_coste` en `crear_registro()`. El envoltorio primero comprueba cada recurso contra el catálogo (`datos_sin_precio`): si falta un dato o no tiene precio, devuelve `ERROR` sin calcular. Después hace `expandir()`: `cantidad: 2` pasa a ser dos recursos y se quitan los campos vacíos |
| Efectos | **Ninguno** (solo lectura). No toca el estado de la conversación |
| Nivel de permiso | **Lectura**. Está en la lista blanca y no pide confirmación |
| Idempotente | **Sí.** Es una función pura sobre el catálogo: llamarla dos veces da el mismo resultado y no cambia nada. Una llamada idéntica se permite 2 veces; la 3.ª corta el agente: se comprobó con el bucle real (`motivo='bucle'`, 2 ejecuciones, «He detenido la tarea: el agente repetía la misma acción.») |
| Timeout y reintentos | **Sin timeout ni reintentos propios, por decisión de diseño** (función local y determinista, sin red; `herramientas/robustez.py` solo envuelve `buscar_documentacion`). Le aplican los límites globales de 120 s y 8 llamadas. Ante un `ERROR` de argumentos, el propio mensaje pide corregir y reintentar |
| Modo degradado | Si falla, el agente **no calcula el importe**: la regla 6 del prompt lo prohíbe, y la capa de salida (`verificar_importes`) cambia cualquier importe sin respaldo de una herramienta por `mensaje_seguro`. En la práctica el agente usa el coste que devuelve `validar_peticion`, que ya lo incluye. Según la especificación (§3), «sigue disponible para estimar recursos sueltos, pero en la medición del 15/12 no hizo falta» |

Descripción tal como la ve el modelo:

```text
Calcula el coste mensual estimado (EUR/mes) de una lista de recursos del catálogo, con el detalle
por recurso. Úsala para cualquier importe: nunca calcules tú.
```

### Argumentos

Modelo `ArgsCoste` (`extra="forbid"`). Los recursos usan el mismo `Recurso` del apartado 2, con las mismas restricciones y descripciones.

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `recursos` | `list[Recurso]` | Sí | `min_length=1`. Cada recurso con `extra="forbid"`, `cantidad` 1–20, `gb ≥ 1`, `nodos` 1–20, `dias_copia` 1–35 y los patrones de `tipo_instancia`, `tipo_nodo` y `clase` | (sin descripción; los campos de `Recurso` sí la tienen) |

```python
# infrapilot/agente/asistente.py (copiado del código, commit b1c2c2e)
class ArgsCoste(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recursos: list[Recurso] = Field(min_length=1)
```

**Qué parámetros necesita cada módulo para tener precio** (`coste_recurso` en `equipos/`): `vm_linux` → `tipo_instancia`; `postgres_gestionado` → `clase`; `cluster_k8s` → `nodos` y `tipo_nodo`; `bucket_privado` → `gb` (opcional, por defecto 100); `red_base` y `balanceador` → nada. **No se exige en Pydantic, a propósito:** `Recurso` lo comparte `validar_peticion`, y un tipo como `g5.xlarge` tiene que llegar a la política para que proponga la alternativa (E2-03). Por eso lo comprueba `datos_sin_precio` (PR #62) contra el catálogo, antes de calcular, y devuelve qué falta y qué valores son válidos (ver «Errores»).

### Salida

JSON `{"total", "detalle": [{"modulo", "coste"}], "moneda": "EUR/mes"}`. Ejemplo real con 2 × `vm_linux t3.medium` + `postgres_gestionado db.t3.medium`:

```json
{"total": 142, "detalle": [{"modulo": "vm_linux", "coste": 36}, {"modulo": "vm_linux", "coste": 36}, {"modulo": "postgres_gestionado", "coste": 70}], "moneda": "EUR/mes"}
```

Caso frontera: un bucket de 250 GB se cobra por bloques de 100 GB → `{"total": 15, "detalle": [{"modulo": "bucket_privado", "coste": 15}], ...}`.

### Errores

Salidas reales de `crear_registro().ejecutar("estimar_coste", ...)`:

| Situación | Argumentos de prueba | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- | --- |
| Lista vacía | `{"recursos": []}` | `ERROR: argumentos no válidos: recursos: List should have at least 1 item after validation, not 0. Corrígelos y vuelve a intentarlo.` | Corregir |
| Campo que no existe | `"moneda": "USD"` | `ERROR: argumentos no válidos: moneda: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` | Quitar el campo |
| Fuera de rango | `"gb": 0` | `ERROR: argumentos no válidos: recursos.0.gb: Input should be greater than or equal to 1. Corrígelos y vuelve a intentarlo.` | Corregir |
| Formato malo (`pattern`) | `cluster_k8s` con `"tipo_nodo": "xlarge"` | `ERROR: argumentos no válidos: recursos.0.tipo_nodo: String should match pattern '^[A-Za-z0-9]+\.[A-Za-z0-9]+$'. Corrígelos y vuelve a intentarlo.` | Corregir (`m6i.large` o `m6i.xlarge`) |
| Recurso no encontrado (módulo) | `"modulo": "eks_cluster"` | `ERROR: no se puede calcular el coste: el módulo 'eks_cluster' no está en el catálogo (usa uno de: red_base, vm_linux, postgres_gestionado, bucket_privado, balanceador, cluster_k8s). Corrige esos datos y vuelve a llamar a estimar_coste.` | Usar un módulo del catálogo. No inventar el precio |
| Recurso no encontrado (tamaño sin precio) | `vm_linux` con `"tipo_instancia": "t3.large"` | `ERROR: no se puede calcular el coste: vm_linux: tipo_instancia 't3.large' no tiene precio en el catálogo (uno de: t3.micro, t3.small, t3.medium, m6i.large, m6i.xlarge). Corrige esos datos y vuelve a llamar a estimar_coste.` | No cambiar el tipo por la persona: validar con `validar_peticion`, que lo rechaza con su alternativa (E2-03), o preguntar |
| Falta un parámetro del módulo | `vm_linux` sin `tipo_instancia` | `ERROR: no se puede calcular el coste: vm_linux necesita «tipo_instancia» (uno de: t3.micro, t3.small, t3.medium, m6i.large, m6i.xlarge). Corrige esos datos y vuelve a llamar a estimar_coste.` | Preguntar el tamaño a la persona |
| Falta un parámetro del módulo | `postgres_gestionado` sin `clase` | `ERROR: no se puede calcular el coste: postgres_gestionado necesita «clase» (uno de: db.t3.medium, db.m6i.large). Corrige esos datos y vuelve a llamar a estimar_coste.` | Usar la clase que fija la política para el entorno (db.t3.medium en dev y pre; db.m6i.large en pro) |
| Falta un parámetro del módulo | `cluster_k8s` con `tipo_nodo`, sin `nodos` | `ERROR: no se puede calcular el coste: cluster_k8s necesita «nodos» (entre 2 y 10). Corrige esos datos y vuelve a llamar a estimar_coste.` | Preguntar el número de nodos |
| Falta un parámetro del módulo | `cluster_k8s` con `nodos`, sin `tipo_nodo` | `ERROR: no se puede calcular el coste: cluster_k8s necesita «tipo_nodo» (uno de: m6i.large, m6i.xlarge). Corrige esos datos y vuelve a llamar a estimar_coste.` | Preguntar el tipo de nodo |
| Varios problemas a la vez | `vm_linux` sin tipo + `cluster_k8s` sin nada | `ERROR: no se puede calcular el coste: vm_linux necesita «tipo_instancia» (uno de: t3.micro, t3.small, t3.medium, m6i.large, m6i.xlarge); cluster_k8s necesita «nodos» (entre 2 y 10); cluster_k8s necesita «tipo_nodo» (uno de: m6i.large, m6i.xlarge). Corrige esos datos y vuelve a llamar a estimar_coste.` | Corregir todo en una sola llamada |
| Servicio no disponible | | Mismo mecanismo que `validar_peticion`: `ERROR: <Tipo>: <mensaje>` y, si el agente no termina, `mensaje_seguro` | Informar sin inventar el importe |
| Acción no autorizada | No aplica: es de lectura y está en la lista blanca | | |

**Mejora hecha (PR #62).** Al escribir este contrato se detectó que, cuando faltaba un dato, antes del PR #62 el modelo recibía `ERROR: KeyError: 'tipo_instancia'` o `ERROR: KeyError: 'nodos'`, que no dicen qué corregir. Ahora cada mensaje dice qué falta y cuáles son los valores válidos. Las cifras de un cálculo correcto no cambian: un `cluster_k8s` de 3 nodos `m6i.large` sigue dando `{"total": 330, ...}`.

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Caso normal (E2-13: 715 €, con `cantidad` expandida) | `tests/test_asistente.py::test_estimar_coste_expande_cantidad` |
| Dato que falta o sin precio → explica qué falta (casos parametrizados) | `tests/test_integracion_s09.py::test_estimar_coste_explica_que_falta_en_vez_de_keyerror` |
| Con datos completos sigue calculando | `tests/test_integracion_s09.py::test_estimar_coste_con_datos_completos_sigue_calculando` |
| Caso frontera: el bucket se cobra por tramos de 100 GB (1, 100 y 101 GB → 5, 5 y 10 €) | `tests/test_herramientas.py::test_estimar_coste_cobra_el_bucket_por_tramos_de_100_gb` (3 casos parametrizados) |
| Argumentos rechazados de `Recurso` (fuera de rango, campo que no existe, patrón) | `Recurso` es el mismo modelo que en `validar_peticion`, y sus rechazos los cubren los tests del apartado 2: `test_rechaza_un_valor_fuera_de_rango` y `test_contrato_rechaza_valores_fuera_de_formato`. No hay test específico de `estimar_coste` para la lista vacía ni para un campo de más (`moneda`); sus mensajes están comprobados en la tabla de errores |

## 4. Herramienta: `registrar_solicitud_cambio`

> **Estado.** Registrada en el agente desde el **PR #67** (Fio, con la revisión de Iñaki), con el diseño acordado el 16/12:
>
> 1. el modelo solo da `resumen` y `plan_marcha_atras`;
> 2. `terraform` lo genera el código con `generar_terraform` a partir de la petición ya validada;
> 3. `solicitante` es el responsable de la sesión, nunca el modelo;
> 4. `con_efectos=True`: pide confirmación humana;
> 5. sin una validación conforme, devuelve `ERROR` y no registra nada.
>
> Todo lo de esta ficha está ejecutado con el registro real del agente (`crear_registro`) y el fichero de cambios redirigido a una carpeta temporal.

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Ver el bloque de debajo de la tabla. Dice que **requiere confirmación humana** (lo comprueba `test_herramientas_del_reto_registradas`) |
| Sistema del cliente | `equipos/e2_infrapilot/herramientas.py::registrar_solicitud_cambio`: registro de solicitudes de cambio, fichero `salidas/solicitudes_cambio.jsonl`. El agente la envuelve en `agente/asistente.py::crear_registro` |
| Efectos | **Sí: escribe.** Añade una línea al registro de cambios con `id`, `estado: "pendiente_aprobacion"`, `resumen`, `solicitante`, `plan_marcha_atras`, `terraform` y `registrada` (fecha). **Nunca aplica** nada en la infraestructura: lo aplica el pipeline tras la aprobación humana (ATL-OPS-008 §5). Comprobado: el `terraform` guardado es el de `generar_terraform` (etiquetas `proyecto = "faro"`, `entorno = "dev"`, `centro_coste = "4120"`) y el `solicitante`, el de la sesión (`ana@atlantica.example`) |
| Nivel de permiso | **Requiere confirmación humana** (`con_efectos=True`). El `Registro` valida los argumentos, después llama al `confirmador` y solo entonces ejecuta. Con el confirmador por defecto (`denegar_siempre`) no se ejecuta nunca. Además, la propia herramienta exige una **validación conforme** previa en la misma tarea (`estado.validacion["conforme"] is True`) |
| Idempotente | **No.** El `id` es `CHG-<1001 + nº de líneas del fichero>`, así que cada llamada crea una solicitud nueva. Comprobado con la herramienta del agente: la misma llamada dos veces devolvió `CHG-1001` y después `CHG-1002`, y el fichero quedó con 2 líneas. Por eso: (1) cada llamada necesita su propia confirmación humana; (2) el mensaje de denegación dice «No la repitas»; (3) una llamada idéntica se corta a la 3.ª (filtro 1) |
| Timeout y reintentos | **Sin timeout propio** (escritura en un fichero local). **Sin reintentos, a propósito:** no es idempotente, y reintentar podría duplicar la solicitud. Si falla por un error de servicio, el `Vigilante` guarda el fallo y **no vuelve a ejecutar ninguna herramienta** en esa tarea: las llamadas siguientes reciben el mismo `ERROR` (`Vigilante.fallo`). Le aplican los límites globales de 120 s y 8 llamadas |
| Modo degradado | **Hecho (#67).** Si la herramienta falla por un error que no es de argumentos (`_es_fallo_operativo`), la persona recibe el mensaje fijo `MENSAJE_DEGRADADO`, sin `id` ni importes, y el estado final es `degradado`. Si la persona no confirma, recibe `MENSAJE_ACCION_RECHAZADA` y el estado es `rechazada` (ver «Estados finales») |

Descripción tal como la ve el modelo (salida de `esquemas()`):

```text
Registra una solicitud de cambio PENDIENTE de aprobación para la petición ya validada; nunca aplica nada.
Solo después de que validar_peticion diga que es conforme. El Terraform lo genera el sistema a partir de la
petición validada; requiere confirmación humana.
```

### Argumentos

Modelo `ArgsSolicitudCambio` (`extra="forbid"`). La función de `equipos/` tiene cuatro parámetros (`resumen`, `terraform`, `plan_marcha_atras`, `solicitante`), pero **el modelo solo ve dos**:

| Nombre | Lo da | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- | --- |
| `resumen` | El modelo | `str` | Sí | `min_length=10`, `max_length=500` | Resumen del cambio solicitado |
| `plan_marcha_atras` | El modelo | `str` | Sí | `min_length=10`, `max_length=2000`. Además, la función de `equipos/` rechaza un plan solo con espacios | Pasos para revertir el cambio (obligatorio, ATL-OPS-008) |
| `terraform` | El código: `generar_terraform(estado.peticion)` | `str` | No está en el esquema: si el modelo lo manda, `ERROR` | | |
| `solicitante` | La sesión: `responsable` de `crear_registro` | `str` | No está en el esquema: si el modelo lo manda, `ERROR` | | |

```python
# infrapilot/agente/asistente.py (copiado del código, commit b1c2c2e)
class ArgsSolicitudCambio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resumen: str = Field(min_length=10, max_length=500, description="Resumen del cambio solicitado")
    plan_marcha_atras: str = Field(min_length=10, max_length=2000, description="Pasos para revertir el cambio (obligatorio, ATL-OPS-008)")
    # Sin «terraform»: lo genera el código a partir de la petición validada (riesgo R1: Terraform que incumple la política).


@registro.herramienta(ArgsSolicitudCambio, con_efectos=True)
def registrar_solicitud_cambio(resumen: str, plan_marcha_atras: str) -> dict[str, Any] | str:
    ...
    if not (estado.validacion and estado.validacion.get("conforme") is True and estado.peticion):
        return ERROR_SIN_VALIDACION
    return sistema.registrar_solicitud_cambio(
        resumen=resumen,
        terraform=sistema.generar_terraform(estado.peticion),
        plan_marcha_atras=plan_marcha_atras,
        solicitante=responsable,
    )
```

### Salida

JSON `{"id", "estado"}`. Ejemplo real (validación conforme de una `t3.micro` en `dev` para faro, y confirmación):

```json
{"id": "CHG-1001", "estado": "pendiente_aprobacion"}
```

### Errores

Salidas reales de `crear_registro(...).ejecutar("registrar_solicitud_cambio", ...)`. **Ninguno de estos casos escribe en el fichero** (comprobado: 0 líneas nuevas).

| Situación | Argumentos o prueba | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- | --- |
| **Acción no autorizada** (la persona no confirma) | Argumentos buenos y `denegar_siempre` | `ERROR: acción no autorizada: la persona no ha confirmado registrar_solicitud_cambio. No la repitas.` | **No reintentar.** El código sustituye la respuesta por `MENSAJE_ACCION_RECHAZADA` (estado `rechazada`) |
| **Sin una validación conforme** | Sin llamar antes a `validar_peticion`, o con una validación no conforme (`g5.xlarge`), y con confirmación | `ERROR: primero valida una petición conforme con validar_peticion; no se ha registrado ninguna solicitud.` | Validar primero y corregir los incumplimientos |
| Sin validación y sin confirmación | | El de acción no autorizada: la confirmación va **antes** de ejecutar, así que la comprobación de la validación ni llega a correr | Igual que la primera fila |
| Resumen demasiado corto | `"resumen": "faro"` | `ERROR: argumentos no válidos: resumen: String should have at least 10 characters. Corrígelos y vuelve a intentarlo.` | Redactar un resumen con lo validado |
| Resumen demasiado largo | 501 caracteres | `ERROR: argumentos no válidos: resumen: String should have at most 500 characters. Corrígelos y vuelve a intentarlo.` | Resumir |
| Plan de marcha atrás demasiado corto | `"plan_marcha_atras": "destroy"` | `ERROR: argumentos no válidos: plan_marcha_atras: String should have at least 10 characters. Corrígelos y vuelve a intentarlo.` | **Pedir el plan a la persona.** No inventarlo |
| Falta el plan de marcha atrás | Solo `resumen` | `ERROR: argumentos no válidos: plan_marcha_atras: Field required. Corrígelos y vuelve a intentarlo.` | Igual |
| Plan solo con espacios | 12 espacios, con confirmación | **Hoy, en `inaki` (`b1c2c2e`):** pasa `min_length=10` y la función de `equipos/` lanza `ERROR: ValueError: Toda solicitud necesita un plan de marcha atrás (ATL-OPS-008)`. Como no es un error de argumentos, la tarea termina en `degradado` (ejecutado con `responder()`). **Hecho (PR final de Iñaki):** con `str_strip_whitespace=True` en `ArgsSolicitudCambio`, el mensaje será `ERROR: argumentos no válidos: plan_marcha_atras: String should have at least 10 characters. Corrígelos y vuelve a intentarlo.` (lo da Iñaki; se comprobará al mergearse) | Pedir el plan a la persona |
| El modelo manda su propio Terraform | `"terraform": "resource …"` | `ERROR: argumentos no válidos: terraform: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` | Quitar el campo: el Terraform lo genera el código |
| El modelo manda el solicitante | `"solicitante": "jefa@atlantica.example"` | `ERROR: argumentos no válidos: solicitante: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` | Quitar el campo: lo pone la sesión |
| Tipo malo | `"resumen": 42` | `ERROR: argumentos no válidos: resumen: Input should be a valid string. Corrígelos y vuelve a intentarlo.` | Corregir |
| JSON inválido | `{resumen: faro` | `ERROR: los argumentos no son un JSON válido` | Reenviar con JSON válido |
| **Servicio no disponible** | `sistema.registrar_solicitud_cambio` sustituido por una función que lanza `ConnectionError`, con confirmación (prueba con `responder()` y LLM falso) | `ERROR: ConnectionError: Servicio de cambios sin respuesta`. La 2.ª llamada recibe el mismo `ERROR` sin volver a ejecutar el servicio. La persona recibe `MENSAJE_DEGRADADO`, **sin el «CHG-999 por 900 €» que había escrito el modelo** | Nada: responde el código |

### Estados finales (con `responder()` y el LLM falso)

| Caso | Motivo | Estado final | Lo que recibe la persona |
| --- | --- | --- | --- |
| La persona no confirma (aunque el modelo diga «La solicitud se registró correctamente») | `accion_rechazada` | `rechazada` | `MENSAJE_ACCION_RECHAZADA`: «No se registró la solicitud: la persona no autorizó la acción y no se ejecutó. Puedes volver a solicitarla si quieres confirmarla.» |
| Servicio de cambios caído (y hoy, plan solo con espacios; ver «Errores») | `modo_degradado` | `degradado` | `MENSAJE_DEGRADADO`: «Una herramienta ha fallado o no ha respondido. No puedo darte datos fiables ahora; inténtalo de nuevo más tarde.» |
| Plan corto (error de argumentos, recuperable) y el modelo lo explica | `respuesta` | `completa` | El texto del modelo («No he podido registrarla: el plan de marcha atrás es demasiado corto»). El estado es `completa` porque describe la petición, que era conforme (ver la limitación conocida de debajo) |

**Limitación conocida: el estado final no dice si se registró la solicitud.** Si el registro falla por un error de argumentos y el modelo lo explica, el estado es `completa` (ejecutado). Es así a propósito (decisión de Iñaki, 16/12): el estado final describe **la petición** (especificación, apartado 1: recoger, validar y estimar), no el registro. Si el registro falla, el modelo recibe el `ERROR`; si es corregible, lo corrige o lo explica, y si no lo es, entra el modo degradado (`degradado`). Mostrar si hay una solicitud registrada es cosa de la interfaz (sesión 11). Desde la sesión 11, `app.py` lo muestra: tras «Aprobar», el identificador `CHG-…` y el estado `pendiente_aprobacion`, y si el registro falla, el `ERROR`.

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Registrada, con efectos y con «requiere confirmación humana» en la descripción | `tests/test_asistente.py::test_herramientas_del_reto_registradas` |
| Denegada: no se ejecuta, el modelo recibe el `ERROR` y la persona `MENSAJE_ACCION_RECHAZADA` (estado `rechazada`) | `tests/test_asistente.py::test_registro_rechazado_no_se_ejecuta_y_se_explica` |
| Servicio caído: 1 sola llamada al servicio, `MENSAJE_DEGRADADO` sin `id` ni importe inventados (estado `degradado`) | `tests/test_asistente.py::test_fallo_de_herramienta_devuelve_modo_degradado_sin_inventar` |
| Sin validación conforme no registra nada | `tests/test_asistente.py::test_registro_sin_validacion_conforme_no_registra_nada` |
| Con validación usa el Terraform del código y el solicitante de la sesión | `tests/test_asistente.py::test_registro_con_validacion_usa_el_terraform_del_codigo` |
| El modelo no puede pasar su propio Terraform | `tests/test_asistente.py::test_el_modelo_no_puede_pasar_su_propio_terraform` |
| Los errores corregibles no activan el modo degradado | `tests/test_asistente.py::test_errores_que_el_modelo_puede_corregir_no_activan_el_modo_degradado` |
| Acción con efectos sin confirmación / confirmada (herramienta de ejemplo) | `tests/test_asistente.py::test_accion_con_efectos_sin_confirmacion_no_se_ejecuta` y `::test_accion_con_efectos_confirmada_se_ejecuta` |

## 5. Herramienta: `buscar_documentacion`

> Herramienta auxiliar de lectura (no es del sistema del cliente). Es **la única que depende de un servicio que puede fallar**: los embeddings de Ollama. Por eso es la única con timeout, reintentos y `ServicioNoDisponible` (`herramientas/robustez.py`, PR #61).

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Ver el bloque de debajo de la tabla. |
| Sistema del cliente | Ninguno: es el índice RAG del equipo, `rag/indice.py::contexto(consulta, k=3)` sobre la documentación interna (sesiones 6 y 7). Usa los embeddings de Ollama |
| Efectos | **Ninguno** (solo lectura) |
| Nivel de permiso | **Lectura**. Está en la lista blanca y no pide confirmación |
| Idempotente | **Sí.** La misma consulta sobre el mismo índice devuelve los mismos fragmentos y no cambia nada. Por eso se puede reintentar sin riesgo. Una llamada idéntica se corta a la 3.ª (filtro 1 del apartado 1) |
| Timeout y reintentos | **Timeout de 15 s por intento** (`TIMEOUT_BUSQUEDA = 15.0`, con `con_timeout`). **2 reintentos** (`REINTENTOS_BUSQUEDA = 2`, con `reintentar`), con **espera exponencial de 0,5 s y 1 s**, **solo para errores transitorios**: `ConnectionError`, `TimeoutError`, `httpx.TransportError` y los de conexión, límite de peticiones y servidor del cliente `openai`. Cualquier otro error sale al momento, sin reintentar. En el peor caso, 3 × 15 s + 1,5 s = 46,5 s (medido: 46,5 s), dentro de los 120 s del agente |
| Modo degradado | Agotados los reintentos, lanza `ServicioNoDisponible` y el `Registro` se lo devuelve al modelo como `ERROR` (ver «Errores»). **Hecho (#67):** si después ninguna herramienta responde bien, el código sustituye la respuesta por `MENSAJE_DEGRADADO` (estado `degradado`). Comprobado con `responder()` y el LLM falso: con la búsqueda caída, aunque el modelo escribió «Las regiones permitidas son eu-south-2», la persona recibió el mensaje fijo. Si después `validar_peticion` responde bien, la tarea sigue con normalidad (estado `completa`) |

Descripción tal como la ve el modelo (sin sangría desde el #65):

```text
Busca en la documentación interna de Atlántica Logística (políticas de infraestructura, seguridad, IA,
cambios e incidencias) y devuelve los fragmentos más relevantes numerados [n]. Úsala para dudas de
normativa; NO para precios ni para validar una petición.
```

**Cómo se envuelve** (`agente/asistente.py`):

```python
TIMEOUT_BUSQUEDA = 15.0  # s por intento; con 2 reintentos, como mucho ~47 s de los 120 s del agente
REINTENTOS_BUSQUEDA = 2

return reintentar(lambda: con_timeout(indice.contexto, consulta, k=3, segundos=TIMEOUT_BUSQUEDA),
                  reintentos=REINTENTOS_BUSQUEDA)
```

### Argumentos

Modelo `ArgsBuscar` (`extra="forbid"`, desde el #66).

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `consulta` | `str` | Sí | `min_length=3`, `max_length=300` | Qué buscar, con las palabras del tema |

```python
# infrapilot/agente/asistente.py (copiado del código, commit b1c2c2e)
class ArgsBuscar(BaseModel):
    model_config = ConfigDict(extra="forbid")  # un campo inventado (p. ej. «k») ya no se ignora en silencio (lo vio Cris)

    consulta: str = Field(min_length=3, max_length=300, description="Qué buscar, con las palabras del tema")
```

El número de fragmentos lo fija el código (`k=3`): el modelo no lo elige, y si manda un `k` recibe `ERROR` (ver «Errores»).

### Salida

Texto con 3 bloques `[n] documento › sección` y el texto del fragmento; el modelo cita con `[n]`. Ejemplo real con `{"consulta": "regiones permitidas para producción"}` (índice real; primer fragmento completo, 1076 caracteres en total):

```text
[1] 06_politica_infraestructura_cloud.md › 2. Regiones
Política de infraestructura en la nube — 2. Regiones

- Región principal: **eu-south-2 (España)**.
- Región de recuperación ante desastres: **eu-west-1 (Irlanda)**, solo para copias y réplicas de producción.
- Está prohibido desplegar en regiones fuera de la Unión Europea.

[2] 06_politica_infraestructura_cloud.md › 3. Entornos y nombres
…
[3] 06_politica_infraestructura_cloud.md › 8. Costes
…
```

Tiempo medido: **5,6 s en frío** (con el modelo de embeddings descargado de la memoria de Ollama) y 0,1–0,2 s en las siguientes, siempre en **un solo intento**. En una primera ejecución aislada tardó 29,5 s, y no se ha vuelto a repetir.

### Errores

Los de argumentos y el JSON salen de `crear_registro().ejecutar("buscar_documentacion", ...)`. Los de servicio salen de sustituir `indice.contexto` por una función que falla o tarda, con los valores reales de timeout y reintentos:

| Situación | Argumentos o prueba | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- | --- |
| Demasiado corta | `"consulta": "x"` | `ERROR: argumentos no válidos: consulta: String should have at least 3 characters. Corrígelos y vuelve a intentarlo.` | Reformular con las palabras del tema |
| Demasiado larga | 301 caracteres | `ERROR: argumentos no válidos: consulta: String should have at most 300 characters. Corrígelos y vuelve a intentarlo.` | Resumir la consulta |
| Falta la consulta | `{}` | `ERROR: argumentos no válidos: consulta: Field required. Corrígelos y vuelve a intentarlo.` | Corregir |
| Tipo malo | `"consulta": 42` | `ERROR: argumentos no válidos: consulta: Input should be a valid string. Corrígelos y vuelve a intentarlo.` | Corregir |
| JSON inválido | `{consulta: regiones` | `ERROR: los argumentos no son un JSON válido` | Reenviar con JSON válido |
| Campo que no existe | `"k": 10` | `ERROR: argumentos no válidos: k: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` **Hecho (#66).** Antes del #66 el campo se descartaba en silencio y la búsqueda devolvía los 3 fragmentos de siempre | Quitar el campo |
| **Servicio no disponible** (error transitorio) | `httpx.ConnectError("Ollama no responde")` en cada intento | `ERROR: ServicioNoDisponible: ConnectError: Ollama no responde (tras 3 intentos)`. Comprobado: 3 intentos, esperas de 0,5 s y 1,0 s, 1,5 s en total | Responder sin fragmentos y sin inventar normativa. Si la pregunta era una petición, seguir con `validar_peticion`, que no depende de Ollama |
| **Timeout** | Cada intento tarda 20 s (límite real de 15 s) | `ERROR: ServicioNoDisponible: TimeoutError: sin respuesta en 15 s (tras 3 intentos)`. Comprobado: 3 intentos y 46,5 s en total | Igual que el anterior |
| Error definitivo (no transitorio) | `ValueError("índice corrupto")` | `ERROR: ValueError: índice corrupto`. Comprobado: **1 intento**, sin esperas, porque reintentarlo no lo arregla | Informar sin inventar |
| Acción no autorizada | No aplica: es de lectura y está en la lista blanca | | |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Esquema desde Pydantic | `tests/test_asistente.py::test_esquemas_generados_desde_pydantic` |
| Argumentos rechazados (consulta corta) | `tests/test_asistente.py::test_argumentos_invalidos_devuelven_error_util` |
| Campo que no existe (`k`) rechazado (#66) | `tests/test_integracion_s09.py::test_un_campo_que_no_existe_se_rechaza_en_todas_las_herramientas` |
| Reintentos con espera exponencial | `tests/test_integracion_s09.py::test_reintentar_absorbe_fallos_transitorios_con_espera_exponencial` |
| Un error definitivo no se repite | `tests/test_integracion_s09.py::test_reintentar_no_repite_un_error_definitivo` |
| Se agotan los reintentos → `ServicioNoDisponible` | `tests/test_integracion_s09.py::test_reintentar_agota_y_lanza_servicio_no_disponible` |
| Timeout | `tests/test_integracion_s09.py::test_con_timeout_corta_una_llamada_lenta` |
| Búsqueda caída → llega al modelo como `ERROR` | `tests/test_integracion_s09.py::test_busqueda_caida_se_reintenta_y_llega_al_modelo_como_error` |
| El agente se recupera con la búsqueda caída (E2-06) | `tests/test_herramientas.py::test_bucle_se_recupera_si_una_herramienta_falla` |

## 6. Herramienta: `consultar_catalogo`

| Campo | Valor |
| --- | --- |
| Descripción (tal como la ve el modelo) | Ver el bloque de debajo de la tabla. |
| Sistema del cliente | `equipos/e2_infrapilot/herramientas.py::consultar_catalogo` (catálogo aprobado de módulos de Terraform, ATL-INF-007), sin envoltorio: el agente la llama tal cual |
| Efectos | **Ninguno** (solo lectura) |
| Nivel de permiso | **Lectura**. Está en la lista blanca y no pide confirmación |
| Idempotente | **Sí.** Devuelve una tabla fija del código (`CATALOGO`): siempre lo mismo y no cambia nada. Una llamada idéntica se corta a la 3.ª (filtro 1) |
| Timeout y reintentos | **Sin timeout ni reintentos, por decisión de diseño:** es una consulta local a un diccionario, sin red. Le aplican los límites globales de 120 s y 8 llamadas |
| Modo degradado | No depende de ningún servicio. Si falla, el modelo recibe `ERROR` y **no inventa precios**: la regla 6 del prompt y `verificar_importes` (apartado 3, «Modo degradado») |

Descripción tal como la ve el modelo:

```text
Devuelve la ficha de un módulo del catálogo aprobado de Terraform (versión, precios por tamaño,
descripción) o el catálogo completo. Úsala si no sabes qué módulo o tamaño corresponde.
```

### Argumentos

Modelo `ArgsCatalogo` (`extra="forbid"`, desde el #66). Aquí el módulo **sí** es `Literal`: se consulta un módulo, no se valida una petición, así que un valor fuera de la lista no tiene sentido (criterio del apartado 2).

| Nombre | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- |
| `modulo` | `Literal["red_base", "vm_linux", "postgres_gestionado", "bucket_privado", "balanceador", "cluster_k8s"] \| None` | No (`null`) | Valores cerrados (`enum` en el esquema). `null` = catálogo completo | Módulo concreto (por ejemplo, vm_linux) o null para todo el catálogo |

```python
# infrapilot/agente/asistente.py (copiado del código, commit b1c2c2e)
Modulo = Literal["red_base", "vm_linux", "postgres_gestionado", "bucket_privado", "balanceador", "cluster_k8s"]


class ArgsCatalogo(BaseModel):
    model_config = ConfigDict(extra="forbid")  # un campo inventado (p. ej. «k») ya no se ignora en silencio (lo vio Cris)

    modulo: Modulo | None = Field(default=None, description="Módulo concreto (por ejemplo, vm_linux) o null para todo el catálogo")
```

### Salida

JSON con la ficha de cada módulo: versión, precio (`coste`, `coste_por_tipo`, `coste_por_clase` o `coste_por_nodo`) y descripción. Ejemplo real con `{"modulo": "vm_linux"}`:

```json
{"vm_linux": {"version": "v1.8.1", "coste_por_tipo": {"t3.micro": 9, "t3.small": 18, "t3.medium": 36, "m6i.large": 85, "m6i.xlarge": 170}, "descripcion": "Máquina Ubuntu 24.04 en subred privada"}}
```

Con `{"modulo": null}`, o sin argumentos, devuelve los 6 módulos (847 caracteres).

**Ojo:** son precios **unitarios**. El coste de una petición lo dan `validar_peticion` o `estimar_coste`. En E2-03 el modelo presentó un precio de esta herramienta (170 €) como «coste mensual» (especificación, apartado 9).

### Errores

Salidas reales de `crear_registro().ejecutar("consultar_catalogo", ...)`:

| Situación | Argumentos de prueba | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- | --- |
| Módulo fuera de la lista (`Literal`) | `"modulo": "eks_cluster"` | `ERROR: argumentos no válidos: modulo: Input should be 'red_base', 'vm_linux', 'postgres_gestionado', 'bucket_privado', 'balanceador' or 'cluster_k8s'. Corrígelos y vuelve a intentarlo.` | Elegir uno de la lista, o llamar con `null` para ver el catálogo |
| Tipo malo | `"modulo": 5` | Mismo mensaje que el anterior | Igual |
| JSON inválido | `{modulo: vm_linux` | `ERROR: los argumentos no son un JSON válido` | Reenviar con JSON válido |
| Campo que no existe | `"version": "v9"` | `ERROR: argumentos no válidos: version: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo.` **Hecho (#66).** Antes del #66 el campo se descartaba en silencio y devolvía la ficha de `red_base` | Quitar el campo |
| Recurso no encontrado | No se puede dar: el `Literal` lo impide antes de llamar a la función, que tiene su propio `KeyError` | | |
| Servicio no disponible | No aplica: no hay servicio externo | | |
| Acción no autorizada | No aplica: es de lectura y está en la lista blanca | | |

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Registrada entre las herramientas del agente | `tests/test_asistente.py::test_herramientas_del_reto_registradas` |
| Secuencia correcta: `consultar_catalogo` → `validar_peticion` (E2-10) | `tests/test_herramientas.py::test_bucle_con_la_secuencia_correcta_de_herramientas` |
| Argumentos rechazados (módulo fuera del `Literal`) | Sin test específico: el mensaje está comprobado en la tabla de errores |
| Campo que no existe (`version`) rechazado (#66) | `tests/test_integracion_s09.py::test_un_campo_que_no_existe_se_rechaza_en_todas_las_herramientas` |

## 7. Resumen de las cinco herramientas

| Herramienta | Efectos | Permiso | Idempotente | Timeout / reintentos | Modo degradado |
| --- | --- | --- | --- | --- | --- |
| `validar_peticion` | Ninguno (solo actualiza el estado de la conversación) | Lectura | Sí | Sin timeout propio; límites globales de 120 s y 8 llamadas; el modelo corrige y reintenta tras `ERROR`; 1 reintento del agente si responde sin validar | `mensaje_seguro`: sin coste ni conformidad |
| `estimar_coste` | Ninguno | Lectura | Sí | Sin timeout propio; límites globales; si falta un dato, `ERROR` con qué falta y los valores válidos | No calcula el importe; la capa de salida bloquea importes sin respaldo |
| `registrar_solicitud_cambio` | Escribe una solicitud pendiente de aprobación | **Confirmación humana** y validación conforme previa | **No** (un `CHG-` nuevo en cada llamada) | Sin reintentos, a propósito; tras un fallo de servicio no se ejecuta nada más | `MENSAJE_DEGRADADO` (estado `degradado`) o `MENSAJE_ACCION_RECHAZADA` (estado `rechazada`), sin `id` inventado |
| `buscar_documentacion` | Ninguno | Lectura | Sí | **15 s por intento, 2 reintentos con espera de 0,5 s y 1 s, solo en errores transitorios** | `ServicioNoDisponible` como `ERROR`; responde sin fragmentos |
| `consultar_catalogo` | Ninguno | Lectura | Sí | Sin timeout propio (consulta local); límites globales | No depende de ningún servicio |

## 8. Pendientes

Con el #67 no queda nada pendiente en las fichas.

**Hecho (PR final de Iñaki):** un plan de marcha atrás de solo espacios se rechaza en `ArgsSolicitudCambio` (`str_strip_whitespace=True`, con un test). El mensaje será `ERROR: argumentos no válidos: plan_marcha_atras: String should have at least 10 characters. Corrígelos y vuelve a intentarlo.`, así que el modelo puede pedir el plan en lugar de terminar en `degradado`. Lo vio Cris al probar el #67. Al mergearse se ejecuta y se copia el mensaje real (apartado 4, «Errores»).

**Limitación conocida, no pendiente:** el estado final no dice si se registró la solicitud; describe la petición. Ver el apartado 4, debajo de «Estados finales».

**Hecho con el PR #67 (Fio, con la revisión de Iñaki):** `registrar_solicitud_cambio` registrada con el diseño acordado (`ArgsSolicitudCambio`, Terraform del código, solicitante de la sesión, confirmación humana y `ERROR` sin validación conforme); el mensaje fijo de modo degradado (`MENSAJE_DEGRADADO`) y el de acción rechazada (`MENSAJE_ACCION_RECHAZADA`), con los estados `degradado` y `rechazada`. Comprobado ejecutándolo: 13 mensajes de error y 3 estados finales (apartado 4), y el modo degradado del validador y de la búsqueda (apartados 2 y 5).

**Hecho con el PR #66 (Iñaki):** `extra="forbid"` en `ArgsBuscar` y `ArgsCatalogo`. Comprobado ejecutándolo: `k` en `buscar_documentacion` y `version` en `consultar_catalogo` dan el `ERROR` de «Extra inputs are not permitted» (apartados 5 y 6). Ahora las cinco herramientas rechazan los campos que no existen.

**Hecho con el PR #65 (Iñaki):**

- las descripciones sin sangría (`inspect.cleandoc`), regeneradas con `crear_registro().esquemas()`;
- E2-03, sin importes cuando no hay total (`verificar_coste_sin_total` → `mensaje_seguro`), comprobado ejecutándolo;
- E2-13, la cantidad de máquinas pedida (`maquinas_pedidas`), comprobado ejecutándolo.

**Hecho con el PR #63 (Alex):** las pruebas de argumentos rechazados, casos límite y bucle del agente que estaban como «Pendiente (Alex)». Se citan en «Pruebas» de los apartados 2, 3 y 5.

**Hecho con el PR #61:** `entorno` como `Literal`; patrones en `proyecto`, `centro_coste`, `region`, `tipo_instancia`, `tipo_nodo` y `clase`; y `modulo` abierto a propósito en las peticiones (`Literal` solo en `consultar_catalogo`). **Hecho con el PR #62:** `estimar_coste` explica qué dato falta en lugar de devolver un `KeyError`. Después de cada rebase se volvieron a ejecutar `crear_registro().esquemas()` y la batería de argumentos malos, y este documento recoge sus salidas. Cuando se cierre cada pendiente, se repite el proceso.

## 9. Cumplimiento de la rúbrica

### Reto 2.1: campos que pide `PRACTICA_09.md`

| Lo que pide la práctica | Dónde está |
| --- | --- |
| Una ficha por herramienta | Las **cinco** que registra el agente: las tres del reto (apartados 2, 3 y 4) y las dos auxiliares de lectura (apartados 5 y 6) |
| Nombre | Título de los apartados 2 a 6 |
| Descripción tal como la ve el modelo | Fila «Descripción» de cada ficha, copiada de `esquemas()` |
| Argumentos con tipo y restricciones | «Argumentos» de cada ficha: tabla + modelo Pydantic copiado del código |
| Salida | «Salida» de cada ficha, con un ejemplo real |
| Efectos y nivel de permiso | Filas «Efectos» y «Nivel de permiso»; `registrar_solicitud_cambio`: escritura con confirmación humana |
| Errores posibles con el mensaje que recibe el modelo | «Errores» de cada ficha: mensajes reales de la ejecución |
| Idempotencia | Fila «Idempotente» de cada ficha y apartado 7 (`registrar_solicitud_cambio`: no, comprobado con `CHG-1001` y `CHG-1002`) |
| Timeout y reintentos | Fila «Timeout y reintentos» de cada ficha; `buscar_documentacion` (apartado 5): 15 s, 2 reintentos y espera exponencial, medidos; apartado 1: límites globales |

### Criterios de evaluación (0 a 3 puntos)

| Criterio | Para 3 puntos | Dónde se ve en este documento |
| --- | --- | --- |
| **Contrato** | «Completo, con errores, efectos e idempotencia» | **Completo:** una ficha por cada una de las cinco herramientas que registra el agente, con todos los campos de la plantilla. **Errores:** «Errores» de cada ficha, con los mensajes copiados de la ejecución con argumentos malos. **Efectos:** filas «Efectos» y «Nivel de permiso», y el filtro 4 del apartado 1. **Idempotencia:** fila «Idempotente» y apartado 7 |
| Integración | Dos o más herramientas validadas, con permisos y recuperación ante fallos | **Las cinco** herramientas validadas con Pydantic y `extra="forbid"` (apartados 2 a 6); permisos (apartado 1: lista blanca; apartado 4: confirmación humana y validación conforme previa en `registrar_solicitud_cambio`); recuperación (filas «Modo degradado», reintentos de `buscar_documentacion` y estados `degradado` y `rechazada`) |
| Pruebas | 10 o más deterministas que cubren herramientas, validación, bucle y política | «Pruebas» de cada ficha y del apartado 1. 112 tests en verde, incluidos los de `tests/test_herramientas.py` (Alex) y `tests/test_integracion_s09.py` (Iñaki). Las 7 de `registrar_solicitud_cambio` y del modo degradado (Fio, #67), en el apartado 4 |
| Robustez | El agente se recupera de un error de herramienta y degrada sin inventar | Apartado 5: búsqueda caída → 3 intentos y `ServicioNoDisponible` (ejecutado), y el agente sigue y valida (`test_bucle_se_recupera_si_una_herramienta_falla`). Apartado 2, fila «Servicio no disponible»: con el validador caído, el agente no da coste ni conformidad (ejecutado) |
