# Respuestas de los ejercicios de la sesión 9

## Ejercicio 2. Cliente de API robusto

Arranqué la API con `python -m comun.api_backlog --reiniciar --fallos 0.3` y ejecuté tres veces `s09_ej2_cliente_api.py`:

| Ejecución | Historias del sprint 23 | Intentos | 503 absorbidos | FARO-999 |
| --- | ---: | ---: | ---: | --- |
| 1 | 4 | 2 | 1 | `ErrorAPI: 404 'No existe FARO-999'` |
| 2 | 4 | 1 | 0 | `ErrorAPI: 404 'No existe FARO-999'` |
| 3 | 4 | 2 | 1 | `ErrorAPI: 404 'No existe FARO-999'` |

El 404 es definitivo: el cliente lo devuelve sin reintentarlo. Los intentos contados por el ejercicio corresponden a la consulta de historias del sprint; en las tres ejecuciones, FARO-999 produjo el mismo error 404.
Cada 503 se reintentó tras 0,5 s de espera exponencial y el resultado final fue el mismo.

## Ejercicio 3. Agente con dos herramientas y modo degradado

Con la API arrancada con fallos simulados, comprobé los endpoints con `curl`:

| Petición observada | Respuesta |
| --- | --- |
| `GET /salud` | 503, servicio no disponible temporalmente |
| `GET /historias?sprint=23` | 200, cuatro historias |
| `GET /historias/FARO-142` | 503, servicio no disponible temporalmente |
| `GET /historias/FARO-999` | 404, `"'No existe FARO-999'"` |

Después ejecuté el ejercicio. El agente enumeró cuatro elementos del sprint 23 y respondió que sumaban 15 puntos; para FARO-141 indicó estado «En revisión» y responsable Marta Ríos; para FARO-999 informó que no existe y explicó el 404. La ejecución terminó con 6 peticiones HTTP, incluidos reintentos.

Con la API parada, `curl /salud` no pudo conectar. Al volver a ejecutar el ejercicio, las tres preguntas recibieron el mismo mensaje, sin datos del backlog:

> El sistema de seguimiento de proyectos no responde en este momento. No puedo darte datos fiables del backlog; vuelve a intentarlo en unos minutos.

El ejercicio contó 12 peticiones HTTP, incluidos los reintentos. En Windows ejecuté esta prueba con `PYTHONIOENCODING=utf-8` para que la consola pudiera mostrar todos los caracteres de la respuesta del modelo.

## Verificación

`python -m pytest sesion_09_herramientas_apis\tests\test_s09_ejercicios.py -v`: **14 pruebas pasaron**.
