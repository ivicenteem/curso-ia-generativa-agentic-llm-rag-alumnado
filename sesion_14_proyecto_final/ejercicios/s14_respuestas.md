# Sesión 14: respuestas y resultados

Ejecutado el 20/12/2026 en local. Los tests pasan (`pytest sesion_14_proyecto_final -v`: 7 de 7).

## Ejercicio 1. Verificador de la entrega

### Decisiones

- **Huecos de plantilla.** Quitamos antes el código (`CODIGO`): lo que va entre `` ` `` o en un bloque ``` no es un hueco. El recuento de caracteres es el del fichero entero.
- **Conjunto dorado.** Un caso vale si es una línea JSON con `id`, `entrada` y `esperado` no vacíos. Las líneas que no son JSON no cuentan, pero no rompen la comprobación.
- **Pruebas.** Buscamos los `test_*.py` de `tests/` y sus subcarpetas, y contamos con `ast.walk` las funciones `test_*`, también los métodos de las clases. No ejecutamos nada.
- **Secretos.** Saltamos `.venv` y también `.git`, que no es código del equipo. Un `.env` en cualquier subcarpeta también cuenta.

### Ejecución sobre InfraPilot

Sobre `infrapilot/` tal como está en la rama `inaki` (`b3b1f5c`, 20/12/2026), no sobre la copia antigua que hay en esta rama:

```
python sesion_14_proyecto_final/ejercicios/s14_ej1_verificar_entrega.py ../cris-s10/infrapilot
```

| Comprobación | Resultado | Detalle |
| --- | --- | --- |
| documento README.md | ❌ | 4444 caracteres; 2 huecos de plantilla sin rellenar |
| documento docs/ficha_agente.md | ❌ | 1012 caracteres; 13 huecos de plantilla sin rellenar |
| documento docs/canvas_caso_uso.md | ✅ | 9807 caracteres |
| documento docs/propuesta_tecnica.md | ✅ | 14492 caracteres |
| documento docs/plan_validacion.md | ✅ | 20542 caracteres |
| documento docs/informe_evaluacion.md | ❌ | 1092 caracteres; 2 huecos de plantilla sin rellenar |
| conjunto dorado | ✅ | 33 casos válidos |
| pruebas automáticas | ✅ | 230 pruebas |
| sin secretos | ✅ |  |
| existe app.py | ✅ |  |
| existe requirements.txt | ✅ |  |
| existe rag/ | ✅ |  |

Entrega completa: no (3 pendientes)

**Qué queda pendiente:**

| Documento | Huecos | Cuáles |
| --- | --- | --- |
| `README.md` | 2 | La arquitectura y las limitaciones conocidas |
| `docs/ficha_agente.md` | 13 | Está como la plantilla: nombre, versión, modelo, motor, fuentes, datos personales, responsable… |
| `docs/informe_evaluacion.md` | 2 | El título (`<reto>`) y la conclusión: «¿Está listo para un piloto?» |

**Dos lecturas de la salida:**

- **«230 pruebas» no es el número de pruebas que ejecuta pytest.** Con `pytest` pasan 378 (prueba de reproducibilidad sobre `inaki`, `b3b1f5c`), porque varias funciones están parametrizadas y cada caso cuenta aparte. El verificador cuenta funciones, sin ejecutarlas.
- **«Sin secretos» solo mira patrones conocidos.** No encontraría una clave con otro formato, ni una contraseña escrita en un `.txt` o en una traza `.jsonl`, porque esas extensiones no se revisan.
