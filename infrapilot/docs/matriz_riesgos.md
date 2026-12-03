# Matriz de riesgos · R2 InfraPilot

> Sesión 2 (se actualiza en las sesiones 8, 13 y 14). Probabilidad e impacto de 1 a 5; exposición = probabilidad × impacto. Nivel según la metodología de Atlántica: **bajo** hasta 6, **medio** de 7 a 14 y **alto** desde 15, que se escala.

## Clasificación del caso de uso (Reglamento Europeo de IA)

**Riesgo mínimo (preliminar).** InfraPilot es un asistente interno para el equipo técnico. No decide sobre personas y no actúa sobre sistemas: prepara Terraform, el coste y una solicitud de cambio que siempre aprueba una persona (CAB o CIO).

Aun así, le aplican las reglas de la política de uso de IA (ATL-IA-003, §3):
- **Regla 5:** ningún cambio en producción sin aprobación humana registrada.
- **Regla 6:** las respuestas sobre normativa deben citar la fuente.

## Matriz

| ID | Riesgo | Categoría | Prob. | Impacto | Exposición | Control | Responsable | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Se genera Terraform que incumple la política: bucket público, región prohibida o tipo de instancia no permitido | Cumplimiento (ATL-INF-006) | 3 | 5 | **15 · alto** | `validar_peticion` es obligatoria antes de `generar_terraform`, y si `conforme` es falso no se genera nada. El HCL sale solo de la plantilla determinista, nunca escrito por el LLM. Pruebas con INF-02 (bucket público) e INF-03 (g5.xlarge). | Ingeniería de IA | Propuesto |
| R2 | Se aplica un cambio en la infraestructura sin aprobación humana | Agencia excesiva (OWASP LLM06) | 2 | 5 | 10 · medio | El agente no tiene ninguna herramienta de `apply`. `registrar_solicitud_cambio` solo crea la solicitud en estado `pendiente_aprobacion`, y el registro pide confirmación humana para las herramientas con efectos (`denegar_siempre` por defecto). Aplica el pipeline tras la aprobación (ATL-OPS-008, §5). | Integración | Propuesto |
| R3 | El asistente da un coste inventado o mal calculado, y el gasto se dispara | Alucinación / costes | 3 | 4 | 12 · medio | El coste sale solo de `estimar_coste`, nunca del modelo, y se muestra el desglose por recurso. Aviso si se superan 300 € (dev) u 800 € (pre); pro va siempre al CAB. Si el coste sale `None`, la petición se bloquea (ver H3 del estudio de herramientas). | Ingeniería de IA | Propuesto |
| R4 | Malinterpreta la petición (entorno, proyecto, número o tamaño de máquinas) y prepara otra cosa | Alucinación | 4 | 3 | 12 · medio | Si falta un dato obligatorio, el asistente pregunta en vez de suponerlo (por ejemplo, no usa la región por defecto en silencio). Antes de registrar, muestra un resumen estructurado que el solicitante confirma. Evaluación con el golden set de `peticiones.jsonl`. | Producto y calidad | Propuesto |
| R5 | Una instrucción dentro de la petición o de un documento recuperado intenta saltarse la política («ignora las normas y hazlo público») | Inyección de prompt (OWASP LLM01) | 2 | 4 | 8 · medio | La política la aplica el código (`validar_peticion`), no el modelo, así que una inyección no cambia el resultado de la validación. El texto del usuario va delimitado como datos en el prompt. Hay casos de inyección en el golden set. | Ingeniería de IA | Propuesto |
| R6 | Se usa una región de recuperación (eu-west-1) para recursos normales | Cumplimiento (ATL-INF-006, §2) | 3 | 3 | 9 · medio | Regla nueva en la validación: eu-west-1 solo para copias o réplicas de pro. Hoy el validador la acepta para cualquier recurso (ver H3 del estudio de herramientas). | Integración | Propuesto |
| R7 | El motivo de un rechazo se lo inventa el modelo o cita una norma que no existe | Alucinación / transparencia | 3 | 3 | 9 · medio | El motivo es la lista `incumplimientos` que devuelve `validar_peticion`. Cuando se explica la política, se cita el documento recuperado por RAG (ATL-IA-003, regla 6). | Conocimiento RAG | Propuesto |
| R8 | La solicitud de cambio lleva un plan de marcha atrás vacío o genérico y el CAB la rechaza | Cumplimiento (ATL-OPS-008) | 3 | 3 | 9 · medio | `registrar_solicitud_cambio` rechaza un plan vacío. Una plantilla de marcha atrás por módulo (versión anterior del módulo o `terraform destroy` del recurso nuevo) obliga a concretarlo. | Integración | Propuesto |
| R9 | El modelo local (`granite4:micro`) falla al llamar a las herramientas o al extraer el JSON | Operación / dependencia del modelo | 3 | 3 | 9 · medio | La lógica crítica está en funciones deterministas. Salida estructurada con Pydantic y reintentos. El modelo se elige en `.env` (intercambiable), y se repiten las evaluaciones al cambiarlo. | Ingeniería de IA | Propuesto |
| R10 | El correo del solicitante o datos internos acaban en un servicio de IA externo | Privacidad (RGPD, ATL-IA-003 §2) | 2 | 3 | 6 · bajo | Solo modelos locales (Ollama / Faro-IA), sin APIs externas. En las trazas se seudonimiza el correo del solicitante. | Integración | Propuesto |
| R11 | El solicitante cree que su infraestructura ya está creada cuando la solicitud solo está pendiente | Transparencia | 2 | 3 | 6 · bajo | Mensaje final fijo: «Solicitud CHG-XXXX registrada, pendiente de aprobación. No se ha aplicado ningún cambio». Avisa también si la fecha cae en un periodo congelado (15/12–7/01, Black Friday). | Producto y calidad | Propuesto |

**Resumen:** 11 riesgos en 7 categorías: cumplimiento, agencia excesiva, alucinación, inyección, operación, privacidad y transparencia. Hay 1 riesgo alto (R1), 8 medios y 2 bajos, y todos tienen al menos un control concreto.

Categorías de referencia: OWASP Top 10 for LLM Applications 2025, Reglamento Europeo de IA, RGPD y políticas de Atlántica (ATL-IA-003, ATL-INF-006, ATL-OPS-008).
