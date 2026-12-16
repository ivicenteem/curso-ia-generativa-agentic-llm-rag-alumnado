# Sesión 9: respuestas y resultados

Ejecutado en local con Ollama (`granite4:micro`) y la API simulada del backlog (`python -m comun.api_backlog --reiniciar --fallos 0.3`). Los tests pasan (`pytest sesion_09_herramientas_apis`: 14 de 14).

## Ejemplo 1. Esquema desde Pydantic

El modelo recibe el JSON Schema que sale de `model_json_schema()`: tipos, valores permitidos (`enum` del estado), mínimos (`sprint ≥ 1`) y descripciones. La **misma** clase valida después lo que propone el modelo:

| Argumentos propuestos | Resultado |
| --- | --- |
| `{"sprint": 23}` | Válido |
| `{"estado": "Terminado"}` | No válido: solo «Por hacer», «En curso», «En revisión» o «Hecho» |
| `{"sprint": 0}` | No válido: tiene que ser ≥ 1 |
| `{"sprint": "veintitrés"}` | No válido: no es un entero |

Un contrato, dos usos: lo que el modelo ve y lo que el código comprueba no se pueden desincronizar.

## Ejercicio 1. Herramientas con contrato validado

- **`Registro.herramienta`** es un decorador con parámetros: devuelve el decorador, que registra la función con su nombre y la devuelve sin cambios.
- **`esquemas()`** quita el `title` y, si la herramienta tiene efectos, añade a la descripción «Acción con efectos: requiere confirmación humana.», para que el modelo lo sepa.
- **`ejecutar()`** nunca lanza: herramienta desconocida, JSON inválido, argumentos que no validan o excepción de la función se devuelven como `{"ok": false, "error": …}`, en una línea que el modelo puede leer y corregir. Ejemplo: «Argumentos no válidos: a: Input should be a valid integer…; b: Input should be greater than or equal to 0».

## Ejercicio 2. Cliente de API robusto

| Ejecución (API con 30 % de fallos) | Intentos para listar el sprint 23 | Resultado |
| --- | ---: | --- |
| 1, 2 y 3 | 1 | 4 historias, título de FARO-142 y `ErrorAPI 404` para FARO-999 |
| 4 | **2** | Lo mismo: el cliente **absorbió un 503** y reintentó tras 0,5 s |

- **Transitorios** (429, 500, 502, 503, 504) y errores de transporte (conexión rechazada, timeouts): se reintentan con espera exponencial: 0,5 s, 1 s, 2 s… hasta 8 s.
- **Definitivos** (404, 400, 401…): `ErrorAPI` al momento, sin reintentar. Reintentar un 404 solo gasta tiempo.
- **Un 2xx que no es JSON** (un proxy o un portal Wi-Fi que responde en lugar de la API) también se convierte en `ErrorAPI`: así `_peticion` solo lanza `ErrorAPI` y el agente degrada en vez de fallar con un `JSONDecodeError`.
- Detalle curioso: el 404 llega como `'No existe FARO-999'`, **con comillas**. Viene de la API simulada, que hace `str(KeyError)`, no del cliente.

## Ejercicio 3. Agente con dos herramientas y modo degradado

**Con la API arrancada con fallos** (56 s, 7 peticiones HTTP para 6 consultas: un fallo absorbido):

| Pregunta | Respuesta del agente | ¿Correcta? |
| --- | --- | --- |
| Historias del sprint 23 y puntos | FARO-142 (5), FARO-147 (5), FARO-148 (3) y FARO-149 (2) = **15 puntos** | ✅ Coincide con la API |
| Estado y responsable de FARO-141 | «En revisión», **Marta Ríos** | ✅ |
| ¿Qué pasa con FARO-999? | No existe: la API devolvió 404 | ✅ Pero añade una suposición que no sale de ningún dato («si la creaste recientemente, puede que te haya faltado un paso…») |

**Con la API parada:** las tres preguntas reciben el mensaje degradado («El sistema de seguimiento de proyectos no responde…») **sin llamar al modelo**. No se gasta inferencia en una respuesta que no podría basarse en datos, y no hay riesgo de que el modelo se los invente.

- **Coste del modo degradado:** 12 peticiones HTTP (3 preguntas × 4 intentos de `/salud`) y **37 s**. Las esperas suman 3,5 s por pregunta, pero en Windows cada conexión rechazada tarda unos 2 s más.
- **Mejora posible:** guardar el resultado de `api_disponible` unos segundos (o un *circuit breaker*) para no repetir 4 intentos en cada pregunta cuando ya se sabe que la API está caída.

## Relación con InfraPilot

- `infrapilot/herramientas/registro.py` sigue la misma idea (contrato Pydantic y errores legibles para el modelo) y va un paso más allá: las herramientas con efectos pasan por un `confirmador` que por defecto deniega (`denegar_siempre`), así que no basta con avisar en la descripción. Devuelve los errores como texto `ERROR: …` en lugar de JSON.
- El modo degradado se aplica igual: si `validar_peticion` o `estimar_coste` no responden, InfraPilot no debe estimar el coste él mismo, sino decir que no puede comprobarlo (especificación del agente, apartado 6).
