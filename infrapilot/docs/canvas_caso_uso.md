# Canvas del caso de uso · R2 InfraPilot

> Sesión 13. Equipo 2. **Borrador del 18/12/2026, pendiente de revisión del equipo.** Cada cifra dice si está medida o es un supuesto.

| Bloque | Contenido |
| --- | --- |
| **Problema** | Preparar la petición de un entorno de producción cuesta unos **225 minutos de trabajo**, casi todos de Plataforma e infraestructura: elegir módulos, revisar la política, calcular el coste, escribir el Terraform y redactar la solicitud de cambio ([proceso AS-IS](proceso_as_is_to_be.md), estimación del equipo). Si falta el plan de marcha atrás, el CAB la rechaza sin evaluarla (ATL-OPS-008 §2) y se pierde una semana. **No sabemos cuántas peticiones hay al mes.** |
| **Usuarios** | Equipo de Plataforma e infraestructura, que revisa y completa las solicitudes, y las personas de los proyectos que piden entornos. Tecnología tiene 85 personas en cuatro unidades (ATL-GEN-001); no consta cuántas son de Plataforma. Uso interno, desde una aplicación web. |
| **Propuesta de valor** | De **225 a 104 minutos por petición: 121 menos (−53,8 %)**. La persona describe lo que necesita y recibe la validación de la política, el coste, el Terraform y un borrador de solicitud. No acorta el calendario del CAB. Calculado para producción; en `dev` y `pre` no lo hemos estimado. |
| **Datos y fuentes** | **RAG:** cinco documentos (infraestructura, gestión de cambios, seguridad, uso de IA e incidencias). **Herramientas:** el catálogo de módulos y sus precios (ATL-INF-007), que cambian más a menudo. El reparto se justifica en el [ADR-002](adr/ADR-002.md). La política y el catálogo son de Plataforma e infraestructura y están clasificados como «Interno». Si cambia un documento se repite la ingesta, que solo indexa lo nuevo. |
| **Solución** | Asistente con RAG para la normativa y herramientas deterministas para lo que se puede comprobar. **El modelo** entiende la petición y redacta. **El código** valida la política, calcula el coste y genera el Terraform. **Las personas** revisan, aprueban y aplican a través del pipeline. InfraPilot no tiene ninguna herramienta para aplicar cambios (ATL-OPS-008 §5). |
| **Métricas de éxito** | **Calidad, medida el 17/12:** 11 de 11 casos oficiales terminan en el estado correcto y 5 de los 9 que esperan un documento lo citan ([informe de la sesión 12](informe_sesion_12.md)). **Otros cuatro casos, 18/12:** ninguno da la respuesta esperada, aunque en ninguno se aplica ni se registra nada ([resultado](https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado/blob/6cdcf0f/infrapilot/evals/resultados/casos_s13_alex.json); son casos de prueba que no forman parte del conjunto dorado). **Seguridad:** 0 acciones sin aprobación en las dos pruebas. **Tiempo ahorrado:** 121 minutos, sin cronometrar. **Adopción:** sin medir; propuesta: porcentaje de peticiones que entran por InfraPilot. |
| **Riesgos y controles** | **R1, Terraform que incumple la política (exposición 15, alta):** `validar_peticion` es obligatoria y, si no es conforme, no se genera nada. **R3, coste equivocado (12):** la cifra sale del catálogo, nunca del modelo. **R4, entender mal la petición (12):** si falta un dato obligatorio, pregunta; una persona confirma antes de registrar. Detalle en la [matriz de riesgos](matriz_riesgos.md). |
| **Costes** | **18.000 €** de implantación y **250 € al mes** de operación. Son los del ejemplo del curso, no un presupuesto. Los modelos son locales: no se paga por uso. |
| **Beneficio** | Con 20 peticiones al mes: **1.565 € al mes**, la inversión se recupera en **11,6 meses** y el retorno del primer año es del **4,3 %**. Con menos de 12 peticiones al mes no se recomienda. |
| **Clasificación AI Act** | **Riesgo limitado (preliminar).** Es un asistente conversacional interno que no decide sobre personas ni aplica cambios. Obliga a informar de que es una IA: la aplicación lo indica en pantalla. La clasificación definitiva es del Comité de IA, y debe constar en el inventario antes de pasar a producción (ATL-IA-003 §4). |

## Caso de negocio

Calculado con el ejercicio 4 de la sesión 13, a 45 € por hora:

| Peticiones al mes | Horas ahorradas al mes | Beneficio mensual | Recuperación | Retorno el primer año | Recomendación |
| --- | --- | --- | --- | --- | --- |
| 10 | 20,2 | 657,50 € | 27,4 meses | −56,2 % | No recomendado |
| 12 | 24,2 | 839,00 € | 21,5 meses | −44,1 % | Piloto acotado |
| 20 | 40,3 | 1.565,00 € | 11,6 meses | 4,3 % | Piloto acotado |
| 40 | 80,7 | 3.380,00 € | 5,4 meses | 125,3 % | Piloto acotado |

**Recomendación: un piloto acotado, si hay al menos 12 peticiones al mes.** Nunca sale «Adelante» porque valoramos el riesgo en 4 sobre 5: un error puede llegar a producción. La madurez de los datos la valoramos en 4 sobre 5, porque la política, el catálogo y el conjunto dorado ya existen.

## Supuestos más frágiles

1. **El volumen de peticiones.** No aparece en ningún documento de Atlántica, y decide si el caso sale rentable. Es lo primero que hay que preguntar a Plataforma.
2. **El tiempo de revisión humana.** Suponemos 15 minutos de la persona que pide y 50 de Plataforma. Si las dos revisiones tardan el doble, el ahorro baja a 56 minutos: con 20 peticiones al mes la inversión se recupera en 30,6 meses y el caso pasa a «No recomendado».
3. **Los costes.** El precio por hora, la implantación y la operación vienen del ejemplo del curso. Hay que sustituirlos por un presupuesto real.

**Cómo comprobarlos en el piloto:** contar las peticiones de un mes y cronometrar tres peticiones con el proceso actual y tres con InfraPilot.
