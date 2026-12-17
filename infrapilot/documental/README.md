# Pipeline documental (sesión 12)

Extracción estructurada, generación con plantilla y validación (comprobaciones deterministas y juez). La estructura y las cifras salen del código y de las herramientas; el LLM solo redacta. Enunciado completo en `sesion_12_documentacion/ejercicios/PRACTICA_12.md`.

| Reto | Entrada | Documento generado |
| --- | --- | --- |
| R1 · DevAssist | Un fichero de código | Informe de revisión: incumplimientos de la guía (`comprobar_estilo`), pruebas propuestas con su resultado (`ejecutar_pruebas`) y propuesta de refactorización explicada |
| R2 · InfraPilot | Una petición de entorno | Solicitud de cambio para el CAB: resumen, recursos, Terraform (`generar_terraform`), coste (`estimar_coste`), cumplimiento (`validar_peticion`), plan de marcha atrás y ventana propuesta |
| R3 · PMO Copilot | Las actas de la semana y el backlog | Informe de estado semanal con historias propuestas a partir de las acciones (validadas con `problemas_preparacion`) |

Los documentos generados se guardan en `salidas/` con la huella del prompt y el modelo usados.

## Uso

Desde `infrapilot/`, con el servidor del modelo en marcha (`.env`, como el resto del proyecto):

```bash
python -m documental.generar_solicitud                    # las 5 peticiones de documental/entradas.json
python -m documental.generar_solicitud --id E2-01 E2-04   # solo esas
python -m documental.generar_solicitud --responsable cris@atlantica.example --salida /tmp/prueba
python -m pytest -q tests/test_generar_solicitud.py       # pruebas con el LLM falso, sin servidor
```

Por cada petición escribe `salidas/solicitudes_cab/<id>.md` (el documento para el CAB) y `<id>.json` (el mismo
documento con cada dato, su fuente y los metadatos: modelo, huella del prompt, fecha de registro, resultados de las
herramientas, correcciones y cómo se redactó). Por consola muestra una línea por petición:

```text
E2-04: conforme=True · total=755 € · redacción=llm · 23.2 s → E2-04.md
```

Quién decide cada cosa en `generar_solicitud.py`:

| Paso | Lo hace | Detalle |
| --- | --- | --- |
| Extraer la petición | LLM + código | El LLM extrae; el código corrige proyecto, entorno, centro de coste, región, módulos que la petición no nombra y la base de datos según ATL-INF-006 §6 (cada corrección queda en `metadatos["correcciones"]`) |
| Validar, costes y Terraform | Herramientas | `validar_peticion`, `estimar_coste` y `generar_terraform` (este, solo si es conforme) |
| Estructura, cifras, plan de marcha atrás, ventana | Código | Las 8 secciones de ATL-OPS-008 §2 más «Recursos y coste», «Cumplimiento» y «Terraform»; la ventana, con `trazabilidad.ventana_propuesta` |
| Descripción | LLM | 2 o 3 frases. Si el LLM falla, escribe un importe sin respaldo o afirma algo que los datos no dicen (`afirmaciones_sin_respaldo`: estado de recursos, qué permite la política, centro de coste como importe, no conforme sin decirlo), se usa una plantilla y el motivo queda en `metadatos["redaccion"]` |

## Piezas (sesión 12, equipo 2)

| Fichero | Quién | Qué hace |
| --- | --- | --- |
| `modelo.py` | Iñaki | Formato común: `Fuente`, `Dato`, `SolicitudCAB`, las 8 secciones de `08_procedimiento_gestion_cambios.md` §2, `guardar`/`cargar` en `salidas/solicitudes_cab/` y `huella` |
| `generar_solicitud.py` | Iñaki | De la petición a la solicitud: estructura y cifras por código, redacción por el LLM |
| `trazabilidad.py` | Cris | Cada dato con su fuente y comprobación de que aparece en ella |
| `validacion.py` y `rubrica_juez.md` | Fiorella | Comprobaciones deterministas y juez con rúbrica |
| `entradas.json` | Alex | Las 5 peticiones del conjunto dorado que se generan y validan |

`validacion.comprobaciones(solicitud, validacion, coste)` comprueba las ocho secciones normativas, el total mensual,
que la marcha atrás revierta el despliegue, la ventana permitida, el correo responsable y la declaración de no
conformidad. `validacion.juzgar(solicitud, datos_origen)` devuelve notas estructuradas de 0 a 2 para los cuatro
criterios de `rubrica_juez.md`, a temperatura 0. Si `JUDGE_MODEL` está configurado, se usa ese modelo; en otro caso,
se intenta elegir uno distinto al redactor cuando el servidor local anuncia alternativas.

La muestra humana reproducible está disponible en `validacion.muestra_revision`. La nota del juez no sustituye la
aprobación del CAB ni la revisión humana de solicitudes no aptas.

Para validar los cinco documentos generados, incluyendo el juez estructurado y las notas de calibración:

```bash
python -m documental.validacion
```

El comando escribe `salidas/validacion.json` (resultados, modelo, tiempos reales, huella de la rúbrica y una muestra
del 20 % con semilla 42) y `documental/calibracion/notas_juez.csv`. La muestra humana previa debe puntuarse por
separado en `notas_fio.csv` sin consultar las notas del juez.
