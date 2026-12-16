# Sesión 9 · Respuestas de los ejercicios 1 a 3

Ejecutado el 15/12/2026 en local, con `granite4:micro` en Ollama y la API simulada del backlog (`python -m comun.api_backlog --reiniciar --fallos 0.3`).

**Pruebas:** `pytest sesion_09_herramientas_apis -v` → **14 de 14 pasan**.

## Ejercicio 1. Herramientas con contrato validado

**Qué recibe el modelo** (`ejemplos/01_esquema_desde_pydantic.py`). El esquema JSON sale del modelo Pydantic: tipos, `enum` con los 4 estados, `minimum: 1` para el sprint y la descripción de cada campo. Es como una interfaz de Java con anotaciones de Bean Validation, salvo que aquí el mismo modelo sirve de contrato para el LLM y de validador.

**Qué detecta la validación**, antes de ejecutar nada:

| Argumentos que propone el modelo | Resultado |
| --- | --- |
| `{"sprint": 23}` | Válido: `{'estado': None, 'sprint': 23}` |
| `{"estado": "Terminado"}` | No válido: solo admite «Por hacer», «En curso», «En revisión» o «Hecho» |
| `{"sprint": 0}` | No válido: tiene que ser ≥ 1 |
| `{"sprint": "veintitrés"}` | No válido: no es un entero |

**Decisiones de la implementación:**

- **`ejecutar` nunca lanza excepciones.** Herramienta desconocida, JSON inválido, validación fallida o excepción de la función: todo vuelve como `{"ok": false, "error": "..."}`. Así el error llega al modelo como una observación y puede corregirse, en lugar de tumbar el bucle del agente.
- **El error de validación es legible para el modelo:** «Argumentos no válidos: a: Input should be a valid integer…; b: Input should be greater than or equal to 0». Dice qué campo falla y por qué.
- **El decorador con parámetros** es una función que recibe la configuración (modelo, descripción, efectos) y devuelve el decorador real, que registra la función y la devuelve sin cambios.
- **Las herramientas con efectos** lo dicen en la descripción («requiere confirmación humana»), y `con_efectos()` permite al agente saber cuáles necesitan una persona.

## Ejercicio 2. Cliente de API robusto

**Ejecuciones con la API al 30 % de fallos:**

| Ejecución | Intentos para listar el sprint 23 | Resultado |
| --- | ---: | --- |
| 1 | 3 | Absorbió dos 503 seguidos; 4 historias |
| 2 | 1 | Sin fallos; 4 historias |
| 3 | 1 | Sin fallos; 4 historias |

En las tres, `FARO-999` devuelve **404 sin reintentar**: es un error definitivo, y repetir la petición no lo arregla.

**Qué reintenta y qué no:**

| Situación | ¿Reintenta? | Por qué |
| --- | :---: | --- |
| 429, 500, 502, 503, 504 | Sí | Transitorios: el servidor está ocupado o caído un momento |
| Timeout o conexión rechazada (`httpx.TransportError`) | Sí | No hubo respuesta; el código del `ErrorAPI` es `None` |
| 400, 401, 404, 422… | No | Definitivos: la petición está mal o el recurso no existe |
| 2xx que no es JSON (un proxy o un portal Wi-Fi responde en lugar de la API) | No | Se convierte en `ErrorAPI(200, "La respuesta no es JSON")`; así `_peticion` solo lanza `ErrorAPI` y el agente degrada en vez de romper con un `JSONDecodeError`. Lo he comprobado con un `MockTransport` que devuelve HTML |

**Espera exponencial:** 0,5 s, 1 s, 2 s, 4 s y 8 s como máximo. Con 3 reintentos, una API caída cuesta 0,5 + 1 + 2 = 3,5 s de espera más los 4 intentos.

**Lo que observé:**

- La API devuelve el detalle del 404 con comillas dentro del texto: `{"error": "'No existe FARO-999'"}`. Lo he comprobado con `curl`; es cosa de la API simulada, no del cliente.
- **Ojo con reintentar un `PATCH`.** Aquí es seguro porque poner el mismo estado dos veces da el mismo resultado (es idempotente). Con una operación que no lo fuera, como «añade un comentario», un reintento tras un timeout podría duplicarla, porque la primera petición pudo llegar aunque no viéramos la respuesta.

## Ejercicio 3. Agente con dos herramientas y modo degradado

**Con la API arrancada (30 % de fallos)**, 1 min 37 s y 9 peticiones HTTP, reintentos incluidos:

| Pregunta | Respuesta del agente | ¿Correcta? |
| --- | --- | --- |
| ¿Qué historias hay en el sprint 23 y cuántos puntos suman? | FARO-142 (5), FARO-147 (5), FARO-148 (3) y FARO-149 (2): 15 puntos | ✅ Comprobado con la API: 4 historias, suma 15 |
| ¿En qué estado está FARO-141 y quién es responsable? | En revisión; Marta Ríos | ✅ Comprobado con la API |
| ¿Qué pasa con la historia FARO-999? | No existe; la API devolvió un 404 | ✅ No inventa ninguna historia |

Un matiz: la suma (5 + 5 + 3 + 2 = 15) la hizo el modelo, no una herramienta. Ha acertado, pero en la sesión 8 vimos que no siempre lo hace. Para fiarse del total, `listar_historias` debería devolver también la suma de puntos.

**Con la API parada:** las tres preguntas reciben el mensaje degradado («El sistema de seguimiento de proyectos no responde en este momento…»), **sin llamar al modelo**, en 12 s. Son 12 peticiones: 3 preguntas × 4 intentos de `GET /salud`.

**Por qué el modo degradado va antes del modelo.** Si la API no responde, el modelo no tiene datos, y lo único que podría hacer es inventarlos. Comprobar `/salud` en código y responder con un mensaje fijo garantiza que eso no pase. Es la misma idea que en InfraPilot: lo que tiene que cumplirse siempre lo decide el código, no el prompt.

**Mejora posible:** con la API caída, cada pregunta repite los 4 intentos de `/salud`. Recordar durante unos segundos que la API está caída (un *circuit breaker*) evitaría esperar 3,5 s en cada pregunta.
