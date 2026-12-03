# Mapa conceptual de la inteligencia artificial · Equipo 2 (InfraPilot)

```mermaid
graph TD
    IA[Inteligencia artificial] --> SIM[IA simbólica: reglas y búsqueda]
    IA --> ML[Machine learning]
    ML --> DL[Deep learning]
    DL --> GEN[IA generativa]
    GEN --> LLM[Modelos de lenguaje grandes LLM]

    SIM --> OPT[Optimización y búsqueda]
    OPT --> EJ_OPT[Ejemplo Atlántica: rutas de reparto con ventanas horarias]

    ML --> SUP[Aprendizaje supervisado]
    ML --> NOSUP[Aprendizaje no supervisado]
    ML --> RL[Aprendizaje por refuerzo]

    SUP --> REG[Regresión]
    SUP --> CLAS[Clasificación]
    SUP --> EJ_SUP[Ejemplo Atlántica: predecir si un envío llegará tarde]

    NOSUP --> CLUSTER[Agrupamiento clustering]
    NOSUP --> ANOM[Detección de anomalías]
    NOSUP --> EJ_NOSUP[Ejemplo Atlántica: agrupar clientes por patrón de envíos]

    RL --> EJ_RL[Ejemplo Atlántica: asignar muelles de carga en tiempo real]

    DL --> VISION[Visión por computador]
    DL --> NLP[Procesamiento del lenguaje]

    LLM --> AGENTE[Agente: LLM + herramientas]
    AGENTE --> INFRA[InfraPilot]:::reto

    H1956["1956 · Conferencia de Dartmouth: nace el término IA"]:::hito -.-> IA
    H2012["2012 · AlexNet gana ImageNet con redes profundas y GPU"]:::hito -.-> DL
    H2017["2017 · Attention Is All You Need: arquitectura Transformer"]:::hito -.-> LLM
    H2022["2022 · ChatGPT lleva la IA generativa al gran público"]:::hito -.-> GEN

    classDef reto fill:#12A39A,color:#fff,stroke:#0B6F69,stroke-width:3px
    classDef hito fill:#F4B400,color:#000,stroke:#B38300
```

La inteligencia artificial reúne distintas técnicas; no es una única tecnología.<br>
El machine learning aprende patrones de los datos, y el deep learning utiliza redes neuronales profundas.<br>
La IA generativa puede crear contenido, y los LLM son modelos de lenguaje dentro de esa rama.<br>
Los hitos resaltados muestran avances que impulsaron distintos niveles, al combinar algoritmos, datos y cálculo.<br>
InfraPilot utiliza un LLM para entender peticiones, pero reglas y herramientas validan la política y calculan costes.<br>
La persona conserva la aprobación del cambio, y así se usa la técnica más sencilla que resuelva la necesidad.
