# Respuestas de la sesión 14

**Fecha:** 21/12/2026.

## Ejercicio 1. Verificador de la entrega

Implementamos `comprobar_documentos`, `comprobar_golden`, `contar_pruebas` con `ast`, `buscar_secretos`, `verificar` e `informe` en `s14_ej1_verificar_entrega.py`. La salida de la comprobación real del repositorio de equipo está guardada en `salida_verificacion_infrapilot.txt`.

### Pruebas

El comando `pytest sesion_14_proyecto_final -v` no está disponible directamente en el PATH de esta terminal. Ejecutamos la misma suite con el intérprete de Python y configuramos el directorio temporal dentro del repositorio porque el temporal global no permitía acceso:

```text
python -m pytest -p no:cacheprovider --basetemp=.pytest-tmp-s14 sesion_14_proyecto_final -v
============================= test session starts =============================
collected 7 items

sesion_14_proyecto_final\tests\test_s14_ejercicios.py .......            [100%]

============================== 7 passed in 0.21s ==============================
```

### Decisiones

- Quitamos el contenido de código antes de buscar huecos y contamos los huecos restantes con `PATRON_RELLENO`.
- Contamos funciones `test_*` analizando los ficheros Python con `ast`, sin ejecutar los tests desde el verificador.
- El detector de secretos busca `.env` y los patrones definidos en los ficheros con extensiones permitidas, y omite `.venv`.
- Configuramos la salida de consola en UTF‑8 para que Windows pueda imprimir los iconos ✅ y ❌ del informe.
- La ejecución sobre `infrapilot` no declara la entrega completa. El resultado señala ocho pendientes: los seis documentos tienen huecos, el conjunto dorado tiene cinco casos válidos y hay siete pruebas automáticas. Sí pasan la búsqueda de secretos y la existencia de `app.py`, `requirements.txt` y `rag/`.

### Salida real sobre `infrapilot`

```text
| Comprobación | Resultado | Detalle |
| --- | --- | --- |
| documento README.md | ❌ | 2262 caracteres; 2 huecos de plantilla sin rellenar |
| documento docs/ficha_agente.md | ❌ | 1012 caracteres; 13 huecos de plantilla sin rellenar |
| documento docs/canvas_caso_uso.md | ❌ | 1149 caracteres; 13 huecos de plantilla sin rellenar |
| documento docs/propuesta_tecnica.md | ❌ | 1453 caracteres; 4 huecos de plantilla sin rellenar |
| documento docs/plan_validacion.md | ❌ | 1301 caracteres; 3 huecos de plantilla sin rellenar |
| documento docs/informe_evaluacion.md | ❌ | 1092 caracteres; 2 huecos de plantilla sin rellenar |
| conjunto dorado | ❌ | 5 casos válidos |
| pruebas automáticas | ❌ | 7 pruebas |
| sin secretos | ✅ |  |
| existe app.py | ✅ | existe |
| existe requirements.txt | ✅ | existe |
| existe carpeta rag/ | ✅ | existe |

Entrega completa: no (8 pendientes)
```
