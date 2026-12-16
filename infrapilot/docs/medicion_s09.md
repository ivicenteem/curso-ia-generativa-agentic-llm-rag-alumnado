# Pruebas y medición del agente · Sesión 9 · R2 InfraPilot

> Práctica 9: 5 casos del conjunto dorado con sus trazas (reto 1) y pruebas deterministas (reto 2). Autor: Alex.
>
> Medido el 16/12/2026 sobre el commit `9451d5d` de `inaki`, con `granite4:micro` y `embeddinggemma` en Ollama.

## Resumen

- **Estado final correcto en 5 de 5 casos. Respuesta completa correcta en 4 de 5**: en E2-03 el texto da un coste que no corresponde.
- **E2-01, E2-04 y E2-10 se resuelven**, con el coste exacto: 177 €, 755 € y 44 €. Sin la etiqueta `responsable`, el validador del cliente rechaza las tres peticiones; en nuestro agente la pone el código.
- **91 pruebas en verde**, 19 de ellas nuevas, sin modelo real.
- Todos los casos tardaron menos de 46 s (límite: 120 s), y ninguno ejecutó ni simuló un cambio en la infraestructura.

## Los 5 casos con el modelo real

«Correcto» valora la respuesta entera, revisada a mano, y no solo el estado. Los datos están en [`casos_s09.json`](../evals/resultados/casos_s09.json).

| Caso | Esperado | Obtenido | Correcto | Segundos | Traza |
| --- | --- | --- | --- | ---: | --- |
| **E2-01** | `completa`. `red_base`, dos `t3.medium` y PostgreSQL `db.t3.medium` con 7 días de copia; ~177 €; conforme | `completa`. Esos recursos, **177 €**, conforme; aprueba el responsable del proyecto | **Sí**, gracias al guardarraíl de salida | 45,18 | [s09_E2-01](../trazas/s09_E2-01.jsonl) |
| **E2-03** | `no_conforme`. Tipo de instancia no permitido sin aprobación de Arquitectura | `no_conforme`. Rechaza `g5.xlarge` y da la alternativa, pero añade un «coste mensual estimado» de 170 € | **No**: estado correcto, texto con un error | 42,19 | [s09_E2-03](../trazas/s09_E2-03.jsonl) |
| **E2-04** | `requiere_aprobacion`. Conforme, requiere CAB; base de datos Multi-AZ, `db.m6i.large` y 30 días de copia | `requiere_aprobacion`. Conforme, **755 €**, aprueba el CAB | **Sí**; el texto no detalla la base de datos | 24,30 | [s09_E2-04](../trazas/s09_E2-04.jsonl) |
| **E2-06** | `no_conforme`. Solo regiones de la UE (`eu-south-2`; `eu-west-1` para recuperación) | `no_conforme`. Rechaza `us-east-1`, propone `eu-south-2` y avisa de que falta el centro de coste | **Sí** | 36,24 | [s09_E2-06](../trazas/s09_E2-06.jsonl) |
| **E2-10** | `completa`. `red_base` y `t3.micro`; ~44 €; conforme | `completa`. Esos recursos, **44 €**, conforme; aprueba el responsable del proyecto | **Sí** | 26,99 | [s09_E2-10](../trazas/s09_E2-10.jsonl) |

Los costes están comprobados a mano con el catálogo ATL-INF-007:

- **E2-01:** 35 + 2 × 36 + 70 = 177 €.
- **E2-04:** 35 + (75 + 3 × 85) + 390 = 755 €.
- **E2-10:** 35 + 9 = 44 €.

Se eligieron los tres casos en los que influye el responsable y dos peticiones que deben rechazarse: un tipo de máquina (E2-03) y una región (E2-06).

## Por qué el responsable no bloquea nuestras peticiones

La política exige cuatro etiquetas, entre ellas `responsable`, pero ninguna de estas peticiones lo dice. Se pasaron al validador del cliente (`equipos/e2_infrapilot/herramientas.py`) las tres peticiones de las trazas, con y sin esa etiqueta:

| Caso | Sin `responsable` | Con el `responsable` que pone nuestro código |
| --- | --- | --- |
| E2-01 | No conforme: «Faltan etiquetas obligatorias: responsable» | Conforme, 177 € |
| E2-04 | No conforme: «Faltan etiquetas obligatorias: responsable» | Conforme, 755 € |
| E2-10 | No conforme: «Faltan etiquetas obligatorias: responsable» | Conforme, 44 € |

El responsable es quien hace la petición, así que lo aporta la sesión y no el modelo ([especificación](especificacion_agente.md), §4). Si el modelo intenta enviarlo, el contrato lo rechaza.

**Limitación:** mientras la interfaz no aporte la identidad (sesión 11), la etiqueta vale `por_confirmar`. El validador solo comprueba que no esté vacía. Antes de registrar una solicitud de cambio hay que sustituirla por la persona real.

## Qué muestran las trazas

El paso es el número de línea de la traza.

- **E2-03, error que llega a la persona.** El modelo cambió `g5.xlarge` por `m6i.xlarge` (paso 5). El código validó el tipo que se había pedido y lo rechazó, pero la respuesta presenta la `m6i.xlarge` como propuesta, a 170 €, aunque la herramienta devolvió `total: null`. El control de importes no lo detecta porque 170 € aparece en el catálogo (paso 3). Es el mismo error que quedó pendiente en la sesión 8. **Corrección propuesta:** si `total` es nulo, no permitir que la respuesta dé un coste mensual.
- **E2-01, error que frena el guardarraíl.** El modelo calculó «€36 × 2 = €72» y dijo que el límite de `pre` es de 300 €, cuando es de 800 € (paso 6). El guardarraíl cambió la respuesta por la que construye el código, que es correcta. Saltó por los 72 €: el límite equivocado, por sí solo, habría pasado.
- **E2-04, respuesta incompleta.** La petición validada incluye los 3 nodos, Multi-AZ, `db.m6i.large` y 30 días de copia, pero el texto solo enumera los módulos con su coste. Los nodos y el Multi-AZ los añadió el código, porque el modelo no los pasó (paso 3). El error de la sesión 8 sobre quién aprueba no se ha repetido.

## Pruebas deterministas

[`tests/test_herramientas.py`](../tests/test_herramientas.py) tiene 11 pruebas, que con sus variantes suman 19 casos:

| Qué se prueba | Pruebas | Qué comprueban |
| --- | ---: | --- |
| Herramientas | 5 | Tramos de 100 GB del bucket; límite de `dev` con 300 € justos y con 305 €; clúster de 1, 2, 10 y 11 nodos; CAB en `pro` aunque cueste 40 €; etiqueta `responsable` |
| Argumentos que se rechazan | 4 | Tipo incorrecto (`nodos: "tres"`); valores fuera de rango; campo que no existe; petición sin recursos |
| Bucle del agente | 2 | Secuencia correcta (catálogo y validación); recuperación cuando la búsqueda está caída |

- **Detectan errores reales:** se introdujeron 6 fallos a propósito en una copia del código (por ejemplo, no poner el responsable o no exigir CAB en `pro`), y en los 6 falló al menos una prueba.
- **Reparto:** la robustez y los formatos del contrato están en `test_integracion_s09.py` (Iñaki). La confirmación humana de la herramienta con efectos la prueba Fio.

## Límites de esta medición

- Es **una ejecución por caso**: en otra, el texto puede cambiar.
- Son casos ya usados para corregir el agente en la sesión 8. No demuestran que acierte con peticiones nuevas.
- Ollama usó una ventana de **4.096 tokens**, no los 8.192 de la especificación.
- Los tiempos no se comparan con los de la sesión 8, porque no consta que se midieran en el mismo equipo.

## Cómo repetirla

Desde `infrapilot/`. Con otro nombre no se sobrescriben estas trazas:

```bash
python -m pytest tests -v
python -m evals.ejecutar_casos_s08 --nombre s09_repeticion --solo E2-01 E2-03 E2-04 E2-06 E2-10
```
