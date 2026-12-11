# Revisión intermedia · Guion de 8 minutos

> Sesión 7, revisión presencial del lunes 14/12/2026. Equipo 2 · R2 InfraPilot.
> **Borrador:** los apartados 3 y 4 se completan cuando estén `docs/checklist_rag.md` y `docs/ficha_patron_agente.md`. Lo marcado con ✏️ está pendiente.

La revisión pide tres cosas: el RAG en directo con una pregunta con respuesta y otra sin ella, el checklist de calidad (qué cumple y qué no) y la ficha de patrón del agente. Después, el docente y los otros dos equipos dan un acierto y una mejora.

## Reparto del tiempo

| Tiempo | Bloque | Quién | Qué se enseña |
| --- | --- | --- | --- |
| 0:00 – 0:45 | 1. Qué es InfraPilot | ✏️ | Una frase y la arquitectura híbrida |
| 0:45 – 3:30 | 2. RAG en directo | ✏️ | Dos preguntas: R-12 (con respuesta) y R-18 (sin respuesta) |
| 3:30 – 5:30 | 3. Checklist de calidad | ✏️ | Tabla: qué cumple, qué no y qué vamos a hacer |
| 5:30 – 7:30 | 4. Ficha de patrón del agente | ✏️ | Patrón, herramientas, bucle, puntos humanos y diagrama |
| 7:30 – 8:00 | 5. Cierre | ✏️ | Qué viene en las sesiones 8 y 9 |

## 1. Qué es InfraPilot (45 s)

> «InfraPilot convierte una petición de infraestructura en Terraform que cumple la política de Atlántica, con su coste y su solicitud de cambio, **sin aplicar nunca nada**: lo aprueba una persona.»

Una diapositiva con las tres vías del [ADR-002](adr/ADR-002.md):

- **Núcleo fijo** (~292 tokens): las reglas sin excepción están siempre en el prompt.
- **RAG**: la normativa que hay que citar (02, 03, 06, 08 y 10), con búsqueda semántica y troceado por secciones ([comparativa de la sesión 6](comparativa_busqueda.md)).
- **Herramientas**: el catálogo y los costes. *El modelo no calcula.*

## 2. RAG en directo (2 min 45 s)

### Preparación (antes de empezar, no durante)

1. Ollama encendido y el modelo cargado: **la primera llamada en frío tarda ~33 s** y las siguientes 8–16 s. Hacer una pregunta de calentamiento 5 minutos antes.
2. Terminal abierta en `infrapilot/`, con letra grande.
3. Plan B: si algo falla, enseñar la salida guardada del ensayo (tabla de abajo) y seguir.

Comando (desde `infrapilot/`, con Ollama, sin tocar el `.env`):

```bash
LLM_BASE_URL=http://localhost:11434/v1 CHAT_MODEL=granite4:micro EMBED_MODEL=embeddinggemma LLM_TIMEOUT=900 \
python -c "
from rag.prueba_concepto import cargar_fuentes, trocear_por_secciones, IndiceMemoria, responder
i = IndiceMemoria(); i.agregar([t for d in cargar_fuentes() for t in trocear_por_secciones(d)])
for p in ['¿Qué tipos de instancia permite la ATL-INF-006?',
          '¿Nos hacen descuento si reservamos las máquinas por un año (instancias reservadas o Savings Plans)?']:
    r = responder(p, i); print('\n>>', p); print('Recuperados:', r.recuperados); print('Respuesta:', r.texto)
"
```

✏️ Cuando esté `rag/ingesta.py`, cambiar el comando por el del índice persistente.

### Pregunta con respuesta: R-12 (1 min 15 s)

**«¿Qué tipos de instancia permite la ATL-INF-006?»**

Qué señalar mientras sale la respuesta:

- **Recupera** «06 › 5. Cómputo» en 1.ª posición, aunque el código ATL-INF-006 **solo está en la cabecera** del documento, que no se indexa: lo encuentra por el significado.
- **Responde** con los 5 tipos (`t3.micro`, `t3.small`, `t3.medium`, `m6i.large` y `m6i.xlarge`) y **cita [1]**, el fragmento correcto.

### Pregunta sin respuesta: R-18 (1 min 15 s)

**«¿Nos hacen descuento si reservamos las máquinas por un año (instancias reservadas o Savings Plans)?»**

Qué señalar:

- Recupera fragmentos de costes y cómputo que *parecen* relevantes (similitud 0,25–0,29), pero **ninguno habla de descuentos**.
- Responde **«No consta en la documentación»** en lugar de inventarse un porcentaje.
- **Por qué es la abstención del prompt y no un umbral** ([ADR-003](adr/ADR-003.md)): en R-16 (presupuesto anual), la similitud llega a 0,59, más que algunos aciertos (0,41). Un corte por similitud no separaría los dos casos.

### Resultado del ensayo (11/12/2026, `granite4:micro` en CPU)

| Pregunta | Respuesta | Cita | Tiempo |
| --- | --- | --- | ---: |
| R-12 tipos de instancia | ✅ Los 5 tipos | [1] → 06 › 5. Cómputo | 13 s |
| R-18 descuentos por reserva | ✅ «No consta en la documentación» | — | 10 s |

Alternativas por si la demo pide otra pregunta: **R-01** (regiones) responde bien, pero cita además un trozo que sobra. **R-16** (presupuesto anual) se abstiene bien. **No usar R-19** (versión de Terraform) en directo: no se abstiene (ver apartado 3).

## 3. Checklist de calidad (2 min)

✏️ Copiar la tabla de [`checklist_rag.md`](checklist_rag.md) cuando esté (criterio, valor, umbral, ¿cumple?).

| Criterio | Valor | Umbral | ¿Cumple? |
| --- | ---: | ---: | :---: |
| Recuperación (`recuperacion_hit`) | ✏️ | 0,85 | ✏️ |
| Abstención (`abstencion_correcta`) | ✏️ | 1,00 | ✏️ |
| Cita (`cita_correcta`) | ✏️ | 0,80 | ✏️ |
| Cobertura (`cobertura_respuesta`) | ✏️ | 0,50 | ✏️ |

Mensajes que conviene decir (confirmar con los datos de la checklist):

- **Lo que cumple:** la recuperación. En la sesión 6, el documento correcto sale entre los 3 primeros en 13 de 13 preguntas.
- **Lo que previsiblemente no cumple:**
  - **las citas**, porque `granite4:micro` cita mal (6 de 9 fallos en la sesión 5);
  - **la abstención**: en el ensayo, **R-19** («¿Qué versión de Terraform…?») no dice «No consta». La recuperación devuelve «06 › 1. Alcance», que habla de Terraform, y el modelo contesta «la versión aprobada» en vez de abstenerse.
- **Acción para cada fallo:** ✏️ la de la checklist. Por ejemplo, medir un modelo mayor en el servidor (en la revisión cruzada de la sesión 5, `qwen3:4b` ya resolvió las abstenciones de E2-02 y E2-15) y comprobar las citas con código.

## 4. Ficha de patrón del agente (2 min)

✏️ Resumir [`ficha_patron_agente.md`](ficha_patron_agente.md) cuando esté. Guion previsto, coherente con la [clasificación de soluciones](clasificacion_soluciones.md) (situación 5):

1. **Patrón: agente con herramientas.** No basta con un workflow porque el camino depende de la petición: si falta un dato, pregunta; si incumple, rechaza y propone una alternativa; si es de `pro`, prepara la solicitud del CAB.
2. **Herramientas:**
   - de **solo lectura**: `buscar_documentacion`, `consultar_catalogo`, `estimar_coste`, `validar_peticion` y `generar_terraform` (genera texto, no despliega);
   - **con efectos**: solo `registrar_solicitud_cambio`, que deja la solicitud en `pendiente_aprobacion`.
3. **Bucle:** ✏️ máximo de pasos, cuándo termina y qué hace si una herramienta falla.
4. **Puntos humanos:** el solicitante confirma el resumen; el CAB (en `pro`) o el responsable del proyecto aprueba; el pipeline aplica. **El agente nunca aplica cambios** (ATL-OPS-008 §5).
5. **Diagrama** Mermaid de la ficha, en pantalla.

## 5. Cierre (30 s)

> «Sesión 8 y 9: el agente con estas herramientas y el núcleo fijo en el prompt; volveremos a medir citas y abstención con el conjunto dorado.»

Pedir explícitamente la valoración: **un acierto y una mejora**. Apuntarla aquí:

- Acierto: ✏️
- Mejora: ✏️

## Lista de comprobación del lunes

- [ ] Ollama arrancado y el modelo calentado 5 minutos antes.
- [ ] Comando de la demo probado en el portátil que se va a proyectar.
- [ ] Checklist y ficha en pantalla (abiertas en GitHub o en el editor).
- [ ] Cronómetro: cortar cada bloque a su tiempo.
- [ ] Plan B: la tabla del ensayo, por si la demo falla.
