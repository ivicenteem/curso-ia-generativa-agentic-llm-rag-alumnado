# Mapa conceptual de la inteligencia artificial · Equipo 2 (InfraPilot)

<!-- Reparto: Fiorella completa el diagrama (niveles, familias de ML con ejemplo de Atlántica,
     al menos 6 tipos de modelo del apartado 1.4 y el reto marcado). Alex: hitos históricos y párrafo. -->

```mermaid
graph TD
    IA[Inteligencia artificial] --> SIM[IA simbólica: reglas y búsqueda]
    IA --> ML[Machine learning]
    ML --> SUP[Supervisado]
    ML --> NOSUP[No supervisado]
    ML --> RL[Por refuerzo]
    ML --> DL[Deep learning]
    DL --> GEN[IA generativa]
    GEN --> LLM[Modelos de lenguaje grandes]
    LLM --> RETO[InfraPilot]:::reto

    %% TODO Fiorella: ejemplos de Atlántica por familia y al menos 6 tipos de modelo

    %% Hitos históricos (Alex)
    H1956["1956 · Conferencia de Dartmouth: nace el término IA"]:::hito -.-> IA
    H2012["2012 · AlexNet gana ImageNet con redes profundas y GPU"]:::hito -.-> DL
    H2017["2017 · Attention Is All You Need: arquitectura Transformer"]:::hito -.-> LLM
    H2022["2022 · ChatGPT lleva la IA generativa al gran público"]:::hito -.-> GEN

    classDef reto fill:#12A39A,color:#fff
    classDef hito fill:#F4B400,color:#000,stroke:#B38300
```

La inteligencia artificial es un conjunto de técnicas, no una sola tecnología. Dentro de ella,
el machine learning aprende patrones a partir de datos; el deep learning es la parte del machine
learning que usa redes neuronales profundas, y la IA generativa, con los modelos de lenguaje (LLM)
como ejemplo más conocido, es a su vez una rama del deep learning. Los hitos en amarillo muestran
que cada salto llegó cuando coincidieron algoritmo, datos y capacidad de cálculo. InfraPilot se
apoya en un LLM para entender peticiones en lenguaje natural, pero el cálculo de costes y la
validación de políticas los hacen reglas y herramientas fiables, y siempre aprueba una persona.
La lección para el negocio: usar en cada problema la técnica más sencilla que lo resuelva.
