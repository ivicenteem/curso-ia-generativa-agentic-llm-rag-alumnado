# Sesión 14 · Respuestas del ejercicio 1

Ejecutado el 20/12/2026 en local (Mac Intel). El verificador no usa ningún modelo: solo lee ficheros.

**Pruebas:** `pytest sesion_14_proyecto_final -v` → **7 de 7 pasan**.

## Ejercicio 1. Verificador de la entrega

**Decisiones de la implementación:**

- **`comprobar_documentos`** quita el código antes de buscar huecos: un `List<str>` dentro de un ejemplo no es una plantilla sin rellenar. Un documento falla si no existe, si tiene menos de 300 caracteres o si le queda algún hueco.
- **`comprobar_golden`** se salta las líneas que no son JSON o a las que les falta `id`, `entrada` o `esperado`. No cuentan como caso, pero tampoco paran la revisión. Dice qué tipos faltan, para saber qué casos escribir.
- **`contar_pruebas`** usa `ast`: cuenta las funciones `test_*` sin ejecutarlas, así que no hacen falta ni las dependencias ni el modelo. Un fichero con un error de sintaxis no suma.
- **`buscar_secretos`** devuelve solo el nombre del fichero, nunca el texto encontrado: si no, el propio informe filtraría la clave.
- **`verificar`** junta las 12 comprobaciones e **`informe`** las pinta en una tabla. La última línea sirve para un pipeline.

**Ejecución real** sobre InfraPilot (`python sesion_14_proyecto_final/ejercicios/s14_ej1_verificar_entrega.py <carpeta infrapilot>`):

| Versión revisada | Resultado | Qué falla |
| --- | --- | --- |
| Rama del equipo, más mi rama de la sesión 14 | no (3 pendientes) | `README.md` (2 huecos), `ficha_agente.md` (13) e `informe_evaluacion.md` (2) |
| Rama del equipo, más las PR #104 y #105, unidas en una copia temporal | no (1 pendiente) | `informe_evaluacion.md` (2 huecos) |

El resto pasa en las dos: 33 casos con los cinco tipos, 235 y 230 pruebas, sin secretos, y existen `app.py`, `requirements.txt` y `rag/`.

**Respuestas:**

- **¿Se puede etiquetar ya la `v1.0`?** No. Falta rellenar el informe de evaluación y fusionar las dos PR. Después hay que volver a pasar el verificador sobre la versión exacta que se etiqueta.
- **¿Por qué salen 230 o 235 pruebas y `pytest` dice 378 o 386?** El verificador cuenta funciones. `pytest` cuenta ejecuciones, y una función con `parametrize` se ejecuta varias veces.
- **¿Qué no comprueba?** Que las pruebas pasen, que la app arranque, ni que lo escrito en los documentos sea cierto. «Entrega completa: sí» significa que no falta nada, no que esté bien.
- **Límites de la búsqueda de secretos:** solo conoce tres patrones y mira los ficheros actuales, no el historial de git. Una clave subida y borrada después no se detecta, y habría que cambiarla.
- **Qué añadiría para usarlo en integración continua:** terminar con un código de salida distinto de 0 si hay pendientes. Ahora siempre termina con 0, y un pipeline no se pararía.
