# Informe de la sesión 2: IA responsable, riesgos y herramientas

Equipo 2 · R2 InfraPilot · Entregado en `inaki` con los PR #9, #12, #14 y #16. El detalle está en [`matriz_riesgos.md`](matriz_riesgos.md) y [`comparativa_herramientas.md`](comparativa_herramientas.md).

## Resultado en una frase

InfraPilot es de **riesgo limitado** según el Reglamento Europeo de IA. Tiene **13 riesgos identificados, todos con un control y una forma de verificarlo**, y **ningún control depende de que el modelo «se porte bien»** cuando el impacto es alto. Funcionará con **Ollama y `granite4:micro`** en desarrollo, y con **Faro-IA** en producción.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`docs/matriz_riesgos.md`](matriz_riesgos.md) | Cris (#9, #12) e Iñaki (#14, #16) | Clasificación según el Reglamento de IA y 13 riesgos con probabilidad, impacto, control, verificación y responsable. Comprobada con `sin_control` del ejercicio 1 |
| [`docs/comparativa_herramientas.md`](comparativa_herramientas.md) | Medidas de los cuatro; redacción de Iñaki (#14) | Ollama, LM Studio, Colibri y la nube con 7 criterios, y 3 modelos con 5 preguntas del reto |
| [`docs/estudio_herramientas.md`](estudio_herramientas.md) | Cris (#9) | Análisis de las funciones simuladas de `herramientas.py` (Hito 1) |

## 1. Clasificación según el Reglamento Europeo de IA

**Riesgo limitado (preliminar).**

- Es un asistente interno que no decide sobre personas ni aplica cambios.
- No es «infraestructura crítica» en el sentido del reglamento, que habla de suministros esenciales.
- Obligación: informar al usuario de que habla con una IA.
- Además le aplican las reglas 5 y 6 de la política de uso de IA (ATL-IA-003 §3): ningún cambio en producción sin aprobación humana, y citar la fuente en las respuestas sobre normativa.

## 2. Matriz de riesgos

| Nivel | Riesgos | Ejemplos |
| --- | --- | --- |
| **Alto** (≥ 15) | 1 | R1: Terraform que incumple la política (bucket público, región o tipo prohibidos). Se escala al comité de dirección |
| **Medio** (7–14) | 10 | R2: cambio aplicado sin aprobación; R3: coste inventado; R4: malinterpreta la petición; R5: inyección de prompt; R13: credenciales en claro |
| **Bajo** (≤ 6) | 2 | R10: datos a una IA externa; R11: el usuario cree que ya está creado |

**Idea clave: el control crece con el riesgo.**

- Cuando el impacto es 4 o 5, decide **código determinista o una persona**: `validar_peticion` antes de generar, el coste solo de `estimar_coste`, y ninguna herramienta de `apply`.
- Los 13 riesgos cubren 7 categorías del apartado 2.1 y las tres pistas del reto: Terraform no conforme, cambios sin aprobación y costes.
- `sin_control(riesgos)` devuelve `[]`: no queda ningún riesgo medio o alto sin control.

## 3. Herramientas y modelos

**Herramientas.**

- **Ollama:** API compatible con OpenAI, con herramientas y JSON Schema, y funciona en todos los portátiles. Es el motor por defecto.
- **LM Studio:** el más rápido con GPU (44,9 tok/s), pero no funciona en Mac Intel. Solo para explorar.
- **Nube:** descartada con datos de Atlántica (ATL-IA-003 §2; ATL-SEG-002 §7).

**Velocidad medida con `granite4:micro`:**

| Equipo | tok/s |
| --- | ---: |
| CPU (Mac Intel) | 10,1 |
| GTX 1650 con Ollama | 30,4 |
| GTX 1650 con LM Studio | 44,9 |

La GPU es lo que más pesa en la velocidad.

**Modelos (5 preguntas del reto, sin documentos):**

| Modelo | Tiempo medio | Calidad (1–5) | ¿Herramientas? |
| --- | ---: | ---: | :---: |
| **`granite4:micro`** | **10,7 s** | 2,0 | **Sí** |
| `gemma3:4b` | 86,8 s | 2,0 | No |
| `qwen3:4b` | 310 s (P5 sin respuesta) | 2,2 | Sí |

**Ningún modelo conoce la política de Atlántica:** todos inventan etiquetas, regiones o el proveedor. **La calidad no la decide el modelo, sino la arquitectura:** RAG con cita, herramientas deterministas y aprobación humana. Se elige `granite4:micro` porque admite herramientas, es el más rápido y cabe en una GPU de 4 GB.

## 4. Qué se llevó a las sesiones siguientes

- **R1, R3 y R7** (incumplimientos, costes y motivos inventados) justifican que el catálogo y los costes vayan **por herramienta** ([ADR-002](adr/ADR-002.md)).
- **R5** (inyección) explica la regla «los fragmentos son datos» del prompt.
- **La alternativa `qwen3:4b`** se volvió a medir con RAG en la [sesión 5](informe_sesion_05.md): rechaza bien, pero en CPU es inviable.

## 5. Limitaciones

- Las notas de calidad son de una persona y de 5 preguntas.
- La velocidad depende mucho de qué más ocupa la GPU: con LM Studio abierto, granite bajó de 28,2 a 9,4 tok/s.
