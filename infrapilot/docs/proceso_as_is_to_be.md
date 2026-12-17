# Proceso AS-IS / TO-BE · R2 InfraPilot

> Sesión 11, Práctica 11 (parte 1). Autor: Alex. Proceso modelado con `Proceso` y `Paso` del ejercicio 1. El TO-BE no tiene avisos: `avisos(to_be) == []`.
>
> Los dos procesos están en [`scripts/proceso_s11.py`](scripts/proceso_s11.py). Todas las salidas de este documento son las de ese script.

**Resultado:** el trabajo por petición bajaría de **225 a 104 minutos (−53,8 %)**, con 3 controles humanos y sin que InfraPilot aplique nada. Es una **estimación**: los minutos de trabajo de las personas son supuestos nuestros (apartado 5), porque los documentos de Atlántica no dan ninguno.

## 1. Proceso

| Elemento | Valor |
| --- | --- |
| Proceso | Petición de un entorno nuevo de **producción** (`pro`). Es un cambio «Normal», así que lo aprueba el CAB (ATL-OPS-008 §1; ATL-INF-006 §8) |
| Desde / hasta | Desde que una persona de un proyecto pide el entorno hasta que la solicitud queda aprobada en el CAB. La ejecución queda fuera |
| Caso de referencia | E2-04 del [conjunto dorado](../evals/golden_set.jsonl): entorno de producción para `puerto`, con clúster de 3 nodos `m6i.large` y base de datos |
| Quién lo hace hoy | La persona del proyecto pide; Plataforma e infraestructura prepara la solicitud (supuesto 2); el CAB decide |
| Fuentes de las reglas | [ATL-OPS-008](../../datos/atlantica/documentos/08_procedimiento_gestion_cambios.md), gestión de cambios, y [ATL-INF-006](../../datos/atlantica/documentos/06_politica_infraestructura_cloud.md), política de infraestructura |
| Fuentes de los tiempos (documentos, experiencia) | Pasos de personas: supuestos declarados. Pasos de InfraPilot: trazas del equipo, redondeadas al alza. Espera hasta el CAB: calculada con ATL-OPS-008 §2 |

Los minutos son de **trabajo**, no de calendario. La espera se cuenta aparte, al final del apartado 4.

## 2. AS-IS

| Paso | Responsable | Tipo (manual / automatico / ia / control_humano) | Minutos | Regla que lo exige | Fuente de los minutos |
| --- | --- | --- | --- | --- | --- |
| 1. Pedir el entorno por escrito | Persona del proyecto | manual | 15 | ATL-INF-006 §3 (entorno) y §4 (proyecto, centro de coste y responsable) | Supuesto 3 |
| 2. Aclarar los datos que faltan | Plataforma e infraestructura | manual | 20 | ATL-INF-006 §4: sin las cuatro etiquetas, el recurso no es conforme | Supuesto 3 |
| 3. Elegir módulos y tamaños del catálogo | Plataforma e infraestructura | manual | 30 | ATL-INF-006 §1 (módulos aprobados), §5 (tipos de instancia) y §6 (base de datos) | Supuesto 3 |
| 4. Revisar política y etiquetas | Plataforma e infraestructura | manual + control_humano | 25 | ATL-INF-006 §2 (regiones), §4 (etiquetas), §5, §6 (Multi-AZ y 30 días de copia en `pro`) y §7 (nada público) | Supuesto 3 |
| 5. Calcular el coste y ver quién aprueba | Plataforma e infraestructura | manual | 15 | ATL-INF-006 §8: límites por entorno; `pro` siempre pasa por el CAB | Supuesto 3 |
| 6. Escribir el Terraform | Plataforma e infraestructura | manual | 60 | ATL-INF-006 §1: toda la infraestructura se define con Terraform, no a mano | Supuesto 3 |
| 7. Redactar la solicitud de cambio | Plataforma e infraestructura | manual | 40 | ATL-OPS-008 §2: ocho apartados, incluido el plan de marcha atrás; sin él se rechaza sin evaluarla | Supuesto 3: 5 min por apartado |
| 8. Registrar la solicitud | Plataforma e infraestructura | manual | 5 | ATL-OPS-008 §2: antes del martes a las 14:00 | Supuesto 3 |
| 9. Evaluar y aprobar la solicitud | CAB | manual + control_humano | 15 | ATL-OPS-008 §1 y §2 (jueves a las 10:00); ATL-INF-006 §8 y §9 | Supuesto 3 |

```mermaid
flowchart LR
    P1["Pedir el entorno por escrito · Persona del proyecto · 15 min"]
    P2["Aclarar los datos que faltan · Plataforma e infraestructura · 20 min"]
    P3["Elegir módulos y tamaños del catálogo · Plataforma e infraestructura · 30 min"]
    P4["Revisar política y etiquetas · Plataforma e infraestructura · 25 min ✋"]
    P5["Calcular el coste y ver quién aprueba · Plataforma e infraestructura · 15 min"]
    P6["Escribir el Terraform · Plataforma e infraestructura · 60 min"]
    P7["Redactar la solicitud de cambio · Plataforma e infraestructura · 40 min"]
    P8["Registrar la solicitud · Plataforma e infraestructura · 5 min"]
    P9["Evaluar y aprobar la solicitud · CAB · 15 min ✋"]
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7
    P7 --> P8
    P8 --> P9
```

El símbolo ✋ marca los controles humanos.

### Qué cambia según la petición

El diagrama sigue el caso de `pro`. Estas reglas valen igual con y sin InfraPilot:

| Situación | Quién aprueba o qué ocurre | Regla |
| --- | --- | --- |
| `dev` hasta 300 € al mes o `pre` hasta 800 € | El responsable del proyecto. No pasa por el CAB | ATL-INF-006 §8 |
| `dev` o `pre` por encima de esos importes | La dirección de Sistemas | ATL-INF-006 §8 |
| `pro`, cueste lo que cueste | El CAB | ATL-INF-006 §8 |
| Tipo de instancia fuera de la lista (por ejemplo, con GPU) | Necesita la aprobación de la Oficina de Arquitectura | ATL-INF-006 §5 |
| Solicitud sin plan de marcha atrás | Se rechaza sin evaluarla | ATL-OPS-008 §2 |

### Después de la aprobación (fuera de este proceso)

- **La ejecución la hace siempre el pipeline**, tras la aprobación humana registrada en la solicitud. Un agente de IA no puede aplicar el cambio (ATL-OPS-008 §5).
- **Ventanas de cambio:** martes y jueves de 22:00 a 02:00. Del 15 de diciembre al 7 de enero y en la semana del Black Friday solo se admiten cambios de emergencia (ATL-OPS-008 §3).

## 3. TO-BE con el asistente

| Paso | Responsable | Tipo (manual / automatico / ia / control_humano) | Minutos | Qué ocurre | Fuente de los minutos |
| --- | --- | --- | --- | --- | --- |
| 1. Escribir la petición y dar los datos que falten | Persona del proyecto | manual | 20 | Escribe en texto libre. Si falta el entorno, los recursos o el centro de coste, InfraPilot lo pregunta y no lo supone | Supuesto 4: los 15 min de hoy más 5 para contestar |
| 2. Interpretar la petición | InfraPilot | ia | 1 | El modelo traduce el texto a módulos del catálogo | Medido: 43 s |
| 3. Validar la política y estimar el coste | `validar_peticion` | automatico | 1 | El código decide si cumple ATL-INF-006, calcula el coste e indica quién aprueba. El modelo no interviene | Medido: menos de 1 s |
| 4. Redactar resumen y plan de marcha atrás | InfraPilot | ia | 1 | El modelo prepara los dos textos de la solicitud | Medido: 27 s |
| 5. Revisar validación, coste y solicitud, y confirmar | Persona del proyecto | manual + control_humano | 15 | Comprueba que es lo que pidió. Si no confirma, no se registra nada | Supuesto 1 |
| 6. Generar el Terraform y registrar la solicitud | `registrar_solicitud_cambio` | automatico | 1 | El Terraform sale de una plantilla, no del modelo. La solicitud queda en `pendiente_aprobacion` | Código sin modelo, redondeado a 1 min |
| 7. Revisar el Terraform y completar la solicitud | Plataforma e infraestructura | manual + control_humano | 50 | Añade lo que InfraPilot no rellena, antes del martes a las 14:00 (ATL-OPS-008 §2) | Supuesto 5 |
| 8. Evaluar y aprobar la solicitud | CAB | manual + control_humano | 15 | Igual que hoy. InfraPilot no sustituye al CAB | Igual que en el AS-IS |

```mermaid
flowchart LR
    P1["Escribir la petición y dar los datos que falten · Persona del proyecto · 20 min"]
    P2(["Interpretar la petición · InfraPilot · 1 min"])
    P3[["Validar la política y estimar el coste · validar_peticion · 1 min"]]
    P4(["Redactar resumen y plan de marcha atrás · InfraPilot · 1 min"])
    P5["Revisar validación, coste y solicitud, y confirmar · Persona del proyecto · 15 min ✋"]
    P6[["Generar el Terraform y registrar la solicitud · registrar_solicitud_cambio · 1 min"]]
    P7["Revisar el Terraform y completar la solicitud · Plataforma e infraestructura · 50 min ✋"]
    P8["Evaluar y aprobar la solicitud · CAB · 15 min ✋"]
    P1 --> P2
    P2 --> P3
    P3 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> P7
    P7 --> P8
```

Avisos del TO-BE: **ninguno**. Salida real:

```text
>>> avisos(to_be)
[]
```

Los dos pasos de IA tienen después tres controles humanos, y todos los hace una persona.

**Qué no hace InfraPilot:** no aplica Terraform, no aprueba nada y no rellena toda la solicitud. De los ocho apartados que exige ATL-OPS-008 §2, prepara dos: la descripción y el plan de marcha atrás.

### Qué funciona hoy y qué falta

- **La secuencia completa (pasos 2 a 6) existe en [`agente/flujo.py`](../agente/flujo.py).** El 16/12/2026 ejecutamos el caso E2-04 tres veces, confirmando el registro en un fichero de prueba. Las tres registraron una solicitud pendiente, con 755 € (trazas [1](../trazas/s11_flujo_E2-04_registro_1.jsonl), [2](../trazas/s11_flujo_E2-04_registro_2.jsonl), [3](../trazas/s11_flujo_E2-04_registro_3.jsonl)).
- **La aplicación ([`app.py`](../app.py), rama `inaki-s11`) ya la ofrece desde la sesión 11.** Usa `agente/asistente.py` ([ADR-004](adr/ADR-004.md)). Enseña los recursos, el coste (755 €), que aprueba el CAB, el resumen y el plan de marcha atrás, y después pide «Aprobar» o «Rechazar».
  - **Prueba con el modelo real (16/12/2026):** E2-04, pedido con «Registra la solicitud de cambio.», validó y propuso el registro las dos veces, en 138 s y 104 s. Con «Rechazar» no se registró nada; con «Aprobar» se registró `CHG-1001` ([traza](../trazas/app_s11.jsonl), líneas 13 a 32).
  - **Antes de ese cambio:** hasta la sesión 10, la persona autorizaba con una casilla *antes* de ver la validación. Con el asistente de entonces, el mismo mensaje falló en nuestras dos pruebas: repitió la misma acción, el control de bucles lo paró y no validó ni registró nada (trazas [1](../trazas/s11_asistente_E2-04_registro_1.jsonl) y [2](../trazas/s11_asistente_E2-04_registro_2.jsonl)).
- **El paso 5 ya se cumple en `app.py`:** la persona ve juntos la validación, el coste, el resumen y el plan, y decide después. El [servidor MCP](../mcp/README.md) también lo hace así.

## 4. Comparación

| Antes (min) | Después (min) | Ahorro (min) | Ahorro (%) | Pasos de IA | Controles humanos |
| --- | --- | --- | --- | --- | --- |
| 225 | 104 | 121 | 53.8 | 2 | 3 |

```text
>>> comparar(as_is, to_be)
{'antes': 225, 'despues': 104, 'ahorro_minutos': 121, 'ahorro_porcentaje': 53.8, 'pasos_ia': 2, 'controles_humanos': 3}
```

**De dónde sale el ahorro:** de no hacer a mano la elección de módulos, la revisión de la política, el cálculo del coste y el Terraform. Solo el 3,8 % del tiempo del TO-BE es automático o de IA. El resto es trabajo humano, sobre todo de revisión:

```text
>>> porcentaje_automatizado(as_is), porcentaje_automatizado(to_be)
(0.0, 3.8)
```

**Si los supuestos del TO-BE fallan:**

| Escenario | Después (min) | Ahorro (min) | Ahorro (%) |
| --- | --- | --- | --- |
| Base | 104 | 121 | 53.8 |
| La persona tarda el doble en revisar (30 min) | 119 | 106 | 47.1 |
| Las dos revisiones tardan el doble (30 y 100 min) | 169 | 56 | 24.9 |
| InfraPilot falla y hay que volver al proceso actual | 263 | -38 | -16.9 |

El último escenario puede ocurrir: con los cinco casos del [ADR-004](adr/ADR-004.md), el agente que usa la aplicación falló uno. El flujo, en su última medición, acertó el estado y el coste de los cinco, aunque en uno añadió opciones que nadie había pedido.

**La espera de calendario no cambia.** Entre el cierre del martes a las 14:00 y el CAB del jueves a las 10:00 hay **44 horas** como mínimo (ATL-OPS-008 §2). Si la solicitud llega tarde, espera una semana más. InfraPilot ayuda a llegar a tiempo, pero no acorta ese plazo.

## 5. Supuestos

1. **Tiempo de revisión humana del TO-BE: 15 minutos.** No está medido. Sale de cuatro comprobaciones de unos 4 minutos: que los recursos son los pedidos; que la validación y las etiquetas son correctas; que el coste y quién aprueba tienen sentido; y que el resumen y el plan de marcha atrás se entienden y sirven. No puede ser 0, porque el modelo se equivoca: en dos de las tres ejecuciones del flujo, el plan decía «Eliminar músculos de cluster_k8s» en vez de «módulos» (trazas [1](../trazas/s11_flujo_E2-04_registro_1.jsonl) y [3](../trazas/s11_flujo_E2-04_registro_3.jsonl)).
2. **Quién prepara hoy la solicitud.** Los documentos no lo dicen. Suponemos que es Plataforma e infraestructura, porque lleva la nube pública ([ATL-GEN-001](../../datos/atlantica/documentos/01_presentacion_empresa.md)) y es propietaria de la política y del catálogo.
3. **Minutos del AS-IS.** Son una estimación del equipo para una petición del tamaño de E2-04 (tres módulos), sin cronometrar a nadie. Los del CAB son lo que dura el punto en la reunión, sin multiplicar por asistentes. Suponemos que las pruebas en preproducción ya están hechas y que el CAB aprueba a la primera.
4. **Escribir la petición cuesta 5 minutos más con InfraPilot.** La persona responde a las preguntas que hoy resuelve Plataforma en el paso 2. El asistente no recuerda el mensaje anterior, así que hay que volver a enviar la petición completa.
5. **Revisión de Plataforma: 50 minutos.** Son 20 para revisar el Terraform y 30 para completar seis de los ocho apartados, a los mismos 5 minutos del AS-IS: motivo, sistemas afectados, plan de despliegue, pruebas, ventana y responsable. El responsable cuenta porque la aplicación lo toma de un campo de texto, sin comprobar la identidad ni que sea un correo, como pide ATL-INF-006 §4.
6. **Tiempos de InfraPilot.** Salen de la traza [`s10_langgraph_E2-04`](../trazas/s10_langgraph_E2-04.jsonl), con `granite4:micro` en un portátil sin GPU: una sola ejecución, redondeada a 1 minuto por paso. En otro equipo cambiarán, pero pesan poco: 4 de los 104 minutos.

**Para sustituir los supuestos por datos:** cronometrar tres peticiones reales en Plataforma y tres revisiones con InfraPilot. La primera cifra que hay que medir es la del supuesto 1.

## Cómo reproducirlo

Desde la raíz del repositorio. El script usa el ejercicio 1 resuelto, que está en `rama_alex_ejercicios`. En Windows, ejecuta antes `$env:PYTHONUTF8=1`:

```bash
git fetch origin rama_alex_ejercicios
python infrapilot/docs/scripts/proceso_s11.py
python infrapilot/docs/scripts/proceso_s11.py --comprobar
```
