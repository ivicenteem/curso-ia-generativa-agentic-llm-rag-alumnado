# Arquitectura RAG de InfraPilot

Práctica 5 · Equipo 2 · Reto R2 InfraPilot

Este documento describe cómo obtiene InfraPilot el conocimiento que necesita para responder. Tiene tres partes:

1. **Inventario de fuentes:** qué fuentes usa el asistente y por qué vía entra cada una (RAG, contexto fijo o herramienta).
2. **Diagrama:** los flujos de ingesta y de consulta, qué es RAG, qué es herramienta y dónde interviene una persona.
3. **Prueba de concepto:** el RAG mínimo de la sesión 5 aplicado a nuestras fuentes y probado con 5 preguntas del conjunto dorado.

Las decisiones de arquitectura están justificadas en [`adr/`](adr/):

| ADR | Decisión |
| --- | --- |
| [ADR-001](adr/ADR-001.md) | Estrategia de troceado |
| [ADR-002](adr/ADR-002.md) | Qué fuentes van por RAG, cuáles en contexto fijo y cuáles por herramienta |
| [ADR-003](adr/ADR-003.md) | Política de abstención |

## 1. Inventario de fuentes

<!-- Cris (Producto): tabla Fuente | Formato | Tamaño (tokens) | Frecuencia de cambio | Clasificación | ¿RAG, contexto fijo o herramienta? -->

_Pendiente._

## 2. Diagrama

<!-- Fiorella (Integración): Mermaid con ingesta, consulta, herramientas y punto humano, más una breve explicación. -->

_Pendiente._

## 3. Prueba de concepto

<!-- Alex (RAG): 5 preguntas del conjunto dorado, qué recupera, si acierta y si cita; fallos de recuperación frente a fallos de generación. -->

_Pendiente._
