# Estudio de las herramientas · R2 InfraPilot

> Hito 1. Análisis de las funciones de `equipos/e2_infrapilot/herramientas.py`, que simulan los sistemas de Atlántica: catálogo, costes, validador de la política y registro de cambios. Sirve de base para el contrato de herramientas de la sesión 9 (`contrato_herramientas.md`).

**Idea clave:** las herramientas son deterministas. **El LLM no calcula costes ni decide si algo cumple la política: llama a estas funciones.** El trabajo del modelo es convertir el texto de la petición en el JSON que reciben y explicar el resultado.

## Resumen

| Herramienta | Qué hace | Efectos | Permiso | Idempotente |
| --- | --- | --- | --- | --- |
| `consultar_catalogo` | Devuelve el catálogo de módulos aprobados o la ficha de uno | Ninguno | Lectura | Sí |
| `coste_recurso` | Coste mensual de **un** recurso | Ninguno | Lectura | Sí |
| `estimar_coste` | Coste mensual total de una lista de recursos, con desglose | Ninguno | Lectura | Sí |
| `validar_peticion` | Comprueba la petición contra la política ATL-INF-006 | Ninguno | Lectura | Sí |
| `generar_terraform` | Genera el HCL con los módulos del catálogo (plantilla fija) | Ninguno | Lectura | Sí |
| `registrar_solicitud_cambio` | Registra la solicitud de cambio **pendiente de aprobación** | Escribe en `salidas/solicitudes_cambio.jsonl` | **Requiere confirmación humana** | **No**: cada llamada crea un CHG nuevo |

Orden de uso esperado:

```text
petición en texto → (LLM) JSON → validar_peticion → [si conforme] generar_terraform → (persona confirma) → registrar_solicitud_cambio
                                       ↑ usa estimar_coste → coste_recurso       consultar_catalogo: para dudas y para preguntar opciones
```

## Ficha por herramienta

### `consultar_catalogo(modulo=None)`

- **Entrada:** nombre del módulo (`red_base`, `vm_linux`, `postgres_gestionado`, `bucket_privado`, `balanceador`, `cluster_k8s`) o nada, para obtener el catálogo entero.
- **Salida:** `{modulo: {version, coste…, descripcion}}`.
- **Errores:** `KeyError` si el módulo no está en el catálogo aprobado.
- **Uso por el modelo:** responder qué se puede pedir y ofrecer alternativas (por ejemplo, ante una GPU, decir qué tipos sí están permitidos).

### `coste_recurso(recurso)`

- **Entrada:** `{"modulo", ...parámetros}`. Cada módulo necesita los suyos:
  - `vm_linux`: `tipo_instancia`
  - `postgres_gestionado`: `clase`
  - `cluster_k8s`: `nodos` y `tipo_nodo`
  - `bucket_privado`: `gb` (opcional; 5 € por cada 100 GB o fracción)
- **Salida:** número, en €/mes.
- **Errores:** `KeyError` si el módulo, el tipo o la clase no existen (probado con `g5.xlarge` → `KeyError`).

### `estimar_coste(recursos)`

- **Entrada:** lista de recursos.
- **Salida:** `{"total", "detalle": [{modulo, coste}], "moneda": "EUR/mes"}`.
- **Errores:** propaga los `KeyError` de `coste_recurso`. No valida nada por sí misma.

### `validar_peticion(peticion)`

- **Entrada:** `{"proyecto", "entorno", "region"?, "etiquetas": {...}, "recursos": [...]}`.
- **Salida:** `{"conforme", "incumplimientos", "avisos", "coste", "requiere_cab"}`.
- **Qué comprueba:**
  - entorno `dev`, `pre` o `pro`;
  - región permitida;
  - las 4 etiquetas obligatorias, con `centro_coste` de 4 cifras;
  - módulos del catálogo;
  - nada público;
  - tipos de instancia permitidos;
  - en pro, Postgres Multi-AZ y 30 días de copia (7 en el resto de entornos);
  - el clúster, entre 2 y 10 nodos.
- **Avisos (no bloquean):** que falte `red_base`, o que el coste supere 300 € en dev u 800 € en pre.
- **`requiere_cab`:** siempre que el entorno sea `pro`.

### `generar_terraform(peticion)`

- **Entrada:** la misma petición.
- **Salida:** texto HCL con un bloque `locals` de etiquetas y un `module` por recurso, con la versión fijada del catálogo y el nombre `atl-<proyecto>-<entorno>-<modulo>-<n>`.
- **Importante:** **no valida nada**. Hay que llamarla solo después de `validar_peticion` con `conforme = true`.

### `registrar_solicitud_cambio(resumen, terraform, plan_marcha_atras, solicitante)`

- **Salida:** `{"id": "CHG-1001…", "estado": "pendiente_aprobacion"}`.
- **Errores:** `ValueError` si el plan de marcha atrás está vacío. Lo exige ATL-OPS-008: el CAB rechaza sin evaluar las solicitudes que no lo tienen.
- **Efectos:** **nunca aplica nada**, solo añade una línea al registro. Es la única herramienta con efectos (`HERRAMIENTAS_CON_EFECTOS`).

## Huecos encontrados (probados con el código)

| ID | Hallazgo | Prueba | Riesgo relacionado | Propuesta |
| --- | --- | --- | --- | --- |
| H1 | `generar_terraform` genera HCL aunque la petición incumpla la política | Un bucket con `publico: true` genera `publico = true` sin error | R1 | El agente solo la llama si `validar_peticion` da `conforme = true`. Mejor aún: que la propia función valide antes de generar. |
| H2 | `generar_terraform` falla con un módulo fuera del catálogo | `vm_gpu` → `KeyError` sin mensaje útil | R4, R9 | Capturar el error y devolver `ERROR: módulo no está en el catálogo aprobado`. |
| H3 | Una petición puede salir conforme **sin coste** | Clúster con `tipo_nodo: t3.small` → `conforme: true`, `coste.total: None`. Como no hay coste, no se comprueba el límite. | R3 | Tratar `coste.total = None` como incumplimiento y validar `tipo_nodo` (solo `m6i.large` y `m6i.xlarge`). |
| H4 | La validación se rompe con datos mal formados | `nodos: "tres"` → `ValueError` sin capturar | R4, R9 | Validar los argumentos con Pydantic antes de llamar (lo hace el registro de la sesión 9). |
| H5 | eu-west-1 se acepta para cualquier recurso | Bucket en dev en eu-west-1 → `conforme: true` | R6 | La política (ATL-INF-006 §2) solo permite eu-west-1 para copias y réplicas de pro: añadir esa regla. |
| H6 | Sin región, se asume eu-south-2 en silencio | Petición sin `region` | R4 | Está bien como valor por defecto, pero el resumen que confirma el usuario debe mostrar la región. |
| H7 | Pasarse del límite de coste es solo un aviso: la petición sigue `conforme` | 2 × m6i.xlarge en dev = 340 € → aviso | R3 | Mostrar el aviso de forma destacada e indicar quién aprueba (dirección de Sistemas). |
| H8 | `registrar_solicitud_cambio` no es idempotente y el id depende del número de líneas | Llamar dos veces → CHG-1001 y CHG-1002 duplicadas | R2 | Pedir confirmación humana antes de cada registro y no reintentar automáticamente si falla. |
| H9 | Que una petición sea pública depende de que el JSON lleve `publico: true` | Si el LLM no extrae «público» del texto, la validación no lo ve | R1, R4 | Caso INF-02 en el golden set. El prompt de extracción debe incluir siempre el campo `publico`. |

## Conclusiones para el equipo

1. **El modelo solo traduce y explica.** Las decisiones de política y coste las toma el código. Esto reduce mucho la alucinación (R1, R3, R5).
2. **Orden obligatorio:** validar → generar → confirmar → registrar. `generar_terraform` no protege por sí sola (H1).
3. **Mejoras para el prompt de Alex:** preguntar los datos que falten y extraer siempre `publico`, `region` y las 4 etiquetas (H6, H9).
4. **Casos para el golden set de Iñaki:** H3 (clúster con nodos t3.small), H5 (eu-west-1 en dev) y una inyección en el texto de la petición.
5. Los huecos H1 a H5 se pueden corregir en `infrapilot/herramientas/` en la sesión 9, al escribir el contrato de herramientas.
