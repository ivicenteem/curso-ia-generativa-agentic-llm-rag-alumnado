# Informe de la sesión 3: LLM, tokens y contexto

Equipo 2 · R2 InfraPilot · Entregado en `inaki` con los PR #17 y #37. El detalle está en [`cuaderno_experimentos.md`](cuaderno_experimentos.md).

## Resultado en una frase

Con 5 experimentos medidos en nuestros portátiles y en el servidor del curso, quedan fijados los parámetros del asistente:

- **`granite4:micro` con `num_ctx` 8192, nunca 2048**, porque con 2048 recorta en silencio e inventa;
- **lo fijo al principio del prompt**, para aprovechar la caché;
- **temperatura 0 para extraer y explicar normativa**;
- **el servidor para las evaluaciones**, porque va unas 10 veces más rápido.

## Entregables

| Experimento | Quién lo midió | Pregunta del reto |
| --- | --- | --- |
| 1. Tokens en español, inglés, código y documentos | Fiorella (e Iñaki, gemma3 y qwen3) | ¿Cuánto ocupan nuestros documentos y cuánto costarían en la nube? |
| 2. Memoria de 3 modelos con 3 contextos | Alex | ¿Qué modelo y qué contexto caben en el portátil? |
| 3. La aguja en el pajar | Iñaki | ¿Qué `num_ctx` hace falta? ¿Hace falta RAG? |
| 4. Diversidad con 3 temperaturas | Cris | ¿Qué temperatura para cada tarea? |
| 5. Portátil frente a servidor compartido | Cris e Iñaki (#37) | ¿Qué se hace en local y qué en el servidor? |

Cada experimento sigue la estructura **hipótesis (escrita antes de medir) → método → resultados → interpretación → conclusión**. El cuaderno está en [`cuaderno_experimentos.md`](cuaderno_experimentos.md) (#17).

## 1. Resultados

| N.º | Respuesta corta |
| --- | --- |
| 1 | La política, el catálogo y el procedimiento ocupan **2.223 tokens** con tiktoken y unos **2.550 con granite** (un 15–21 % más). En la nube costaría **0,86 €/mes**, pero la política no lo permite: **el coste no decide**. |
| 2 | `granite4:micro` con 8K ocupa **2,9 GiB** y deja el **75 % en una GPU de 4 GB**. El cálculo teórico acierta con menos de un 7 % de error. `qwen3` ya va en buena parte a la CPU con 4K. |
| 3 | **Con 2048 tokens, Ollama recorta el principio sin avisar y el modelo inventa** (`us-west-2`, 70 €). Con 4096 y 8192 acierta **18 de 18**. Además, si lo fijo va primero, la respuesta baja de unos 60 s a **3–6 s** gracias a la caché. |
| 4 | Con temperatura 0 la extracción es estable. Con 0,7 o más divaga al explicar normativa. Los nombres de recursos no se piden al modelo. |
| 5 | **11 tok/s en CPU, 30–45 con la GPU de un portátil y 112,5 en el servidor** (`qwen3:8b`: 61,5). |

## 2. Decisiones para el asistente

1. **Modelo:** `granite4:micro`. Admite herramientas, es el más rápido y cabe en la GPU (experimento 2 y [sesión 2](informe_sesion_02.md)).
2. **`num_ctx` = 8192, nunca 2048** (experimentos 2 y 3).
3. **Primero lo fijo y al final la pregunta**, para aprovechar la caché (experimento 3).
4. **Medir con el modelo (`prompt_eval_count`), no con tiktoken,** y avisar si se acerca a `num_ctx`. Es un control nuevo del riesgo R4 (experimentos 1 y 3).
5. **Temperatura según la tarea:**
   - 0,0 para extraer (siempre con salida estructurada Pydantic);
   - 0,0–0,2 para explicar la política con cita;
   - 0,3–0,5 para redactar (experimento 4).
6. **En local, el desarrollo y lo corto. En el servidor, las evaluaciones, lo largo, la demo y el modelo mayor** (experimento 5).
7. **Hoy los documentos caben enteros; RAG cuando crezcan.** El umbral es que el contexto real se acerque a la mitad de `num_ctx` (experimento 3).

## 3. Qué se llevó a las sesiones siguientes

- **El umbral del punto 7 se cruzó en la sesión 5.** Al añadir las políticas 02 y 03, el contexto completo llega a 4.616 tokens. De ahí el RAG y el **núcleo fijo** del [ADR-002](adr/ADR-002.md): lo que no puede fallar va siempre en el prompt, al principio.
- **El recorte silencioso del experimento 3** es la «Medida 1» del ADR-002 y lo que la revisión cruzada del equipo 1 nos recordó en la [sesión 5](informe_sesion_05.md).
- **El servidor del experimento 5** es donde se midió `qwen3:8b` en la sesión 5 y donde está previsto evaluar un modelo mayor en la sesión 8 ([checklist](checklist_rag.md)).

## 4. Limitaciones

- Cada experimento se hizo en el portátil de una persona. Los números absolutos de velocidad no se pueden comparar entre experimentos.
- La aguja en el pajar usa frases y datos sembrados por nosotros. Mide el recorte, no la comprensión.
