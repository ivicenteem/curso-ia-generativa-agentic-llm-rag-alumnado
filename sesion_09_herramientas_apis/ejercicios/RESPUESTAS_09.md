# Sesión 9 · Respuestas de los ejercicios 1 a 3

Alex · Equipo 2 (InfraPilot). Ejecutado el 16/12/2026 con `granite4:micro` en Ollama. Los 14 tests de la sesión pasan.

## Ejercicio 1. Herramientas con contrato validado

Del mismo modelo Pydantic salen el esquema que ve el LLM y la validación. En `ejemplos/01_esquema_desde_pydantic.py` se acepta `{"sprint": 23}` y se rechazan `"Terminado"` como estado, el sprint `0` y el sprint `"veintitrés"`.

`Registro.ejecutar` no lanza excepciones: una herramienta desconocida, un JSON mal escrito, unos argumentos no válidos o un fallo de la función vuelven al modelo como `{"ok": false, "error": "..."}`. Así el agente no se cae y puede corregirse.

`con_efectos=True` solo marca la herramienta y añade el aviso a su descripción. **No impide ejecutarla**: la confirmación humana hay que exigirla en el código, con la política de la sesión 8.

## Ejercicio 2. Cliente de API robusto

Cuatro ejecuciones seguidas con `--fallos 0.3`. Las cuatro terminaron con el mismo resultado, aunque la API devolvió tres 503:

| Ejecución | Respuestas de la API al pedir FARO-142 | Qué ve quien usa el cliente |
| --- | --- | --- |
| 1 y 2 | 200 | La historia |
| 3 | 503, 503, 200 | La historia, tras esperar 0,5 s y 1 s |
| 4 | 503, 200 | La historia, tras esperar 0,5 s |

- **El 404 de FARO-999 no se reintenta:** hay una sola petición por ejecución, porque repetirla no cambiaría nada.
- **Los reintentos no lo arreglan todo:** con un 30 % de fallos independientes, los cuatro intentos fallan el 0,8 % de las veces (0,3⁴). En ese caso se lanza `ErrorAPI`.
- **`actualizar_estado` se puede reintentar** porque fijar un estado concreto es idempotente. Crear una historia no lo sería: podría duplicarse.

## Ejercicio 3. Agente con dos herramientas y modo degradado

**Con la API arrancada y un 30 % de fallos**, las tres respuestas son correctas según el backlog:

| Pregunta | Herramienta | Respuesta |
| --- | --- | --- |
| Historias y puntos del sprint 23 | `listar_historias` | 4 historias, 15 puntos |
| Estado y responsable de FARO-141 | `consultar_historia` | En revisión, Marta Ríos |
| ¿Qué pasa con FARO-999? | `consultar_historia` | No existe (404); no inventa datos |

Fueron 8 peticiones HTTP. Dos de las tres de FARO-999 recibieron un 503 que el cliente absorbió: el modelo solo vio el 404 final.

La suma de los 15 puntos la hizo el modelo. Esta vez acertó, pero es un cálculo que debería hacer el código.

**¿Qué responde con la API parada?** En las tres preguntas, el mensaje degradado: «El sistema de seguimiento de proyectos no responde en este momento. No puedo darte datos fiables del backlog; vuelve a intentarlo en unos minutos.» No se llama al modelo, así que no puede inventar un estado.

**Limitaciones:**

- **Tarda.** Cada pregunta agota sus 4 intentos contra `/salud`: 12 peticiones y unos 39 s para las tres. Un *circuit breaker* evitaría repetir la espera.
- **La comprobación solo se hace al principio.** Si la API cae después de `/salud`, la herramienta devuelve un error y que no se inventen datos vuelve a depender del modelo.
