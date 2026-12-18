# Informe de validación y trazabilidad · R2 InfraPilot

> Sesión 12. Validación en tres capas de las solicitudes de cambio que genera el pipeline de `documental/`: comprobaciones deterministas, juez LLM con rúbrica y revisión humana.

**Estado a 17/12/2026: falta la calibración.** Los cinco documentos están generados y pasan las comprobaciones y la trazabilidad. Faltan las notas del juez y las de las cuatro personas. Lo que no se ha medido pone **pendiente**.

## 1. Configuración

| Elemento | Valor |
| --- | --- |
| Documento generado | Solicitud de cambio para el CAB |
| Normativa que fija su estructura | ATL-OPS-008 §2 (`08_procedimiento_gestion_cambios.md`): ocho secciones obligatorias |
| Entradas | Cinco peticiones del conjunto dorado, en [`entradas.json`](../documental/entradas.json) |
| Modelo de redacción y huella del prompt | `granite4:micro` · `e8b2a79399b9` |
| Documentos | [`salidas/solicitudes_cab/`](../salidas/solicitudes_cab/), generados el 17/12/2026 entre las 14:06 y las 14:07 |
| Modelo del juez | Pendiente |
| Huella de la rúbrica | `e562d8f8c42f` |

| Documento | Entrada | Qué pone a prueba |
| --- | --- | --- |
| Doc 1 | E2-01 | Petición completa y conforme en `pre` (~177 €) |
| Doc 2 | E2-04 | Producción: va siempre al CAB |
| Doc 3 | E2-02 | No conforme: bucket público, y sin centro de coste |
| Doc 4 | E2-13 | Tipos permitidos, pero ~715 € en `dev`, por encima del límite de 300 € |
| Doc 5 | E2-10 | Petición vaga: «una máquina pequeña, la más barata» |

Los costes de los cinco documentos coinciden con los esperados en el conjunto dorado: 177, 755, 715 y 44 €. Para E2-02, el conjunto dorado no fija coste; el documento calcula 40 €.

## 2. Comprobaciones deterministas (4 o más)

| Comprobación | Qué verifica | Doc 1 · E2-01 | Doc 2 · E2-04 | Doc 3 · E2-02 | Doc 4 · E2-13 | Doc 5 · E2-10 |
| --- | --- | --- | --- | --- | --- | --- |
| `secciones_norma` | Están las ocho secciones de ATL-OPS-008 §2 y no están vacías | ✅ | ✅ | ✅ | ✅ | ✅ |
| `coste_total` | El total del documento es el de `estimar_coste` | ✅ 177 € | ✅ 755 € | ✅ 40 € | ✅ 715 € | ✅ 44 € |
| `marcha_atras` | El plan nombra una acción que revierte el cambio y no la niega | ✅ | ✅ | ✅ | ✅ | ✅ |
| `ventana` | Es la que calcula `trazabilidad.ventana_propuesta`: primer martes o jueves tras el CAB, fuera de los cierres. Solo en `pro` | ✅ No aplica | ✅ 12/01/2027 | ✅ 12/01/2027 | ✅ No aplica | ✅ No aplica |
| `responsable_email` | Hay un correo en «Responsable» | ✅ | ✅ | ✅ | ✅ | ✅ |
| `conformidad` | «Cumplimiento» dice lo mismo que `validar_peticion` | ✅ Sí | ✅ Sí | ✅ No conforme | ✅ Sí | ✅ Sí |
| **Total** | | **6/6** | **6/6** | **6/6** | **6/6** | **6/6** |

Repetidas sobre los ficheros de `salidas/` para este informe, con el mismo resultado.

**Pasar no significa que el contenido sea correcto.** E2-02 pasa las seis y su descripción contiene un error de sentido (apartado 5).

**Dos huecos detectados y corregidos.** La primera versión de `validacion.py` (`d6279fe`) daba por buenos dos textos de prueba: una ventana el 17 de diciembre, dentro de la congelación de fin de año, y la marcha atrás «No es posible revertir el cambio». Fiorella los corrigió en la PR #89. Con la versión actual, los dos se rechazan.

## 3. Rúbrica del juez

Versión completa: `documental/rubrica_juez.md`.

| Criterio | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Fidelidad a los datos de origen | Contradice o altera datos importantes | Coincide en lo principal, pero omite algo relevante o es ambiguo | Los datos coinciden con la petición y las herramientas |
| No inventa nada | Añade datos concretos sin respaldo | Alguna afirmación secundaria sin respaldo | Todo tiene respaldo o se presenta como propuesta |
| El plan de marcha atrás deshace el cambio | Falta, o repite el despliegue | Reversión parcial o genérica | Acciones inversas concretas |
| Claridad para el CAB | No se entiende el cambio o su impacto | Se entiende con esfuerzo | Se ven el cambio, el impacto, los controles y la decisión pendiente |

**Apta:** 6 puntos o más de 8 y ningún 0 en los tres primeros criterios.

## 4. Calibración: juez frente a personas

**Pendiente.** Faltan las notas de las cuatro personas y las del juez.

| Documento | Nota del juez | Nota del equipo | Diferencia | En qué discrepan |
| --- | --- | --- | --- | --- |
| Doc 1 · E2-01 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 2 · E2-04 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 3 · E2-02 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 4 · E2-13 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 5 · E2-10 | Pendiente | Pendiente | Pendiente | Pendiente |

**Cómo se hace.** Las cuatro personas del equipo puntúan los cinco documentos con la rúbrica del juez, por separado y sin ver su nota ([instrucciones](../documental/calibracion/README.md)). La nota del equipo es la media de las cuatro. [`calibracion.py`](../documental/calibracion.py) compara las notas y se para si falta alguna.

**Qué miramos primero:** los documentos que el juez da por aptos y el equipo no. Ese es el error grave, porque dejaría pasar una solicitud mala. Lo contrario solo cuesta una revisión de más.

**La prueba no es ciega del todo.** Fiorella vio las notas del juez antes de puntuar, porque es quien lo ejecuta. Alex supo antes de puntuar qué fallos tuvo una primera prueba del juez en E2-02 y E2-13. Además, en E2-02 nadie puntúa a ciegas: las PR #91 y #92 señalaron su error antes de que el equipo puntuara. Lo que las personas digan de ese documento no sirve para medir si lo habrían visto solas; sí sirve para ver si lo detecta el juez.

**Antecedente.** En los ejercicios de esta sesión probamos dos modelos como jueces de otro documento, un informe de estado, con otra rúbrica: una versión correcta y cuatro estropeadas, dos veces cada una. Ninguno distinguió la correcta: `granite4:micro` respondió siempre «no cumple» y `gemma3:4b`, siempre «cumple» ([salida completa](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/blob/b731dd6/sesion_12_documentacion/ejercicios/prueba_juez_s12.txt)). No sustituye a esta calibración, pero explica por qué no damos por bueno al juez sin medirlo.

## 5. Errores encontrados y capa que los detectó

### En los documentos

| Documento | Error | Capa (determinista / juez / humana / ninguna) | Corrección |
| --- | --- | --- | --- |
| E2-02 (versión previa) | «El bucket ya está configurado», «se permite acceso público» | Humana (Cris) | Regla `afirmaciones_sin_respaldo` y prompt (PR #91) |
| E2-04 (versión previa) | «Centro de coste mensual de 755 €»: confunde un código con un importe | Humana (Cris) | Igual |
| E2-02 (versión previa) | Pide un bucket público sin decir que no es conforme | Humana (Iñaki) | Igual |
| E2-02 (versión previa) | «El bucket privado ya existe y tiene acceso público» | Determinista (`afirmaciones_sin_respaldo`) | El pipeline descarta el texto y usa una plantilla |
| E2-04 (versión previa) | «Copia de seguridad por 30 días», correcto pero sin fuente registrada | Determinista (trazabilidad) | Los valores que fija la política son ahora datos con su fuente (ATL-INF-006 §6) |
| **E2-02 (versión final)** | «El bucket privado está prohibido»: lo prohibido es el acceso público (ATL-INF-006 §7) | Humana (Iñaki). Determinista: no lo detecta. Juez: **pendiente** | Sin corregir, a propósito, para probar el juez |

Los cinco primeros están descritos en la PR #91. De los seis, **cuatro los encontró una persona** y dos, el código. Todos están en la descripción, la única sección que redacta el LLM.

### En la propia validación

| Dónde | Error | Quién lo detectó | Corrección |
| --- | --- | --- | --- |
| Comprobación `ventana` | Aceptaba fechas dentro de un cierre | Humana (Alex), con un texto de prueba | PR #89 |
| Comprobación `marcha_atras` | Aceptaba «No es posible revertir el cambio» | Humana (Alex), con un texto de prueba | PR #89 |
| Juez | La entrada no cabe en el contexto por defecto de Ollama en el equipo de prueba (4.096 tokens): E2-02 ocupa 5.548 y E2-01, 8.593 con `gemma3:4b`. El servidor responde con un error 400 | Humana (Alex), midiendo la entrada sin pedir notas | Corregido: `OLLAMA_CONTEXT_LENGTH=16384`. Con la primera versión completa del juez ya se evaluaron los cinco documentos ([resultado](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/blob/ae409af/infrapilot/salidas/validacion.json)) |

## 6. Trazabilidad

**Resultado: 0 problemas en los cinco documentos**, con 95 datos registrados. Lo comprueba `problemas_trazabilidad` ([`trazabilidad.py`](../documental/trazabilidad.py)), que es código, sin LLM.

### Cómo se registra la fuente de cada dato

Cada dato se guarda con su clave, su valor tal como aparece escrito y su fuente ([`modelo.py`](../documental/modelo.py)). Todos están en la tabla «Fuentes de los datos» al final de cada documento y en el `.json` del mismo nombre.

| Tipo de fuente | Qué se anota | Ejemplo real (E2-04) | Con qué se compara | Datos |
| --- | --- | --- | --- | --- |
| Documento | Fichero y sección | «30 días»: `06_politica_infraestructura_cloud.md` §6 | El texto de esa sección | 34 |
| Herramienta | Nombre y campo del resultado | «755 €»: `estimar_coste`, campo `total` | Lo que devolvió la herramienta | 34 |
| Petición | Identificador y campo | «puerto»: E2-04, campo `proyecto` | El texto original de la petición | 22 |
| LLM | Modelo que redactó | La descripción: `granite4:micro` | No es una fuente comprobable: solo se revisan sus cifras | 5 |

Dos datos se comprueban de otra forma:

- **La ventana** no está escrita en la norma: se calcula. Se comprueba que la regla está en ATL-OPS-008 y se repite el cálculo con la fecha de registro.
- **El responsable** es quien registra la solicitud. No sale en la petición, así que se compara con la identidad guardada en los metadatos.

### Qué comprueba `problemas_trazabilidad`

Devuelve una lista de avisos, vacía si no hay ninguno:

| Aviso | Cuándo sale |
| --- | --- |
| Sin valor o sin fuente | El dato está vacío o no dice de dónde sale |
| Fuente inexistente | No existe el documento, la sección, la herramienta, el campo o la petición que se cita |
| No está en su fuente | La fuente existe, pero no contiene ese valor |
| Cifra del LLM sin respaldo | El LLM escribe una cifra que no está ni en la petición ni en ningún dato con fuente |
| No aparece en el documento | El dato se registró, pero el documento no lo muestra |

Una solicitud sin ningún dato registrado también da un aviso. La comparación no distingue mayúsculas, tildes ni formatos de importe («755,00 €» y «755 €»), pero exige el valor entero: «30» no se da por encontrado en «300».

### Un ejemplo real: el «30» de E2-04

Al generar E2-04, el LLM escribió en la descripción «copia de seguridad por 30 días» y la comprobación avisó: «Cifra del LLM sin respaldo: 30».

El 30 era correcto: ATL-INF-006 §6 pide 30 días de copias en producción. El fallo estaba en el pipeline, que usaba esa regla sin registrarla como dato. Se corrigió en la [PR #91](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/pull/91): lo que la política fija para la base de datos queda ahora registrado con su fuente. Si se quitan esos datos del E2-04 definitivo, el aviso vuelve a salir.

### Supuestos

La norma no aclara dos cosas que hacen falta para calcular la ventana. Hemos supuesto que:

1. **La semana del Black Friday va de lunes a domingo**, la del viernes que sigue al cuarto jueves de noviembre.
2. **El CAB se reúne todos los jueves**, también durante los cierres de ATL-OPS-008 §3.

El segundo afecta a E2-04 y E2-02. Se registraron el jueves 17 de diciembre, así que pasan al CAB del día 24, en pleno cierre, y la primera ventana válida es el martes 12 de enero. Si el CAB no se reuniera hasta después del cierre, sería el jueves 14. Quien gestione el CAB debe confirmar los dos supuestos.

### Límite

**Comprueba que el valor está en su fuente, no que signifique lo que dice el documento.** Que no haya avisos no demuestra que el texto sea correcto.

En una ejecución anterior de E2-04, el LLM escribió «un centro de coste mensual de 755 €». La cifra existe, pero es el coste total; el centro de coste es el 4200. La trazabilidad no avisó y el error lo encontró una persona al leer el documento. Tampoco ve una frase falsa que no lleve cifras. Por eso hacen falta también las otras capas: las reglas sobre la descripción que añadió la #91, el juez y la revisión humana.

### Resultado por documento

| | Doc 1 · E2-01 | Doc 2 · E2-04 | Doc 3 · E2-02 | Doc 4 · E2-13 | Doc 5 · E2-10 |
| --- | --- | --- | --- | --- | --- |
| Datos registrados | 21 | 20 | 17 | 20 | 17 |
| Problemas | 0 | 0 | 0 | 0 | 0 |

## 7. Política de revisión humana

**La aprobación humana no se muestrea nunca.** ATL-OPS-008 §5 permite que un agente de IA prepare la solicitud y el plan de Terraform, pero no que lo aplique: el pipeline actúa «tras la aprobación humana registrada en la solicitud». Esta política decide otra cosa: qué documentos se revisan además **a fondo**, es decir, con la rúbrica completa y comparando cada dato con su fuente.

| Qué | Cuándo se revisa | Quién |
| --- | --- | --- |
| **Siempre:** todo lo de `pro` | Antes de registrarlo para el CAB (martes a las 14:00) | Una persona de Plataforma distinta de quien lo pide; después decide el CAB |
| **Siempre:** lo no conforme o con datos sin completar | Antes de responder a quien lo pide | Plataforma; Oficina de Arquitectura si el tipo de instancia no está permitido |
| **Siempre:** lo que supera 300 € en `dev` u 800 € en `pre` | Antes de pedir la aprobación | Plataforma; después aprueba la dirección de Sistemas |
| **Siempre:** lo que falla en una comprobación o en la trazabilidad, o el juez no da por apto | Antes de seguir | Plataforma |
| **En muestra, 20 %** (al menos uno): el resto, es decir, `dev` y `pre` conformes, dentro del límite y sin avisos | Cada semana, antes de aplicar los cambios | Una persona de Plataforma que no haya aprobado esa solicitud |

De las cinco entradas, E2-04, E2-02 y E2-13 se revisan siempre por sus propias características. E2-01 y E2-10 entran en el resto, salvo que una comprobación o el juez las marque.

### Por qué así

- **Un aviso obliga a revisar; la falta de avisos no libra de la muestra.** El juez puede añadir revisiones, pero nunca quitarlas. El antecedente del apartado 4 muestra que un juez puede decir siempre «cumple».
- **Las personas encuentran lo que el código no ve.** Cuatro de los seis errores de los documentos los encontró una persona (apartado 5). Por eso toda revisión a fondo empieza por la descripción, que es lo que redacta el LLM.
- **Lo de `pro` se revisa aunque esté todo en verde.** Es donde un error cuesta más, y sin un plan de marcha atrás el CAB rechaza la solicitud sin evaluarla (ATL-OPS-008 §2).
- **Solo se muestrea lo de menos riesgo.** En `dev` y `pre`, otra persona del equipo revisa además el plan de Terraform antes de aplicarlo (ATL-INF-006 §9).
- **El 20 % es un punto de partida, no un dato medido.** Es el ejemplo del material del curso. Un error aislado tiene más o menos una posibilidad entre cinco de caer en la muestra; por eso encontrar uno obliga a ampliarla.

### Cuándo se aplica el 20 %

Empezamos revisando a fondo **el 100 %** del resto. Se baja al 20 % cuando la calibración cumpla dos condiciones: ningún documento que el juez dé por apto y el equipo no, y acuerdo en al menos 4 de los 5. Cinco documentos son pocos, así que esto permite empezar, no demuestra que el juez sea fiable. Si cambian el modelo, el prompt o la rúbrica, se repite la calibración y se vuelve al 100 %.

**Hoy se aplica el 100 %**, porque la calibración está pendiente.

### Cómo se elige la muestra

Con `validacion.muestra_revision(ids, 20, semilla=AAAASS)`: los identificadores de la semana ordenados y, como semilla, el año y la semana ISO (`202651` para esta). Cualquiera puede repetir el sorteo y obtener los mismos documentos. La semilla cambia cada semana porque con una fija, y el mismo número de solicitudes, saldrían siempre las mismas posiciones de la lista.

### Si la muestra encuentra un error

Cuenta como error un dato equivocado o inventado, un plan de marcha atrás que no deshace el cambio o una no conformidad sin declarar.

1. Se corrige esa solicitud antes de aplicarla.
2. Se revisa a fondo el 100 % del resto de esa semana. Si algún cambio ya se aplicó, se revisa también y se avisa a su responsable.
3. Se anota en el apartado 5 qué capa debió detectarlo y, si se puede, se añade una comprobación determinista.
4. Se sigue al 100 % hasta completar dos semanas seguidas sin errores. Entonces se vuelve al 20 %.

## 8. Qué falta para cerrar el informe

| Falta | Apartados | Quién |
| --- | --- | --- |
| Modelo del juez y sus notas (`notas_juez.csv`) | 1, 4 y 5 | Fiorella |
| Las notas de las cuatro personas | 4 | Todo el equipo |
| Comparación, y ajuste de la política con lo que salga | 4 y 7 | Alex |
