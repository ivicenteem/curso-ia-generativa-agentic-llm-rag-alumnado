# Informe de la sesión 1: mapa conceptual y clasificación de casos

Equipo 2 · R2 InfraPilot · Entregado en `inaki` con los PR #5 a #8, #10 y #15. El detalle está en [`mapa_conceptual.md`](mapa_conceptual.md) y [`clasificacion_casos.md`](clasificacion_casos.md).

## Resultado en una frase

Los 6 casos de infraestructura del equipo se reparten en **un paradigma distinto cada uno**, eligiendo siempre el más sencillo que resuelve el problema. InfraPilot queda situado como **LLM con herramientas, donde las reglas deciden y una persona aprueba**. El modelo (`granite4:micro`) coincide con el equipo en **4 de 6** casos y falla justo en los de lenguaje natural y acciones.

## Entregables

| Entregable | Autor | Contenido |
| --- | --- | --- |
| [`docs/mapa_conceptual.md`](mapa_conceptual.md) | Fiorella (#8) | Diagrama Mermaid con los 5 niveles, las 3 familias de ML con un ejemplo de Atlántica, tipos de modelo, 4 hitos y el reto marcado, más un párrafo para negocio |
| [`docs/clasificacion_casos.md`](clasificacion_casos.md) | Iñaki y Cris (#10, #15) | Ficha de los 6 casos (paradigma, tipo de modelo, justificación por datos, coste y riesgo, y supervisión humana), comparación con el modelo y discrepancias |
| [`docs/entorno/`](entorno/) | Los cuatro (#5, #6, #7 y el commit de Iñaki) | Captura de `comprobar_entorno.py` sin errores de cada persona |

## 1. Mapa conceptual

- **Los 5 niveles**, con su relación de inclusión: IA, machine learning, deep learning, IA generativa y LLM. La IA simbólica (reglas y búsqueda) va aparte.
- **Un ejemplo de Atlántica por familia de ML:**
  - supervisado: predecir si un envío llega tarde;
  - no supervisado: agrupar clientes por patrón de envíos;
  - por refuerzo: asignar muelles de carga en tiempo real.
- **4 hitos**, cada uno en el nivel que impulsó: Dartmouth (1956), AlexNet (2012), Transformer (2017) y ChatGPT (2022).
- **InfraPilot**, marcado con otro estilo: un agente (LLM + herramientas) en el que el LLM entiende la petición, las reglas validan y calculan, y la persona aprueba.

## 2. Clasificación de los 6 casos

| Caso | Paradigma | Riesgo si se equivoca | ¿Supervisión? |
| --- | --- | --- | --- |
| I1 Prever el gasto en la nube | ML supervisado (regresión) | Medio | No |
| I2 Anomalías en métricas sin etiquetas | ML no supervisado | Medio | Sí |
| I3 Cuántas instancias levantar cada hora | Reglas / optimización | **Alto** | Para cambiar límites |
| I4 Fotos del CPD | Deep learning (visión) | Bajo | No |
| I5 Asistente de la política de nube | IA generativa (LLM + RAG) | Medio | No |
| I6 Respuesta a una caída | Agente con herramientas | **Alto** | **Sí** |

**Criterio común:** el coste crece con la complejidad (reglas < ML < deep learning, LLM < agente). Por eso en cada caso se eligió lo más simple que funciona con los datos disponibles. Los dos casos de riesgo alto son los que actúan sobre producción.

## 3. Discrepancias con el modelo

`granite4:micro` en local, con la salida estructurada del ejercicio 2: **4 de 6 coincidencias (66,7 %)** en 89 s.

- **I5 y I6:** el modelo dice «reglas» porque el caso menciona «política» o «procedimientos». Elige por la palabra clave, sin ver que hace falta entender lenguaje natural (I5) o encadenar acciones (I6).
- **Quién tiene razón:** el equipo. Pero el modelo apunta algo útil: la parte de «qué está permitido» sí es una regla. De ahí sale el diseño híbrido de InfraPilot: el LLM entiende y cita, y una herramienta determinista (`validar_peticion`) decide.
- **¿Nos fiaríamos del modelo para clasificar?** No sin revisión humana. Sirve como segunda opinión, no como decisión.

## 4. Qué se llevó a las sesiones siguientes

- **«Lo más simple que funcione»** es el criterio que vuelve en la [clasificación de soluciones de la sesión 7](clasificacion_soluciones.md).
- **El reparto entre LLM y reglas** de I5 es el origen de las tres vías del [ADR-002](adr/ADR-002.md): RAG, contexto fijo y herramientas.
- **El sesgo del modelo por palabras clave** reaparece en la sesión 7, cuando confunde «la norma lo prohíbe» con «no consta» ([checklist](checklist_rag.md)).

## 5. Limitaciones

- Una sola ejecución del modelo, con un modelo pequeño. Que coincida en 4 de 6 orienta, pero no es una tasa.
- Los 6 casos los dio el docente. La justificación de coste es cualitativa, porque no hay datos de presupuesto de Atlántica.
