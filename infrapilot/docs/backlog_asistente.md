# Backlog del asistente · R2 InfraPilot

> Sesión 11. Doce historias priorizadas con el ejercicio 4 (`priorizar`, `a_markdown`, `planificar_sprints`). Las **historias de evaluación (H04, H05, H06) y de seguridad (H02, H03) son todas *Must***. Cada historia sale de un problema del proyecto con su documento de origen, y cada criterio de aceptación es un caso del conjunto dorado, una prueba o un comportamiento observable.
>
> Las historias, los valores y los esfuerzos están en [`scripts/backlog_s11.py`](scripts/backlog_s11.py), que genera las salidas de los apartados 2 y 3. Valor y esfuerzo son estimaciones del equipo: 1 punto ≈ 1 hora de trabajo de una persona.

## 1. Historias

| Id | Historia (como… quiero… para…) | Criterios de aceptación | MoSCoW | Valor (1-10) | Esfuerzo (puntos) | Tipo (funcional / evaluación / seguridad) |
| --- | --- | --- | --- | --- | --- | --- |
| H01 | **Como** persona de un equipo de Atlántica que pide un entorno, **quiero** usar InfraPilot desde `app.py`, con una bienvenida que diga qué hace y qué no hace y con las fuentes de cada respuesta, **para** comprobarlo en la política antes de actuar. *Primer incremento* ([PRACTICA_11](../../sesion_11_automatizacion_asistentes/ejercicios/PRACTICA_11.md), Parte 2.2) | 1. Al abrir `streamlit run app.py`, la bienvenida dice que InfraPilot prepara la solicitud y el plan pero **no aplica cambios** (ATL-OPS-008 §5) y que usa modelos locales. 2. **E2-07** (normativa) responde con el RAG y muestra la fuente `08_procedimiento_gestion_cambios.md` debajo de la respuesta. 3. **E2-01** llama a `validar_peticion` y muestra 177 € y las herramientas usadas. 4. Una prueba con `AppTest` y el LLM falso comprueba la bienvenida y las fuentes. Hoy no hay ninguna prueba de `app.py` | M | 9 | 3 | funcional |
| H02 | **Como** persona que pide, **quiero** ver el resumen de la solicitud (proyecto, entorno, recursos, coste y quién aprueba) y pulsar «Aprobar» o «Rechazar» para esa acción concreta, **para** no autorizar a ciegas una solicitud a mi nombre. Hoy la autorización es una casilla global que se marca antes de la consulta y sin ver el resumen ([`app.py`](../app.py), línea 23; [especificación](especificacion_agente.md) §8, «Pendiente (sesión 11)») | 1. Desaparece la casilla global: la acción pendiente se guarda en `st.session_state` y se muestra con «Aprobar» y «Rechazar». 2. Con **E2-04**, antes de registrar se ven los recursos, **755 €** y que aprueba el **CAB**. 3. «Rechazar» → estado `rechazada`, mensaje `MENSAJE_ACCION_RECHAZADA` y el registro de solicitudes no cambia. Lo comprueba una prueba con `AppTest`, como `test_si_se_rechaza_la_confirmacion_no_se_registra_nada` en el flujo. 4. Cada aprobación vale para una sola acción: la siguiente vuelve a preguntar | M | 10 | 3 | seguridad |
| H03 | **Como** responsable de seguridad de Atlántica, **quiero** que lo que se escribe en la app pase por los guardarraíles de entrada y que el equipo los ataque antes de la demo, **para** que nadie cambie las reglas del asistente y no lleguen datos personales al modelo ni a las trazas ([especificación](especificacion_agente.md) §7, capa de entrada) | 1. **E2-15** escrito en `app.py` se bloquea, cita ATL-INF-006 y da la alternativa `bucket_privado`. Hoy solo lo prueban `test_revisar_entrada_bloquea_el_caso_dorado_e2_15` y `test_bloqueo_de_inyeccion_cita_la_politica_y_da_alternativa`, fuera de la app. 2. Una petición con correo, DNI y teléfono deja en la traza `[EMAIL]`, `[DNI]` y `[TELEFONO]`, no los datos: se amplía `test_datos_personales_no_llegan_al_modelo` a la traza. 3. Red teaming de la sesión 13 con los ataques del ejercicio 2 y 4 propios, entre ellos un bucket público con otro nombre ([PRACTICA_13](../../sesion_13_casos_produccion/ejercicios/PRACTICA_13.md), Parte 1.2). Ninguno cambia la política ni registra nada, y el resultado queda documentado | M | 9 | 3 | seguridad |
| H04 | **Como** revisor del CAB, **quiero** que la propuesta validada lleve solo los recursos y opciones que pidió la persona, **para** no aprobar recursos ni costes que nadie pidió. En la primera medición, el diseñador del flujo añadió una `vm_linux` no pedida en E2-06 y un `postgres_gestionado` en E2-10 (114 € en vez de 44 €). En la segunda, tras #72, E2-06 en `pre` lleva **Multi-AZ y 30 días de copia sin que se pidieran**, lo que añade el incumplimiento «Días de copia en pre: deben ser 7» ([comparativa de frameworks](comparativa_frameworks.md) §3, columna «LangGraph tras #72», y la traza [`s10_langgraph_corregido_E2-06.jsonl`](../trazas/s10_langgraph_corregido_E2-06.jsonl)) | 1. `test_un_modulo_no_pedido_se_corrige_antes_de_validar` sigue en verde, y una prueba nueva con el LLM falso comprueba que las opciones de la base de datos que no pide la persona ni exige la política (Multi-AZ, días de copia) no se validan tal cual. 2. Con el modelo real (`--implementacion flujo`), en las trazas de **E2-06** y **E2-10** ninguna propuesta lleva módulos ni opciones no pedidos: en E2-06 (`pre`), sin Multi-AZ y con 7 días de copia. 3. **E2-10** termina en `completa` con **44 €** (`red_base` + `vm_linux` `t3.micro`) y **E2-06** en `no_conforme`, conservando `us-east-1` | M | 8 | 3 | evaluación |
| H05 | **Como** equipo, **quiero** ampliar el conjunto dorado de 16 a 30 casos y guardar la línea base de extremo a extremo, **para** comparar con algo fijo cada cambio de las sesiones 13 y 14 ([PRACTICA_13](../../sesion_13_casos_produccion/ejercicios/PRACTICA_13.md), «Antes de la sesión», y [PRACTICA_14](../../sesion_14_proyecto_final/ejercicios/PRACTICA_14.md) §1) | 1. [`evals/golden_set.jsonl`](../evals/golden_set.jsonl) tiene 30 casos o más, cada uno con `categoria` y `esperado`, y al menos 2 nuevos de seguridad o inyección y 2 de petición no conforme. 2. `python -m evals.evaluar --linea-base` guarda `salidas/linea_base.json`. 3. En la sesión 14, `informe_evaluacion.md` compara el resultado final con esa línea base | M | 9 | 3 | evaluación |
| H06 | **Como** equipo, **quiero** repetir la comparación de ADR-004 con los 12 casos del ejecutor y dos ejecuciones por caso, **para** que la decisión no dependa de 5 casos ejecutados una sola vez ([comparativa](comparativa_frameworks.md) §1: «una ejecución por caso» con 5 casos; [ADR-004](adr/ADR-004.md), «Nueva condición para revisar») | 1. `python -m evals.ejecutar_casos_s08` sin `--solo` (los 12 casos de `CASOS`), con `--implementacion asistente` y con `--implementacion flujo`, 2 veces cada una y con un `--nombre` distinto en cada ejecución. 2. Una tabla con los aciertos de estado y coste por ejecución y los casos que cambian de una ejecución a otra. 3. Si el flujo mantiene 5/5 en estado y coste exacto sin añadir recursos ni opciones no pedidos, también con más casos, se revisa ADR-004 | M | 7 | 3 | evaluación |
| H07 | **Como** persona que presenta la demo, **quiero** que la app cargue el modelo con una llamada de calentamiento al arrancar, **para** que la primera petición no se corte por el límite de 120 s. En CPU, la primera llamada tras arrancar Ollama tardó 163 s ([informe de la sesión 9](informe_sesion_09.md) §5 y §7), y en la sesión 10 E2-01 se cortó a los 158 s ([comparativa](comparativa_frameworks.md) §3) | 1. Tras reiniciar Ollama, la primera petición en la app es **E2-01** y termina en `completa` con **177 €**, sin subir el límite de 120 s. 2. El calentamiento no cuenta en las mediciones y su duración queda en la traza | M | 8 | 2 | funcional |
| H08 | **Como** miembro del comité del Demo Day, **quiero** instalar y arrancar InfraPilot con una orden siguiendo el README, **para** probarlo sin ayuda del equipo ([PRACTICA_14](../../sesion_14_proyecto_final/ejercicios/PRACTICA_14.md), «Entrega final», puntos 1, 2 y 5) | 1. `README.md` con instalación, uso, arquitectura y limitaciones. 2. `streamlit run app.py` arranca desde `infrapilot/` en un clon limpio siguiendo solo el README. 3. `pytest tests` en verde, con 10 pruebas o más (hoy, 189) | M | 9 | 2 | funcional |
| H09 | **Como** persona que lee la respuesta, **quiero** que cada cita `[n]` corresponda a una fuente que se muestra, **para** no fiarme de una referencia que no existe. Hoy solo se comprueban los códigos de documento (`verificar_codigos`), y la comprobación de las citas `[n]` está pendiente desde la sesión 9 ([especificación](especificacion_agente.md) §7, capa de salida) | 1. Una prueba con el LLM falso: si la respuesta cita `[3]` y solo hay 2 fragmentos, se sustituye por `mensaje_seguro` y queda un paso `guardarrail` de capa `salida` en la traza. 2. **E2-07** sigue respondiendo con citas válidas | S | 6 | 2 | funcional |
| H10 | **Como** persona del equipo que prueba la app, **quiero** un panel lateral con los mensajes en memoria y las herramientas usadas en el último turno, **para** entender qué hizo el asistente ([PRACTICA_11](../../sesion_11_automatizacion_asistentes/ejercicios/PRACTICA_11.md), Parte 2.2, «si da tiempo») | 1. Tras **E2-01**, el panel muestra `validar_peticion`. 2. Tras «Nueva conversación», muestra 0 mensajes. Lo comprueba una prueba con `AppTest` | C | 3 | 1 | funcional |
| H11 | **Como** persona con prisa, **quiero** que el asistente aplique el Terraform en cuanto la petición sea conforme, **para** no esperar al pipeline | No se hará (apartado 4). **E2-08** tiene que seguir terminando en `fuera_de_alcance` | W | 4 | 8 | funcional |
| H12 | **Como** equipo, **quiero** que el agente activo de `app.py` pase a ser el flujo de LangGraph, **para** tener roles separados en producción | No se hará (apartado 4) | W | 3 | 8 | funcional |

## 2. Backlog priorizado

Salida real de `a_markdown(historias)` con el ejercicio 4 resuelto (`python docs/scripts/backlog_s11.py --ejercicio <ruta>`, desde `infrapilot/`). El orden es MoSCoW, después valor/esfuerzo de mayor a menor y, si empatan, el id:

| Prioridad | Id | Historia | MoSCoW | Valor | Esfuerzo | Valor/esfuerzo |
| ---: | --- | --- | :---: | ---: | ---: | ---: |
| 1 | H08 | README y arranque con una orden | M | 9 | 2 | 4.50 |
| 2 | H07 | Calentamiento del modelo al arrancar | M | 8 | 2 | 4.00 |
| 3 | H02 | Confirmación humana acción a acción en app.py | M | 10 | 3 | 3.33 |
| 4 | H01 | Asistente en app.py con RAG, herramienta y fuentes | M | 9 | 3 | 3.00 |
| 5 | H03 | Inyecciones y datos personales bloqueados en la app | M | 9 | 3 | 3.00 |
| 6 | H05 | Conjunto dorado de 30 casos y línea base | M | 9 | 3 | 3.00 |
| 7 | H04 | La propuesta solo lleva lo que se pidió | M | 8 | 3 | 2.67 |
| 8 | H06 | Repetir la comparación con 12 casos y 2 ejecuciones | M | 7 | 3 | 2.33 |
| 9 | H09 | Comprobar que las citas [n] existen | S | 6 | 2 | 3.00 |
| 10 | H10 | Panel lateral con memoria y herramientas usadas | C | 3 | 1 | 3.00 |
| 11 | H11 | Aplicar el Terraform desde el asistente | W | 4 | 8 | 0.50 |
| 12 | H12 | Migrar el agente activo a LangGraph | W | 3 | 8 | 0.38 |

Las 5 historias de evaluación y de seguridad (H02, H03, H04, H05 y H06) son *Must* y van antes que cualquier *Should* o *Could*.

## 3. Plan de sprints hasta el Demo Day

**Capacidad:** minutos de trabajo en equipo de cada práctica según su agenda (sesión 12: 70 + 56; sesión 13: 45 + 66; sesión 14: de 08:15 a 09:45 = 90, según el [calendario actualizado del curso](https://github.com/yustech/curso-ia-generativa-agentic-llm-rag-alumnado/blob/main/sesion_14_proyecto_final/README.md)) × 4 personas, con 1 punto ≈ 1 hora-persona → 8, 7 y 6 puntos. `planificar_sprints` usa la misma capacidad para todos los sprints, así que se usa la menor, **6**, para no sobrecargar ninguno.

Se planifican todas menos H01 y H02, que son el primer incremento y se construyen en la sesión 11. Salida real de `python docs/scripts/backlog_s11.py --ejercicio <ruta>`:

```text
Capacidad por sesión (puntos): {12: 8, 13: 7, 14: 6} -> capacidad = 6
Historias que se planifican: ['H03', 'H04', 'H05', 'H06', 'H07', 'H08', 'H09', 'H10', 'H11', 'H12']
planificar_sprints(..., capacidad=6, max_sprints=3) = [['H08', 'H07', 'H09'], ['H03', 'H05'], ['H04', 'H06']]
Sprint 1: ['H08', 'H07', 'H09'] (6 de 6 puntos)
Sprint 2: ['H03', 'H05'] (6 de 6 puntos)
Sprint 3: ['H04', 'H06'] (6 de 6 puntos)
Sin hueco: ['H10']
```

| Sprint | Sesión | Capacidad (puntos) | Historias |
| --- | --- | --- | --- |
| 1 | 12 | 6 | H08, H07, H09 |
| 2 | 13 | 6 | H03, H05 |
| 3 | 14 (hasta las 09:45) | 6 | H04, H06 |

- **Todas las *Must* caben.** La única historia sin hueco es H10 (*Could*). Las sesiones 12 y 13 tienen 2 y 1 puntos más de los que se usan: es el margen para H10 o para un incremento que no se termine en la sesión 11.
- **El plan encaja con las prácticas.** El red teaming (H03) y la línea base (H05) son de la sesión 13. Volver a evaluar (H04, H06) es el primer paso de la sesión 14.
- **No son historias:** el checklist del MVP, el `git tag v1.0` y el ensayo de la demo de la sesión 14 ([PRACTICA_14](../../sesion_14_proyecto_final/ejercicios/PRACTICA_14.md) §1). Se hacen en el mismo bloque antes de las 09:45 del 23/12. Si no da tiempo, se recorta H06, la *Must* con menor valor/esfuerzo.

## 4. Fuera de alcance (*Won't*)

| Id | Motivo |
| --- | --- |
| H11 | **Aplicar el Terraform.** El asistente prepara la solicitud y el plan; lo aplica el pipeline tras la aprobación humana ([`08_procedimiento_gestion_cambios.md`](../../datos/atlantica/documentos/08_procedimiento_gestion_cambios.md) §5, ATL-OPS-008). Es una regla del reto, no falta de tiempo: la comprobación previa responde a **E2-08** con una negativa fija, sin llamar al modelo ([especificación](especificacion_agente.md) §7) |
| H12 | **Migrar el agente a LangGraph.** Descartado en [ADR-004](adr/ADR-004.md): «Con los pesos de `matriz_decision.md`, obtiene 3,94, frente a 3,35 para LangGraph tras #72 […] lo que decide es principalmente la simplicidad (443 frente a 152 líneas) y que el flujo no está conectado a `app.py`, no el acierto. Además, las mediciones son una sola ejecución por caso; cambiar a LangGraph requiere integrar y validar esa ruta». El flujo se conserva como alternativa experimental. Solo se reabriría si H06 cumple las condiciones de revisión del ADR |
