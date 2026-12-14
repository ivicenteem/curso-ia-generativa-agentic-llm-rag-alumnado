# Clasificación de soluciones · R2 InfraPilot

> Sesión 7, Práctica 7 (Parte 2.1). Autora: Cris (Producto).

**Criterio:** en cada situación elegimos **el sistema más simple que basta**, como recomiendan los apuntes (7.4).

- **Chatbot con RAG:** si basta con pregunta y respuesta.
- **Workflow:** si los pasos se conocen de antemano; el código decide el camino.
- **Agente:** solo cuando el camino depende de lo que se va encontrando. En esos casos explicamos por qué no basta un workflow.

Los patrones son los de 7.4: encadenamiento, enrutador, paralelización, orquestador-trabajadores y evaluador-optimizador, más el agente con herramientas.

| N.º | Situación | Solución | Patrón (7.4) | Justificación |
| --- | --- | --- | --- | --- |
| 1 | Responder a la plantilla dudas sobre la política de teletrabajo | **Chatbot con RAG** | Ninguno: pregunta y respuesta | La respuesta está en un documento (política de vacaciones y teletrabajo, §3) y basta con recuperarla y citarla: no hay pasos ni acciones. |
| 2 | Cada viernes, a partir de las actas de la semana, generar el informe de estado con la estructura fija de la metodología | **Workflow** | Encadenamiento | Proceso fijo que se repite cada semana: leer las actas → extraer avances y riesgos → rellenar la estructura fija del informe (metodología, §4). Lo lanza el calendario, no una persona. |
| 3 | Investigar por qué el pipeline de Faro falla de forma intermitente, consultando registros, cambios recientes y documentación | **Agente** | Agente con herramientas (ReAct), **solo de lectura** | Es el único caso en que **no se pueden prever los pasos**: qué registro o cambio mirar después depende de lo que haya salido antes, y un fallo intermitente no sigue un guion. Un workflow tendría que fijar de antemano qué consultar. El agente solo diagnostica: la corrección la aplica una persona (ATL-OPS-010 §5). |
| 4 | Clasificar los correos de clientes y enviar cada uno al equipo correspondiente | **Workflow** | Enrutador | El LLM solo clasifica entre categorías conocidas, y el código envía cada correo al buzón de su equipo. No hay que decidir pasos, así que un agente añadiría coste y riesgo sin aportar nada. |
| 5 | Atender una petición de entorno que puede venir incompleta, incumplir la política o requerir aprobación del CAB (**nuestro InfraPilot**) | **Agente** | Agente con herramientas (ReAct), **con aprobación humana** | El camino depende de la petición: si falta un dato, pregunta; si incumple, rechaza y propone una alternativa; si es de `pro`, prepara la solicitud del CAB. Un workflow fijo no puede pedir una aclaración y volver a empezar, y un chatbot no calcula ni comprueba. Los costes y la conformidad los calculan las herramientas (`estimar_coste`, `validar_peticion`), no el modelo. El agente **nunca aplica cambios**: `registrar_solicitud_cambio` deja la solicitud en `pendiente_aprobacion`, el solicitante confirma el resumen y el CAB o el responsable aprueba ([ADR-002](adr/ADR-002.md), ATL-OPS-008 §5). |
| 6 | Traducir al inglés la guía de estilo | **Workflow** | Encadenamiento | Tarea puntual con pasos fijos: trocear por secciones → traducir cada una → unir. Una persona revisa el resultado. Basta un guion fijo: el modelo no tiene nada que decidir. |
| 7 | Revisar una merge request desde tres puntos de vista (estilo, seguridad y pruebas) y combinar las observaciones | **Workflow** | Paralelización | Los tres revisores son independientes y siempre los mismos, así que se lanzan a la vez y se combinan sus observaciones. Al ser siempre las mismas tres revisiones, no hace falta un orquestador. La aprobación de la MR sigue siendo humana (guía de estilo de Python). |
| 8 | Redactar una historia de usuario y revisarla contra la definición de preparado hasta que la cumpla | **Workflow** | Evaluador-optimizador | Un LLM redacta y otro la revisa contra una lista fija (la definición de preparado de la metodología, §2) hasta que la cumple. Conviene limitar las vueltas, por ejemplo a 3, y si no la cumple, derivarla a una persona. El bucle es fijo: no hace falta un agente. |

## Resumen

- **Solo hay 2 agentes de 8.** Son los casos 3 y 5, en los que el siguiente paso depende de lo que se encuentra. En los demás, los pasos se pueden escribir de antemano.
- **Los dos agentes tienen límites claros.** El 3 solo lee y el 5 solo prepara: en ninguno el agente cambia sistemas sin aprobación humana.
- **InfraPilot (caso 5) es coherente con el [ADR-002](adr/ADR-002.md):**
  - el modelo entiende la petición y redacta;
  - las herramientas calculan y comprueban;
  - una persona confirma y aprueba.

  Su diseño detallado (bucle, herramientas y puntos humanos) va en la [ficha de patrón](ficha_patron_agente.md).
