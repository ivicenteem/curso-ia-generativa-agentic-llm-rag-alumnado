# Respuestas de la sesión 14 · Ejercicio 1: verificador de la entrega

> Alex, equipo 2 (InfraPilot). Ejecutado el 18/12/2026 en mi portátil, con Windows y Python 3.12.

**Resultado:** las 7 pruebas pasan. Al proyecto del equipo le quedan **2 pendientes**: `README.md` y `docs/informe_evaluacion.md`.

## 1. Pruebas

`pytest sesion_14_proyecto_final -v`:

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: (carpeta del repositorio)
configfile: pytest.ini
plugins: anyio-4.16.0, langsmith-0.16.4, platformdirs-4.14.9
collected 7 items

sesion_14_proyecto_final\tests\test_s14_ejercicios.py .......            [100%]

============================== 7 passed in 0.42s ==============================
```

## 2. Decisiones de cada función

| Función | Qué decidí | Por qué |
| --- | --- | --- |
| `comprobar_documentos` | Quito el código antes de buscar huecos, pero cuento los caracteres del texto completo | Un `List<str>` en un ejemplo no es un hueco. El mínimo de 300 se refiere al documento entero |
| `comprobar_golden` | Una línea que no es JSON se salta. Un campo vacío no vale | Una línea rota no debe impedir contar las demás. Un caso con `esperado` vacío no sirve para evaluar |
| `contar_pruebas` | Busco con `ast` en todas las subcarpetas de `tests/` y cuento también las asíncronas y las que están dentro de clases | Pytest también las ejecuta. Con `ast` no hace falta instalar ni ejecutar nada del proyecto |
| `buscar_secretos` | Busco `.env` en cualquier carpeta, no solo en la raíz, y salto `.venv` | Un `.env` dentro de una subcarpeta filtra las claves igual. El detalle da la ruta, nunca el secreto |
| `verificar` | Devuelve todas las filas aunque falle la primera | Así se ve de una vez todo lo pendiente |
| `informe` | La última línea dice si la entrega está completa y cuántas filas fallan | Es lo que se lee primero, y sirve para un pipeline |

**Límites del verificador:**

- Comprueba que los documentos están rellenos, no que lo que dicen sea correcto.
- Cuenta funciones, no casos. En InfraPilot cuenta 230 y pytest ejecuta 378, porque varias pruebas se repiten con datos distintos (`parametrize`).
- No ejecuta las pruebas del proyecto. Que haya 230 no significa que pasen: hay que lanzarlas aparte.
- Solo busca secretos en `.py`, `.md`, `.json`, `.yml` y `.toml`, como pide el enunciado. No mira los `.jsonl` ni el historial de Git.

## 3. Ejecución sobre InfraPilot

Lo ejecuté dos veces sobre una copia limpia del repositorio del equipo, sin el `.env` local. En la carpeta de trabajo de cada persona sí hay un `.env`, y el verificador lo marca aunque Git lo ignore.

### Antes: rama `inaki`, commit `b3b1f5c`

```text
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
```

### Después: rama `alex-s14`, commit `50e9a37`

```text
| Comprobación | Resultado | Detalle |
| --- | --- | --- |
| documento README.md | ❌ | 4444 caracteres; 2 huecos de plantilla sin rellenar |
| documento docs/ficha_agente.md | ✅ | 6822 caracteres |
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

Entrega completa: no (2 pendientes)
```

### Qué falla y por qué

| Fila | Motivo | Estado |
| --- | --- | --- |
| `docs/ficha_agente.md` | Era la plantilla sin rellenar, con 13 huecos | Resuelto en `alex-s14` |
| `README.md` | Los apartados «Arquitectura» y «Limitaciones conocidas» conservan el texto de la plantilla | **Pendiente** |
| `docs/informe_evaluacion.md` | Sigue siendo la plantilla: 2 huecos visibles (título y conclusión) y las tablas vacías | **Pendiente** |

**El verificador se queda corto con `informe_evaluacion.md`:** solo ve los 2 textos entre «<» y «>», no las tablas vacías. Borrar esos dos textos daría un ✅ sin ningún resultado dentro. Hay que leerlo, no solo pasar el verificador.

Antes de etiquetar la `v1.0` hay que volver a ejecutarlo: tiene que decir «Entrega completa: sí».
