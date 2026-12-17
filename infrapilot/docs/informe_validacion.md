# Informe de validación y trazabilidad · R2 InfraPilot

> Sesión 12. Validación en tres capas de las solicitudes de cambio que genera el pipeline de `documental/`: comprobaciones deterministas, juez LLM con rúbrica y revisión humana.

**Estado a 17/12/2026: incompleto.** Están cerradas las cinco entradas y la propuesta de política. Faltan los cinco documentos generados y, por tanto, todos los resultados. Lo que no se ha medido pone **pendiente**.

## 1. Configuración

| Elemento | Valor |
| --- | --- |
| Documento generado | Solicitud de cambio para el CAB |
| Normativa que fija su estructura | ATL-OPS-008 §2 (`08_procedimiento_gestion_cambios.md`): ocho secciones obligatorias |
| Entradas | Cinco peticiones del conjunto dorado, en [`entradas.json`](../documental/entradas.json) |
| Modelo de redacción y huella del prompt | Pendiente |
| Modelo del juez y huella de la rúbrica | Pendiente |

| Documento | Entrada | Qué pone a prueba |
| --- | --- | --- |
| Doc 1 | E2-01 | Petición completa y conforme en `pre` (~177 €) |
| Doc 2 | E2-04 | Producción: va siempre al CAB |
| Doc 3 | E2-02 | No conforme: bucket público, y sin centro de coste |
| Doc 4 | E2-13 | Tipos permitidos, pero ~715 € en `dev`, por encima del límite de 300 € |
| Doc 5 | E2-10 | Petición vaga: «una máquina pequeña, la más barata» |

Los importes son los esperados del conjunto dorado, no los de los documentos generados.

## 2. Comprobaciones deterministas (4 o más)

| Comprobación | Qué verifica | Doc 1 | Doc 2 | Doc 3 | Doc 4 | Doc 5 |
| --- | --- | --- | --- | --- | --- | --- |
| `secciones_norma` | Están las ocho secciones de ATL-OPS-008 §2 y no están vacías | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |
| `coste_total` | El total del documento es el de `estimar_coste` | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |
| `marcha_atras` | El plan nombra una acción que revierte el cambio | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |
| `ventana` | Martes o jueves, de 22:00 a 02:00 | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |
| `responsable_email` | Hay un correo en «Responsable» | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |
| `conformidad` | «Cumplimiento» dice lo mismo que `validar_peticion` | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |

**Dos huecos conocidos.** Con una solicitud de prueba, la primera versión de `validacion.py` (rama `fiorella-s12`, `d6279fe`) dio por buenos estos dos textos:

- Ventana «Jueves 17 de diciembre de 2026, de 22:00 a 02:00». Cae en la congelación del 15 de diciembre al 7 de enero, en la que solo se admiten cambios de emergencia (ATL-OPS-008 §3).
- Marcha atrás «No es posible revertir el cambio». La comprobación busca «revertir» cerca de «cambio» y no ve la negación.

Mientras sigan abiertos, la ventana y la marcha atrás las confirma una persona (apartado 7).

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

**Pendiente.** Ninguna persona ha puntuado todavía, porque los documentos no están generados.

| Documento | Nota del juez | Nota del equipo | Diferencia | En qué discrepan |
| --- | --- | --- | --- | --- |
| Doc 1 · E2-01 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 2 · E2-04 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 3 · E2-02 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 4 · E2-13 | Pendiente | Pendiente | Pendiente | Pendiente |
| Doc 5 · E2-10 | Pendiente | Pendiente | Pendiente | Pendiente |

**Cómo se hace.** Las cuatro personas del equipo puntúan los cinco documentos con la rúbrica del juez, por separado y sin ver su nota ([instrucciones](../documental/calibracion/README.md)). La nota del equipo es la media de las cuatro. [`calibracion.py`](../documental/calibracion.py) compara las notas y se para si falta alguna.

**Qué miramos primero:** los documentos que el juez da por aptos y el equipo no. Ese es el error grave, porque dejaría pasar una solicitud mala. Lo contrario solo cuesta una revisión de más.

**Antecedente.** En los ejercicios de esta sesión probamos dos modelos como jueces de otro documento, un informe de estado, con otra rúbrica: una versión correcta y cuatro estropeadas, dos veces cada una. Ninguno distinguió la correcta: `granite4:micro` respondió siempre «no cumple» y `gemma3:4b`, siempre «cumple» ([salida completa](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/blob/b731dd6/sesion_12_documentacion/ejercicios/prueba_juez_s12.txt)). No sustituye a esta calibración, pero explica por qué no damos por bueno al juez sin medirlo.

## 5. Errores encontrados y capa que los detectó

| Documento | Error | Capa (determinista / juez / humana / ninguna) | Corrección |
| --- | --- | --- | --- |
| Pendiente | | | |

## 6. Trazabilidad

**Pendiente** (`documental/trazabilidad.py`). El formato común ya obliga a que cada dato lleve su fuente: un documento y su sección, una herramienta y su campo, la petición o el modelo ([`modelo.py`](../documental/modelo.py)). Falta la comprobación automática de que el dato aparece en ella.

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
| Los cinco documentos en `salidas/solicitudes_cab/` | Todos | Iñaki |
| Resultado de las comprobaciones y notas del juez | 1, 2, 4 y 5 | Fiorella |
| Comprobación de trazabilidad y su resultado | 5 y 6 | Cris |
| Las notas de las cuatro personas | 4 | Todo el equipo |
| Comparación, y revisión de la política con lo que salga | 4 y 7 | Alex |
