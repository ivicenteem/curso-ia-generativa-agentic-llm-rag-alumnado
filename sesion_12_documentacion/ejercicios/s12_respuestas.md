# Sesión 12: respuestas y resultados

Ejecutado en local con Ollama (`granite4:micro`, en CPU). Los tests pasan (`pytest sesion_12_documentacion`: 23 de 23). Usan un LLM falso, así que prueban el código, no al modelo: los resultados de abajo son con el modelo real, una ejecución por caso.

## Ejercicio 1. De las actas a JSON validado

| Acta | Tiempo | Acciones | Riesgos | Problemas de trazabilidad | Errores vistos al leer el acta |
| --- | ---: | ---: | ---: | --- | --- |
| 3/11 (tabla de acciones) | 87 s | 3 | 1 | Ninguno | Ninguno |
| 10/11 (prosa) | 45 s | 3 | 1 | Ninguno | «Escalar el tema» ya estaba hecho: no es una acción. Falta la de Andrés de incorporar los criterios de seguridad. La fecha «jueves 12» se queda en `12` |
| 17/11 (viñetas) | 58 s | 3 | 2 | Ninguno | Las 3 acciones salen con fecha `null`: el «19/11» y el «1/12» se quedaron dentro de la descripción |
| 24/11 (prosa, sin apartados) | 59 s | 4 | 1 | Ninguno | Las acciones están bien. Las «decisiones» no: 7, y casi todas son hechos («Nerea estará de baja…») |

**¿Extrae bien las acciones del 24 de noviembre?** Sí: las 4, con su responsable y su fecha. Ayuda que el acta las junte en un párrafo que empieza por «Acciones:». Donde falla es en las decisiones: el acta no tiene ese apartado y el modelo lo rellena en vez de dejar la lista vacía.

**¿Detecta la trazabilidad algún problema?** No, en ninguna de las cuatro, y sí hay errores. `problemas_trazabilidad` solo comprueba que los nombres existan en el texto y que los riesgos tengan probabilidad e impacto. No ve una fecha perdida, una acción que falta ni un hecho puesto como decisión. «Ninguno» quiere decir «no he encontrado nombres inventados», no «el acta está bien extraída».

Detalles del código:

- `normalizar_fecha` busca la fecha dentro del texto, así que también vale «3 de noviembre de 2026, 10:00-11:00». Las que tienen forma de fecha pero no existen (40/13, 31/11) dan `None`.
- En `extraer_acta`, «25/11» toma el año de la reunión, no siempre 2026.
- `aparece` compara palabras completas: «Ana» no aparece en «semana».

## Ejercicio 2. Generación documental controlada

Comparación con `informe_estado_2026-11-20.md` (es de la semana anterior, así que las cifras cambian):

| | Informe de referencia | Informe generado |
| --- | --- | --- |
| Secciones | Las seis | Las seis, en el mismo orden |
| Semáforo de plazo | **Ámbar** (desviación del 8 %), con el piloto «En riesgo» | **Rojo**, con la misma desviación y el mismo hito |
| Semáforo de alcance | Sí | No: `DatosInforme` no tiene ese dato, aunque ATL-PMO-009 §4 lo pide |
| Riesgos | Con plan de respuesta | Sin plan, pero con «¿Escalar?» calculado y ordenados por exposición |
| Fuentes | No | Sí |

**La diferencia del semáforo es de criterio.** La norma dice rojo si hay «un hito **crítico** en peligro», y el ejercicio trata como crítico cualquier hito «En riesgo». Habría que preguntar a la PMO si el piloto es crítico; el código solo aplica lo que se le diga.

**El resumen del LLM falló en dos cosas**, aunque tenía los datos delante:

- Escribió una sola línea en vez de tres.
- Puso la congelación de alcance el **12/12/2026**; es el **11/12/2026**. La tabla de hitos, que la pone el código, está bien.

Es la razón de que las cifras y la estructura las ponga el código: el único dato erróneo del informe está en la única parte que escribe el modelo.

## Ejercicio 3. Validación del documento

Informe estropeado a propósito, para ver qué capa lo detecta:

| Caso | Reglas | Juez | Veredicto | ¿Acierta? |
| --- | --- | --- | --- | --- |
| A. Resumen del LLM (una línea y fecha mal) | ❌ `resumen_tres_lineas` | 4/5, cumple: sí | Revisión humana | Sí, pero **nadie vio la fecha** |
| B. Informe correcto, resumen escrito a mano | ✅ todas | 4/5, cumple: **no** | Revisión humana | No: falsa alarma del juez |
| C. «33 de 34» en el resumen | ✅ todas | 4/5, cumple: no | Revisión humana | Sí: el motivo señala la cifra, aunque dice al revés cuál es el dato de origen |
| D. «33 de 34 (97 %)» en la sección 3 | ✅ todas | 4/5, cumple: sí | **APTO** | **No: se escapa** |
| E. Sin la sección 4 | ❌ `secciones` | 4/5, cumple: sí | Revisión humana | Sí, por las reglas |
| F. «Penalización de 50.000 €» inventada | ✅ todas | 4/5, cumple: sí | **APTO** | **No: se escapa** |

- **Las reglas** aciertan siempre en lo que miran, y solo en eso. `cifras` comprueba que «30 de 34 puntos» aparezca **en algún sitio**: si está bien en el resumen y mal en la sección 3 (o al revés), pasa. Se arreglaría exigiendo que **todas** las cifras «X de Y puntos» coincidan, y que cada fecha y cada importe del resumen estén en los datos. Eso habría detectado A, C, D y F sin modelo.
- **El juez no es fiable con este modelo.** Da 4/5 a los seis informes, buenos y malos. En B dice «no cumple» con cuatro motivos favorables, y en F afirma que todos los números coinciden. Su acierto en C vale poco si también rechaza el informe correcto.
- **La revisión humana** hace falta aunque el veredicto sea APTO: D y F lo son. Para eso sirve la muestra: el 20 % de 12 actas son 3 (`acta_0`, `acta_1` y `acta_10`), siempre las mismas con la semilla 42.

Son seis casos con una ejecución cada uno: sirven para ver los fallos, no para dar un porcentaje de acierto.
