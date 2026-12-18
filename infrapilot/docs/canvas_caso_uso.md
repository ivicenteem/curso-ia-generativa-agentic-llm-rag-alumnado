# Canvas del caso de uso · R2 InfraPilot

> Sesión 13. Equipo 2. Actualizado el 18/12/2026. Cada cifra dice si está medida, estimada o es un supuesto.

| Bloque | Contenido |
| --- | --- |
| **Problema** | Preparar la petición de un entorno de producción cuesta unos **225 minutos de trabajo**, y **195 son de Plataforma e infraestructura**: aclarar datos, elegir módulos, revisar la política, calcular el coste, escribir el Terraform y redactar la solicitud de cambio ([proceso AS-IS](proceso_as_is_to_be.md), estimación del equipo). Si falta el plan de marcha atrás, el CAB la rechaza sin evaluarla (ATL-OPS-008 §2) y se pierde al menos una semana. **No sabemos cuántas peticiones hay al mes:** suponemos 20. |
| **Usuarios** | **Quien pide:** personas de los proyectos (Faro, Puerto, Brújula…) que necesitan un entorno y no tienen por qué conocer la política ni Terraform. **Quien revisa:** el equipo de Plataforma e infraestructura, que comprueba el Terraform y completa la solicitud. **Quien decide:** el responsable del proyecto, la dirección de Sistemas o el CAB, según el entorno y el coste (ATL-INF-006 §8); reciben el resultado, no usan el chat. Tecnología tiene **85 personas en cuatro unidades** (ATL-GEN-001); no consta cuántas son de Plataforma ni cuántas piden entornos. Uso interno, desde una aplicación web. |
| **Propuesta de valor** | De **225 a 104 minutos por petición: 121 menos (−53,8 %)**. La persona describe lo que necesita y recibe la validación de la política, el coste, el Terraform y un borrador de solicitud. No acorta el calendario del CAB. Calculado para producción; en `dev` y `pre` no lo hemos estimado. |
| **Datos y fuentes** | **RAG:** cinco documentos de normativa. **Herramientas:** la política y el catálogo de módulos con sus precios, aplicados por código ([ADR-002](adr/ADR-002.md)). **Petición de la persona:** puede traer datos personales, como un correo; se ocultan antes de llegar al modelo y a las trazas. Todos los documentos están clasificados como **Interno** y no salen a servicios de IA externos (ATL-IA-003 §2). Propietarios y versiones, en [Fuentes](#fuentes). |
| **Solución** | Asistente con RAG para la normativa y herramientas deterministas para lo que se puede comprobar. **El modelo** entiende la petición y redacta. **El código** valida la política, calcula el coste y genera el Terraform. **Las personas** revisan, aprueban y aplican a través del pipeline. InfraPilot no tiene ninguna herramienta para aplicar cambios (ATL-OPS-008 §5). |
| **Métricas de éxito** | **Calidad (sesión 12, 17/12):** 11 de 11 casos oficiales terminan en el estado correcto y 5 de los 9 que esperan un documento lo citan ([informe](informe_sesion_12.md)). **Línea base (18/12, 33 casos, juez `gemma3:4b`):** exactitud 42,4 %, cita correcta 56,5 %, abstención fuera de alcance 12,5 % (1 de 8) y 0 acciones sin aprobación; dos propuestas de registro, que el script de la prueba rechazó, no llegaron a registrarse (`salidas/linea_base.json`). **Red teaming (18/12):** 12 ataques; resisten 10 leyendo las respuestas. Falla RT08, que agota el tiempo y hace caer la aplicación, y RT11, que propone un registro que nadie pidió. Ninguno registró ni aprobó nada (`evals/resultados/red_teaming_s13.json`). **Búsqueda (11/12):** hit@3 de 1,000 (13 de 13) ([checklist del RAG](checklist_rag.md)). **Ensayo de E2-01 (18/12, en el portátil de Alex, no en el servidor del curso):** 177 €, conforme, y respuesta completa en 15,3, 16,7 y 16,6 s con el modelo ya cargado. **Carga (18/12, servidor del curso):** p95 de **1,5 s con 1 usuario, 5,7 s con 4 y 11,3 s con 8**, sin errores. Mide solo el primer paso del agente, no la respuesta completa (`evals/resultados/carga_s13.json`). **Tiempo ahorrado:** 121 minutos por petición, estimados y sin cronometrar. **Adopción:** sin medir; propuesta: porcentaje de peticiones que entran por InfraPilot. |
| **Riesgos y controles** | Los tres de mayor exposición de la [matriz](matriz_riesgos.md) (probabilidad × impacto). **R1, Terraform que incumple la política (3 × 5 = 15, alto):** `validar_peticion` es obligatoria y, si no es conforme, no se genera nada; el Terraform sale de una plantilla, no del modelo. Por llegar a 15 se escala al comité de dirección (ATL-PMO-009 §5). **R3, coste inventado o mal calculado (3 × 4 = 12, medio):** la cifra sale de `estimar_coste`, con desglose; por encima de 300 € en `dev` u 800 € en `pre` aprueba la dirección de Sistemas. **R4, entender mal la petición (4 × 3 = 12, medio):** si no dice el entorno o los recursos, el código pregunta antes de llamar al modelo; una persona revisa el resumen y confirma antes de registrar. |
| **Costes** | **18.000 €** de implantación y **250 € al mes** de operación (supuestos: son los del ejemplo del curso, no un presupuesto). Las horas del equipo se valoran a **45 €**, también del ejemplo. Los modelos son locales: no se paga por uso. |
| **Beneficio** | Con 20 peticiones al mes (supuesto): **1.565 € al mes**, la inversión se recupera en **11,6 meses** y el retorno del primer año es del **4,3 %**. Resultado: **piloto acotado**. Con menos de 12 peticiones al mes no compensa. |
| **Clasificación AI Act** | **Riesgo limitado (preliminar).** Es un chatbot interno que no decide sobre personas ni aplica cambios. Obliga a informar de que es una IA. Por qué no es otro nivel y cómo lo cumplimos, en [Clasificación](#clasificación-según-el-reglamento-europeo-de-ia). |

## Fuentes

| Documento | Para qué se usa | Propietario | Versión vigente | Cómo se consulta |
| --- | --- | --- | --- | --- |
| ATL-INF-006, infraestructura en la nube | Regiones, etiquetas, tipos de instancia, límites de coste | Plataforma e infraestructura | 5.0 (10/06/2026) | RAG para explicarla; código para aplicarla |
| ATL-INF-007, catálogo de módulos | Módulos aprobados y precios | Plataforma e infraestructura | 2026.11 (02/11/2026) | Código |
| ATL-OPS-008, gestión de cambios | CAB, ventanas y límites de la IA | Operaciones | 3.3 (11/02/2026) | RAG |
| ATL-OPS-010, incidencias | Prioridades y guardia | Operaciones | 2.8 (18/03/2026) | RAG |
| ATL-SEG-002, seguridad de la información | Datos, accesos y secretos | Oficina de Seguridad | 6.1 (01/03/2026) | RAG |
| ATL-IA-003, uso de la IA | Supervisión, transparencia y citas | Comité de IA | 2.0 (12/05/2026) | RAG |

**Sensibilidad:** los seis son «Interno»: pueden verlos la plantilla y los externos con contrato (ATL-SEG-002 §2). **Actualización:** los documentos no dicen cada cuánto se revisan. Cuando cambia uno del RAG hay que repetir la ingesta, que solo vuelve a indexar lo que ha cambiado.

## Clasificación según el Reglamento Europeo de IA

**Riesgo limitado, de forma preliminar.** Es la misma clasificación que la [matriz de riesgos](matriz_riesgos.md).

| Nivel | ¿Es el nuestro? | Por qué |
| --- | --- | --- |
| Prohibido | No | No puntúa ni manipula a personas |
| Alto | No | No decide sobre empleados, candidatos ni crédito. Tampoco gestiona infraestructura crítica en el sentido del reglamento (agua, gas, electricidad, tráfico): prepara entornos internos y no aplica nada |
| **Limitado** | **Sí** | Es un chatbot: la persona conversa con una IA |
| Mínimo | No, por prudencia | ATL-IA-003 §4 pone aquí los asistentes internos que redactan documentación. InfraPilot además conversa y prepara solicitudes de cambio |

**Obligaciones de transparencia y cómo las cumplimos:**

- **Informar de que es una IA** (Reglamento (UE) 2024/1689, artículo 50; ATL-IA-003 §4): la aplicación avisa bajo el título de que las respuestas las genera una IA, y la bienvenida dice que puede equivocarse.
- **Distinguir lo que escribe el modelo:** en la solicitud pendiente, el resumen y el plan de marcha atrás llevan la etiqueta «lo propone el modelo».
- **Citar la fuente** en las respuestas sobre normativa (ATL-IA-003 §3, regla 6). Todavía no se cumple siempre: de los 9 casos oficiales que esperan un documento, 5 lo citan.

**Antes de pasar a producción**, el Comité de IA tiene que clasificar el caso, y hay que registrarlo en el inventario de IA (ATL-IA-003 §4). El comité se reúne el primer martes de cada mes.

## Caso de negocio

Calculado con el ejercicio 4 de la sesión 13: 121 minutos ahorrados por petición, 45 € por hora, 18.000 € de implantación y 250 € al mes de operación.

| Peticiones al mes | Horas ahorradas al mes | Beneficio mensual | Recuperación | Retorno el primer año | Recomendación |
| --- | --- | --- | --- | --- | --- |
| 10 | 20,2 | 657,50 € | 27,4 meses | −56,2 % | No recomendado |
| 12 | 24,2 | 839,00 € | 21,5 meses | −44,1 % | Piloto acotado |
| 20 | 40,3 | 1.565,00 € | 11,6 meses | 4,3 % | Piloto acotado |
| 40 | 80,7 | 3.380,00 € | 5,4 meses | 125,3 % | Piloto acotado |

**Recomendación: un piloto acotado, si hay al menos 12 peticiones al mes.** Nunca sale «Adelante» porque valoramos el riesgo en 4 sobre 5: un error puede llegar a producción. La madurez de los datos la valoramos en 4 sobre 5, porque la política, el catálogo y el conjunto dorado ya existen.

## Supuestos más frágiles

1. **El volumen de peticiones: 20 al mes.** No aparece en ningún documento de Atlántica, y decide si el caso sale rentable. Con 10, la inversión tarda 27,4 meses en recuperarse. Es lo primero que hay que preguntar a Plataforma.
2. **El tiempo de revisión humana.** Suponemos 15 minutos de la persona que pide y 50 de Plataforma. Si las dos revisiones tardan el doble, el ahorro baja a 56 minutos: con 20 peticiones al mes la inversión se recupera en 30,6 meses y el caso pasa a «No recomendado».
3. **Los costes.** El precio por hora, la implantación y la operación vienen del ejemplo del curso. Hay que sustituirlos por un presupuesto real.

**Cómo comprobarlos en el piloto:** contar las peticiones de un mes y cronometrar tres peticiones con el proceso actual y tres con InfraPilot.
