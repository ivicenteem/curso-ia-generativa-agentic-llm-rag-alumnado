# Pipeline documental (sesión 12)

Extracción estructurada, generación con plantilla y validación (comprobaciones deterministas y juez). La estructura y las cifras salen del código y de las herramientas; el LLM solo redacta. Enunciado completo en `sesion_12_documentacion/ejercicios/PRACTICA_12.md`.

| Reto | Entrada | Documento generado |
| --- | --- | --- |
| R1 · DevAssist | Un fichero de código | Informe de revisión: incumplimientos de la guía (`comprobar_estilo`), pruebas propuestas con su resultado (`ejecutar_pruebas`) y propuesta de refactorización explicada |
| R2 · InfraPilot | Una petición de entorno | Solicitud de cambio para el CAB: resumen, recursos, Terraform (`generar_terraform`), coste (`estimar_coste`), cumplimiento (`validar_peticion`), plan de marcha atrás y ventana propuesta |
| R3 · PMO Copilot | Las actas de la semana y el backlog | Informe de estado semanal con historias propuestas a partir de las acciones (validadas con `problemas_preparacion`) |

Los documentos generados se guardan en `salidas/` con la huella del prompt y el modelo usados.

## Piezas (sesión 12, equipo 2)

| Fichero | Quién | Qué hace |
| --- | --- | --- |
| `modelo.py` | Iñaki | Formato común: `Fuente`, `Dato`, `SolicitudCAB`, las 8 secciones de `08_procedimiento_gestion_cambios.md` §2, `guardar`/`cargar` en `salidas/solicitudes_cab/` y `huella` |
| `generar_solicitud.py` | Iñaki | De la petición a la solicitud: estructura y cifras por código, redacción por el LLM |
| `trazabilidad.py` | Cris | Cada dato con su fuente y comprobación de que aparece en ella |
| `validacion.py` y `rubrica_juez.md` | Fiorella | Comprobaciones deterministas y juez con rúbrica |
| `entradas.json` | Alex | Las 5 peticiones del conjunto dorado que se generan y validan |
