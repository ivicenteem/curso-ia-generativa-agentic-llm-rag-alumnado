# Contrato de herramientas · R2 InfraPilot

> Sesión 9 (Práctica 9, reto 2.1). Una ficha por herramienta. La descripción y los argumentos son **lo que ve el modelo**.
>
> **De dónde sale cada dato.** Todo lo de este documento sale del código de `origin/inaki` (commit `4ca8282`, que incluye los modelos Pydantic con tipos cerrados y patrones del PR #61 y la comprobación contra el catálogo de `estimar_coste` del PR #62):
>
> - `equipos/e2_infrapilot/herramientas.py`: los sistemas del cliente;
> - `infrapilot/agente/asistente.py`: cómo las registra y envuelve el agente;
> - `infrapilot/herramientas/registro.py`: la validación, la confirmación y los mensajes de error;
> - `infrapilot/agente/guardarrailes.py`: la lista blanca y los límites.
>
> **Cómo se ha comprobado.** Los esquemas son la salida de `crear_registro().esquemas()`. Los mensajes de error se obtuvieron ejecutando cada herramienta con argumentos malos a través del registro real del agente, con el LLM falso (`comun.llm.usar_llm_falso`), y se copian tal cual. Los tests de `infrapilot/tests` pasan: 78 de 78.
>
> **Pendiente.** Lo que todavía no está en el código se marca como «**Pendiente**», con quién lo hace (resumen en el apartado 6).

## 1. Cómo ve y usa el modelo las herramientas

Cada llamada del modelo pasa por cuatro filtros en orden. Si uno falla, la herramienta **no se ejecuta** y el modelo recibe un texto que empieza por `ERROR:`:

| Orden | Filtro | Dónde | Mensaje si falla |
| ---: | --- | --- | --- |
| 1 | Repetición: una llamada idéntica (mismo nombre y argumentos) se permite 2 veces; la 3.ª corta el bucle | `comun/agente.py` (`max_repeticiones=2`) | Fin del agente con motivo `bucle` y respuesta del código (`mensaje_seguro`) |
| 2 | Lista blanca (`autorizar`) | `agente/guardarrailes.py` | `ERROR: acción no autorizada (Herramienta no permitida: <nombre>)` |
| 3 | Límites del `Vigilante`, comprobados antes de cada llamada: 120 s y 8 llamadas a herramientas | `agente/asistente.py` + `LIMITES` | Fin del agente con motivo `limite_tiempo` o `limite_herramientas` (los nombres que devuelve `Limites.comprobar`), y respuesta del código |
| 4 | `Registro.ejecutar`: existe → JSON válido → modelo Pydantic → **confirmación humana si tiene efectos** → ejecución | `herramientas/registro.py` | Ver «Errores» en cada ficha |

- **Pruebas de los filtros:** lista blanca, `tests/test_asistente.py::test_lista_blanca_impide_herramientas_no_permitidas`; límite de tiempo, `tests/test_asistente.py::test_limite_de_tiempo_corta_el_agente`; valores y motivos de los límites, `tests/test_guardarrailes.py::test_limites_respetan_valores_y_motivos_de_parada`; herramienta inexistente, `tests/test_asistente.py::test_herramienta_inexistente`.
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
| Modo degradado | Si no hay validación (la herramienta falla, se agotan los límites o se repite), el código **no deja que el modelo dé coste ni conformidad**. Responde con `mensaje_seguro`; ver «Errores», fila «Servicio no disponible» |

Descripción tal como la ve el modelo (es el docstring: el `Registro` solo quita los espacios de los extremos, así que el modelo ve también los saltos de línea y la sangría):

```text
Valida una petición completa contra la política ATL-INF-006 (regiones, etiquetas, recursos públicos,
        tipos permitidos, base de datos) y devuelve conformidad, incumplimientos, avisos (incluido el límite de
        coste), coste total y si requiere CAB. Llámala cuando sepas el entorno y algún recurso concreto, aunque falte
        el centro de coste: así se detectan antes los incumplimientos.
```

**Lo que hace el envoltorio en código antes y después de llamar al sistema del cliente.** El modelo no lo decide:

1. `nodos_del_cluster`: si la petición dice «N nodos» y el modelo no los pasa, los pone el código.
2. `tipo_pedido`: si la persona pidió un tipo de instancia y el modelo pasa otro, se valida el pedido y se añade un aviso.
3. `datos_no_respaldados`: el proyecto, el entorno, el centro de coste y los tipos tienen que salir del texto de la persona. Si no, devuelve `ERROR` sin validar.
4. `completar_base_de_datos`: clase, Multi-AZ y días de copia de `postgres_gestionado` según el entorno (ATL-INF-006 §6).
5. Añade `red_base` salvo que `red_existente=true`. La etiqueta `responsable` la pone la sesión (por ahora `por_confirmar`), nunca el modelo.
6. Añade a la salida `alternativas` y `aprobacion`, calculadas en código.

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
# infrapilot/agente/asistente.py (copiado del código, commit 4ca8282)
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
| Bien formado pero no permitido por la política | `vm_linux` con `"tipo_instancia": "g5.xlarge"` | No es `ERROR` (abierto a propósito, E2-03): `"incumplimientos": ["Tipo de instancia no permitido: g5.xlarge (requiere aprobación de Arquitectura)"]`, `"coste": {"total": null, "detalle": [], "error": "'g5.xlarge'"}`, `"alternativas": ["usa un tipo permitido (t3.micro, t3.small, t3.medium, m6i.large o m6i.xlarge) o pide la aprobación de la Oficina de Arquitectura (ATL-INF-006 §5)"]` | Explicar el incumplimiento y la alternativa. **No dar coste:** el total es `null` porque el tipo no tiene precio en el catálogo |
| Servicio no disponible | `sistema.validar_peticion` sustituido por una función que lanza `ConnectionError` (prueba con `responder()` completo y LLM falso) | Herramienta: `ERROR: ConnectionError: el validador de la política no responde`. A la 3.ª llamada idéntica el agente para (`bucle`) y la persona recibe: «No he podido validar la petición con la herramienta de la política, así que no te doy coste ni conformidad. Para hacerlo necesito: - ¿Me confirmas el proyecto, el entorno (dev, pre o pro), el centro de coste (4 cifras) y los recursos exactos que necesitas?» (estado final `faltan_datos`, coste `null`) | Informar sin inventar: **no da coste ni conformidad**. **Pendiente (Fio):** el mensaje no distingue «servicio caído» de «faltan datos» y vuelve a pedir datos que la persona ya dio. Fio lo sustituye por un mensaje fijo de modo degradado |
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
| Bien formado pero no permitido → lo explica la política | `tests/test_integracion_s09.py::test_tipo_no_permitido_pasa_el_contrato_y_lo_explica_la_politica` |
| Argumentos rechazados por tipo malo, fuera de rango y campo que no existe | **Pendiente (Alex)**. Hoy solo existe la genérica `tests/test_asistente.py::test_argumentos_invalidos_devuelven_error_util` (con `buscar_documentacion`) |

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
# infrapilot/agente/asistente.py (copiado del código, commit 4ca8282)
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
| Caso frontera (bucket de 250 GB, bloques de 100 GB) | **Pendiente (Alex)** |
| Argumentos rechazados (lista vacía, campo que no existe, fuera de rango, patrón) | **Pendiente (Alex)**. Los patrones comunes de `Recurso` ya los cubre `tests/test_integracion_s09.py::test_contrato_rechaza_valores_fuera_de_formato`, pero a través de `validar_peticion` |

## 4. Herramienta: `registrar_solicitud_cambio`

> **Estado.** La función existe en `equipos/`, y la lista blanca (`autorizar`) ya la admite, pero **todavía no está registrada en el agente** (tampoco tras el PR #61, comprobado el 16/12). El test `test_herramientas_del_reto_registradas` comprueba que no está: «fuera de la tarea acotada de hoy». Por eso hoy, si el modelo la pide, recibe:
>
> `ERROR: la herramienta 'registrar_solicitud_cambio' no existe. Disponibles: buscar_documentacion, consultar_catalogo, estimar_coste, validar_peticion`
>
> **Diseño acordado (Iñaki, 16/12): entra en la sesión 9 y la registra Fio.**
>
> 1. El modelo solo da `resumen` y `plan_marcha_atras`. El plan lleva `min_length`, porque un plan vacío incumple ATL-OPS-008.
> 2. `terraform` lo genera el código con `generar_terraform` a partir de la petición ya validada.
> 3. `solicitante` es el responsable de la sesión, nunca el modelo.
> 4. `con_efectos=True`: pide confirmación humana.
> 5. Si no hay una validación conforme, devuelve `ERROR` y no registra nada.
>
> **Pendiente (Fio):** hasta que lo suba, esta ficha describe la función real de `equipos/` y el comportamiento real del `Registro` con `con_efectos=True`, comprobado con un modelo **provisional**. Cuando lo suba, se copian aquí su modelo, su descripción y sus mensajes de error reales.

| Campo | Valor |
| --- | --- |
| Descripción (tal como la verá el modelo) | **Pendiente (Fio).** Si se registra con el docstring de la función, será el bloque de debajo de la tabla. El `Registro` guarda `con_efectos=True`, pero **no** añade nada a la descripción: conviene que diga que necesita confirmación humana |
| Sistema del cliente | `equipos/e2_infrapilot/herramientas.py::registrar_solicitud_cambio`: registro de solicitudes de cambio, fichero `salidas/solicitudes_cambio.jsonl` |
| Efectos | **Sí: escribe.** Añade una línea al registro de cambios con `id`, `estado: "pendiente_aprobacion"`, resumen, solicitante, plan de marcha atrás, Terraform y fecha. **Nunca aplica** nada en la infraestructura: lo aplica el pipeline tras la aprobación humana (ATL-OPS-008 §5) |
| Nivel de permiso | **Requiere confirmación humana** (`con_efectos=True`). El `Registro` llama al `confirmador` **después** de validar los argumentos y **antes** de ejecutar. Con el confirmador por defecto (`denegar_siempre`) no se ejecuta nunca |
| Idempotente | **No.** El `id` es `CHG-<1001 + nº de líneas del fichero>`, así que cada llamada crea una solicitud nueva. Comprobado: la misma llamada dos veces devolvió `CHG-1001` y después `CHG-1002`, y el fichero quedó con 2 líneas. Si el modelo la repitiera, habría **solicitudes duplicadas** en el CAB. Por eso: (1) cada llamada necesita su propia confirmación humana; (2) el mensaje de denegación dice «No la repitas»; (3) una llamada idéntica se corta a la 3.ª (filtro 1) |
| Timeout y reintentos | **Sin timeout propio** (escritura en un fichero local). **Sin reintentos automáticos, a propósito:** no es idempotente, y reintentar podría duplicar la solicitud. Le aplican los límites globales de 120 s y 8 llamadas |
| Modo degradado | Si la escritura falla o se deniega, no hay solicitud registrada: el agente tiene que decirlo y **no dar un `id` de solicitud**. **Pendiente (Fio):** mensaje fijo de modo degradado y test de que, si la persona deniega, la herramienta no se ejecuta |

Descripción que vería el modelo con el docstring actual (`__doc__.strip()`, comprobado):

```text
Registra una solicitud de cambio PENDIENTE de aprobación (nunca aplica nada).

    Requiere plan de marcha atrás (el CAB rechaza las solicitudes sin él).
```

### Argumentos

Firma real de la función de `equipos/`: `registrar_solicitud_cambio(resumen: str, terraform: str, plan_marcha_atras: str, solicitante: str)`. Según el diseño acordado, **el modelo solo verá dos de los cuatro**:

| Nombre | Lo da | Tipo | Obligatorio | Restricciones | Descripción para el modelo |
| --- | --- | --- | --- | --- | --- |
| `resumen` | El modelo | `str` | Sí | **Pendiente (Fio)** | **Pendiente (Fio)** |
| `plan_marcha_atras` | El modelo | `str` | Sí | `min_length` (valor **pendiente, Fio**): un plan vacío incumple ATL-OPS-008. La función de `equipos/` ya rechaza un plan vacío o solo con espacios | **Pendiente (Fio)** |
| `terraform` | El código (`generar_terraform` con la petición validada) | `str` | No está en el esquema | | |
| `solicitante` | La sesión (el responsable) | `str` | No está en el esquema | | |

```python
# Pendiente (Fio): modelo Pydantic real. El de esta prueba era PROVISIONAL, solo para ver los mensajes del Registro:
class ArgsSolicitudProvisional(BaseModel):
    resumen: str = Field(min_length=10)
    terraform: str
    plan_marcha_atras: str
    solicitante: str
```

### Salida

JSON `{"id", "estado"}`. Ejemplo real (con confirmación, fichero redirigido a una carpeta temporal):

```json
{"id": "CHG-1001", "estado": "pendiente_aprobacion"}
```

### Errores

Salidas reales del `Registro` con la función real registrada con `con_efectos=True` (modelo de argumentos provisional):

| Situación | Mensaje que recibe el modelo | Qué debe hacer el modelo |
| --- | --- | --- |
| **Acción no autorizada** (la persona no confirma) | `ERROR: acción no autorizada: la persona no ha confirmado registrar_solicitud_cambio. No la repitas.` Comprobado: no se escribe nada (0 solicitudes) | **No reintentar.** Decir que no se ha registrado y que hace falta la confirmación |
| Falta el plan de marcha atrás (con confirmación) | `ERROR: ValueError: Toda solicitud necesita un plan de marcha atrás (ATL-OPS-008)` | Pedir el plan de marcha atrás a la persona. No inventarlo |
| Argumentos inválidos (por ejemplo, plan más corto que `min_length`) | `ERROR: argumentos no válidos: <campo>: <mensaje>. Corrígelos y vuelve a intentarlo.`, el mismo formato que en las otras dos herramientas. **Pendiente (Fio):** mensaje real con su modelo | Pedir a la persona el plan de marcha atrás. No inventarlo |
| Sin una validación conforme | `ERROR` y no se registra nada (diseño acordado). **Pendiente (Fio):** mensaje real | Validar primero con `validar_peticion` y corregir los incumplimientos |
| Herramienta no registrada (hoy) | `ERROR: la herramienta 'registrar_solicitud_cambio' no existe. Disponibles: buscar_documentacion, consultar_catalogo, estimar_coste, validar_peticion` | Decir que el agente prepara la propuesta, pero no registra solicitudes |
| Servicio no disponible (fallo al escribir el registro) | `ERROR: <TipoDeExcepción>: <mensaje>`, formato del `Registro`. **No reproducido** | Informar sin dar un `id` inventado |

Orden comprobado: con la persona denegando, **también** se rechaza la llamada con el plan vacío, y con el mismo mensaje de autorización. La confirmación va antes de ejecutar, así que la función ni siquiera llega a correr.

### Pruebas

| Prueba | Fichero |
| --- | --- |
| Acción con efectos sin confirmación no se ejecuta (herramienta de ejemplo) | `tests/test_asistente.py::test_accion_con_efectos_sin_confirmacion_no_se_ejecuta` |
| Acción con efectos confirmada sí se ejecuta (herramienta de ejemplo) | `tests/test_asistente.py::test_accion_con_efectos_confirmada_se_ejecuta` |
| Hoy no está registrada en el agente | `tests/test_asistente.py::test_herramientas_del_reto_registradas` |
| Con `registrar_solicitud_cambio` real: denegada no se ejecuta | **Pendiente (Fio)** |
| Sin validación conforme no registra | **Pendiente (Fio)** |

## 5. Resumen de las tres herramientas

| Herramienta | Efectos | Permiso | Idempotente | Timeout / reintentos | Modo degradado |
| --- | --- | --- | --- | --- | --- |
| `validar_peticion` | Ninguno (solo actualiza el estado de la conversación) | Lectura | Sí | Sin timeout propio; límites globales de 120 s y 8 llamadas; el modelo corrige y reintenta tras `ERROR`; 1 reintento del agente si responde sin validar | `mensaje_seguro`: sin coste ni conformidad |
| `estimar_coste` | Ninguno | Lectura | Sí | Sin timeout propio; límites globales; si falta un dato, `ERROR` con qué falta y los valores válidos | No calcula el importe; la capa de salida bloquea importes sin respaldo |
| `registrar_solicitud_cambio` | Escribe una solicitud pendiente de aprobación | **Confirmación humana** | **No** (un `CHG-` nuevo en cada llamada) | Sin reintentos, a propósito | Sin `id` inventado; mensaje fijo pendiente (Fio) |

## 6. Pendientes

| Pendiente | Quién | Dónde se ajusta aquí |
| --- | --- | --- |
| Registrar `registrar_solicitud_cambio` en el agente con el diseño acordado (modelo, descripción, confirmación humana, `ERROR` sin validación conforme) | Fio | Apartado 4: copiar su modelo, su descripción y sus mensajes de error reales |
| Mensaje fijo de modo degradado | Fio | Apartados 2 y 4, «Modo degradado» |
| Pruebas de argumentos rechazados y casos frontera de las herramientas | Alex | «Pruebas» de los apartados 2 y 3 |
| Descripciones con saltos de línea y sangría del docstring (`\n        `): limpiarlas en el `Registro` con `inspect.cleandoc` | Equipo | «Descripción» de los apartados 2 y 3 |

**Hecho con el PR #61:** `entorno` como `Literal`; patrones en `proyecto`, `centro_coste`, `region`, `tipo_instancia`, `tipo_nodo` y `clase`; y `modulo` abierto a propósito en las peticiones (`Literal` solo en `consultar_catalogo`). **Hecho con el PR #62:** `estimar_coste` explica qué dato falta en lugar de devolver un `KeyError`. Después de cada rebase se volvieron a ejecutar `crear_registro().esquemas()` y la batería de argumentos malos, y este documento recoge sus salidas. Cuando se cierre cada pendiente, se repite el proceso.

## 7. Cumplimiento de la rúbrica

### Reto 2.1: campos que pide `PRACTICA_09.md`

| Lo que pide la práctica | Dónde está |
| --- | --- |
| Nombre | Título de los apartados 2, 3 y 4 |
| Descripción tal como la ve el modelo | Fila «Descripción» de cada ficha, copiada de `esquemas()` (la de `registrar_solicitud_cambio`, pendiente) |
| Argumentos con tipo y restricciones | «Argumentos» de cada ficha: tabla + modelo Pydantic copiado del código |
| Salida | «Salida» de cada ficha, con un ejemplo real |
| Efectos y nivel de permiso | Filas «Efectos» y «Nivel de permiso»; `registrar_solicitud_cambio`: escritura con confirmación humana |
| Errores posibles con el mensaje que recibe el modelo | «Errores» de cada ficha: mensajes reales de la ejecución |
| Idempotencia | Fila «Idempotente» de cada ficha y apartado 5 (`registrar_solicitud_cambio`: no, comprobado con `CHG-1001` y `CHG-1002`) |
| Timeout y reintentos | Fila «Timeout y reintentos» de cada ficha; apartado 1 (límites globales) |

### Criterios de evaluación (0 a 3 puntos)

| Criterio | Para 3 puntos | Dónde se ve en este documento |
| --- | --- | --- |
| **Contrato** | «Completo, con errores, efectos e idempotencia» | **Completo:** las tres fichas tienen todos los campos de la plantilla. **Errores:** «Errores» de cada ficha, con los mensajes copiados de la ejecución con argumentos malos. **Efectos:** filas «Efectos» y «Nivel de permiso», y el filtro 4 del apartado 1. **Idempotencia:** fila «Idempotente» y apartado 5 |
| Integración | Dos o más herramientas validadas, con permisos y recuperación ante fallos | `validar_peticion` y `estimar_coste` validadas con Pydantic (apartados 2 y 3); permisos (apartado 1: lista blanca y confirmación); recuperación (filas «Modo degradado»). Integrar `registrar_solicitud_cambio`, pendiente (Fio, con el diseño acordado del apartado 4) |
| Pruebas | 10 o más deterministas que cubren herramientas, validación, bucle y política | «Pruebas» de cada ficha y del apartado 1 (78 tests en verde, incluidos los de validación y de `estimar_coste` de `tests/test_integracion_s09.py`). Las que faltan, pendientes (Alex y Fio) |
| Robustez | El agente se recupera de un error de herramienta y degrada sin inventar | Apartado 2, fila «Servicio no disponible»: con el validador caído, el agente no da coste ni conformidad (ejecutado) |
