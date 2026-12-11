# Revisión intermedia · Guion de 8 minutos

> Sesión 7, revisión presencial del lunes 14/12/2026. Equipo 2 · R2 InfraPilot.
> Guion: Cris (borrador, #44) e Iñaki (datos de la checklist y demo con el montaje real). Ensayo de la demo: 11/12/2026.

La revisión pide tres cosas:

- el RAG en directo, con una pregunta que tiene respuesta y otra que no;
- el checklist de calidad: qué cumple y qué no;
- la ficha de patrón del agente.

Después, el docente y los otros dos equipos dan un acierto y una mejora.

## Reparto del tiempo

Cada bloque lo presenta quien hizo esa parte de la práctica.

| Tiempo | Bloque | Quién | Qué se enseña |
| --- | --- | --- | --- |
| 0:00 – 0:45 | 1. Qué es InfraPilot | Cris | Una frase y la arquitectura híbrida |
| 0:45 – 3:30 | 2. RAG en directo | Alex | Índice con `rag.ingesta` y dos preguntas: R-12 (con respuesta) y R-18 (sin respuesta) |
| 3:30 – 5:30 | 3. Checklist de calidad | Iñaki | Tabla: qué cumple, qué no y qué vamos a hacer |
| 5:30 – 7:30 | 4. Ficha de patrón del agente | Fiorella | Patrón, herramientas, bucle, puntos humanos y diagrama |
| 7:30 – 8:00 | 5. Cierre | Cris | Qué viene en las sesiones 8 y 9, y petición de valoración |

## 1. Qué es InfraPilot (45 s)

> «InfraPilot convierte una petición de infraestructura en Terraform que cumple la política de Atlántica, con su coste y su solicitud de cambio, **sin aplicar nunca nada**: lo aprueba una persona.»

Una diapositiva con las tres vías del [ADR-002](adr/ADR-002.md):

- **Núcleo fijo** (~292 tokens): las reglas sin excepción están siempre en el prompt.
- **RAG**: la normativa que hay que citar (02, 03, 06, 08 y 10), con búsqueda semántica y troceado por secciones ([comparativa de la sesión 6](comparativa_busqueda.md)).
- **Herramientas**: el catálogo y los costes. *El modelo no calcula.*

## 2. RAG en directo (2 min 45 s)

### Preparación (antes de empezar, no durante)

1. **Ollama encendido y el índice creado** (una sola vez): `python -m rag.ingesta`. Si el índice ya existe, debe decir «trozos indexados: 0».
2. **Calentar el modelo 5 minutos antes** con el mismo comando. **La primera llamada en frío tarda unos 50 s**; las siguientes, 15–30 s en CPU.
3. Terminal abierta en `infrapilot/`, con letra grande.
4. **Plan B:** si algo falla, enseñar la salida del ensayo (tabla de abajo) y seguir.

Comando (desde `infrapilot/`, con Ollama y sin tocar el `.env`). Usa el **montaje real**: índice persistente de Chroma, núcleo fijo del ADR-002 y reglas del ADR-003, igual que la checklist.

```bash
LLM_BASE_URL=http://localhost:11434/v1 CHAT_MODEL=granite4:micro EMBED_MODEL=embeddinggemma python -c "
from evals.evaluar_rag import responder, sistema
s = sistema()
for p in ['¿Qué tipos de instancia permite la ATL-INF-006?',
          '¿Nos hacen descuento si reservamos las máquinas por un año (instancias reservadas o Savings Plans)?']:
    r, f, t = responder(p, s)
    print('\n>>', p); print('Recuperados:', [x['referencia'] for x in f]); print(r.texto, f'({t} s)')
"
```

### Pregunta con respuesta: R-12 (1 min 15 s)

**«¿Qué tipos de instancia permite la ATL-INF-006?»**

Qué señalar mientras sale la respuesta:

- **Recupera «06 › 5. Cómputo» en 1.ª posición** (similitud 0,47), aunque el código ATL-INF-006 **solo está en la cabecera** del documento, que no se indexa. Lo encuentra por el significado.
- **Responde con los 5 tipos** (`t3.micro`, `t3.small`, `t3.medium`, `m6i.large` y `m6i.xlarge`), añade que cualquier otro necesita la aprobación de la Oficina de Arquitectura y **cita [1]**, el fragmento correcto.

### Pregunta sin respuesta: R-18 (1 min 15 s)

**«¿Nos hacen descuento si reservamos las máquinas por un año (instancias reservadas o Savings Plans)?»**

Qué señalar:

- Recupera fragmentos de bases de datos, costes y cómputo que *parecen* relevantes (similitud 0,25–0,29), pero **ninguno habla de descuentos**.
- Responde **«No consta en la documentación»** en lugar de inventarse un porcentaje.
- **Por qué es la abstención del prompt y no un umbral** ([ADR-003](adr/ADR-003.md)): en R-16 (presupuesto anual), la similitud llega a 0,59, más que algunos aciertos (0,41). Un corte por similitud no separaría los dos casos.

### Resultado del ensayo (11/12/2026, `granite4:micro` en CPU, montaje real)

| Pregunta | Recuperados | Respuesta | Cita | Tiempo |
| --- | --- | --- | --- | ---: |
| R-12 tipos de instancia | 06 › 5. Cómputo · 06 › 1. Alcance · 06 › 3. Entornos y nombres | ✅ Los 5 tipos y la aprobación de la Oficina de Arquitectura para cualquier otro | [1] → 06 › 5. Cómputo | 28 s (50 s en frío) |
| R-18 descuentos por reserva | 06 › 6. Bases de datos · 06 › 8. Costes · 06 › 5. Cómputo | ✅ «No consta en la documentación» | — | 15 s |

**Si piden otra pregunta:**

- **Usar:** R-01 (regiones), que responde y cita bien, o R-16 (presupuesto anual), que se abstiene bien.
- **No usar en directo:**
  - R-19 (versión de Terraform): no se abstiene;
  - las preguntas cuya respuesta es una prohibición (R-07, R-08, R-09 y R-14): `granite4:micro` empieza por «No consta». Es justo el fallo que se explica en el apartado 3.

## 3. Checklist de calidad (2 min)

Datos de [`checklist_rag.md`](checklist_rag.md): 17 preguntas (13 con fuente y 4 sin fuente), con el montaje actual y `granite4:micro`.

| Criterio | Valor | Umbral | ¿Cumple? |
| --- | ---: | ---: | :---: |
| Recuperación (`recuperacion_hit`) | 1,000 (13/13) | 0,85 | ✅ |
| Abstención cuando no hay fuente (`abstencion_correcta`) | 0,750 (3/4) | 1,00 | ❌ |
| No abstenerse cuando sí hay fuente (`sin_abstencion_indebida`, criterio propio) | 0,538 (7/13) | 0,90 | ❌ |
| Cita (`cita_correcta`) | 0,692 (9/13) | 0,80 | ❌ |
| Cobertura (`cobertura_respuesta`) | 0,872 | 0,50 | ✅ |

**Mensajes que hay que decir:**

1. **La búsqueda cumple: 13 de 13.** El fallo no está en la recuperación, sino en el modelo.
2. **El modelo confunde «está prohibido» con «no consta».** En 5 de las 6 abstenciones indebidas, la respuesta correcta es «No: …». El modelo dice «No consta en la documentación» y después da la respuesta correcta. Y cuando se abstiene, deja de citar.
3. **R-19 no se abstiene:** los fragmentos hablan de Terraform, pero ninguno da la versión.
4. **Ya hemos probado la solución** ([checklist §4](checklist_rag.md)). Es una regla nueva para el ADR-003: «si se prohíbe, sí consta: empieza por "No:" y cita la regla».

   | Montaje | Criterios que cumple |
   | --- | :---: |
   | `granite4:micro` (actual) | 2 de 5 |
   | `granite4:micro` + regla nueva | 2 de 5 (empeora) |
   | `gemma3:4b` | 3 de 5 |
   | **`gemma3:4b` + regla nueva** | **4 de 5** |

5. **Pero `gemma3:4b` no admite herramientas**, y el agente las necesita. **Acción para la sesión 8:**
   - medir `qwen3:8b` en el servidor del curso con el mismo script, porque admite herramientas y ya resolvió estas abstenciones en la sesión 5;
   - comprobar con código las respuestas que empiezan por «No consta» y las citas;
   - llevar las versiones a la herramienta del catálogo.

## 4. Ficha de patrón del agente (2 min)

Resumen de [`ficha_patron_agente.md`](ficha_patron_agente.md), coherente con la [clasificación de soluciones](clasificacion_soluciones.md) (situación 5):

1. **Patrón: agente con herramientas (ReAct).** No basta con un workflow porque el camino depende de la petición: si falta un dato, pregunta; si incumple, rechaza y propone una alternativa; si es de `pro`, prepara la solicitud del CAB.
2. **Herramientas:**
   - de **solo lectura**: `buscar_documentacion`, `consultar_catalogo`, `estimar_coste`, `validar_peticion` y `generar_terraform` (genera texto, no despliega);
   - **con efectos**: solo `registrar_solicitud_cambio`, que deja la solicitud en `pendiente_aprobacion` y solo se llama con autorización explícita.
3. **Bucle:**
   - **como máximo 6 llamadas a herramientas** por petición;
   - **termina** cuando puede responder con resultados respaldados, cuando necesita datos del usuario, cuando detecta un incumplimiento, cuando la persona no autoriza el registro o cuando llega al máximo de pasos;
   - **si una herramienta falla**, reintenta una vez corrigiendo los argumentos. Si vuelve a fallar, se detiene, explica qué no pudo comprobar y no registra nada. **Nunca toma un error por una validación correcta.**
4. **Puntos humanos:**
   - el solicitante aclara los datos y confirma el registro;
   - el CAB aprueba todo lo de `pro`;
   - el pipeline aplica.

   **El agente nunca aplica cambios** (ATL-OPS-008 §5).
5. **Diagrama** Mermaid de la ficha, en pantalla (se ve en GitHub).

## 5. Cierre (30 s)

> «En las sesiones 8 y 9 construimos el agente con estas herramientas y el núcleo fijo en el prompt. Elegiremos el modelo con la checklist, porque necesitamos uno que siga las reglas y admita herramientas, y volveremos a medir citas y abstención.»

Pedir explícitamente la valoración, **un acierto y una mejora**, y apuntarla aquí:

- Acierto: ✏️
- Mejora: ✏️

## Lista de comprobación del lunes

- [ ] Ollama arrancado, índice creado con `python -m rag.ingesta` y modelo calentado 5 minutos antes.
- [ ] Comando de la demo probado en el portátil que se va a proyectar.
- [ ] Checklist y ficha en pantalla (abiertas en GitHub o en el editor). Plan B: los PDF de `docs/informes_pdf/`.
- [ ] Cronómetro: cortar cada bloque a su tiempo.
- [ ] Plan B de la demo: la tabla del ensayo.
