# Ficha de patrón del agente · InfraPilot

> Sesión 7. Decisiones basadas en ADR-002, ADR-003 y las herramientas del reto R2.

## 1. Objetivo en una frase

Ayudar a los equipos de desarrollo a preparar solicitudes de infraestructura de modo que el 100 % de las que se registren incluya validación, coste estimado, Terraform generado desde el catálogo y plan de marcha atrás, con confirmación humana y sin que el agente aplique cambios.

## 2. Patrón elegido

| Opción | ¿Sirve? | Motivo |
| --- | --- | --- |
| Prompt único | No | No puede consultar fuentes ni delegar cálculos y validaciones deterministas a las herramientas. |
| Workflow fijo (pasos en código) | No | La secuencia depende de si faltan datos, hay incumplimientos, el coste supera el límite o se requiere CAB; puede ser necesario volver a preguntar. |
| Enrutador (clasifica y deriva) | No | Las peticiones pertenecen al mismo dominio y pueden necesitar varias herramientas, no solo derivarse a un destino. |
| Agente con herramientas (ReAct) | Sí | Selecciona las consultas y comprobaciones necesarias, pide datos si faltan y solo propone registrar tras obtener resultados y confirmación. |
| Planificar-ejecutar | No | Las solicitudes tienen un flujo acotado y de pocos pasos; un plan separado añade complejidad sin aportar valor suficiente. |
| Multiagente | No | No hay roles especializados independientes; un agente con herramientas cubre el caso y mantiene una sola fuente de decisión. |

**Patrón elegido:** agente con herramientas (ReAct), con guardarraíles y confirmación para la única herramienta con efectos. **No elegimos uno más simple porque** una petición puede estar incompleta o incumplir la política, y resolverla requiere combinar consultas, cálculos, validación y generación condicionales, además de pedir aclaraciones y detenerse ante decisiones humanas.

## 3. Herramientas previstas

### Solo lectura

| Herramienta | Qué hace | Solo lectura / con efectos | Sistema del cliente |
| --- | --- | --- | --- |
| `buscar_documentacion` | Recupera fragmentos semánticos (top 3) de las cinco fuentes normativas indexadas. | Solo lectura | Índice RAG de Atlántica: políticas 02, 03 y 06; procedimientos 08 y 10. |
| `consultar_catalogo` | Consulta módulos aprobados, versiones y precios del catálogo. | Solo lectura | Catálogo de módulos de InfraPilot (ATL-INF-007). |
| `estimar_coste` | Calcula el coste mensual total y el detalle por recurso. | Solo lectura | Calculadora determinista de InfraPilot. |
| `validar_peticion` | Comprueba regiones, etiquetas, recursos, límites y si el entorno `pro` requiere CAB. | Solo lectura | Validador de política ATL-INF-006. |
| `generar_terraform` | Genera el HCL a partir de la petición y de las versiones del catálogo; no lo aplica. | Solo lectura | Generador Terraform de InfraPilot. |

### Con efectos

| Herramienta | Qué hace | Solo lectura / con efectos | Sistema del cliente |
| --- | --- | --- | --- |
| `registrar_solicitud_cambio` | Registra una solicitud pendiente de aprobación y exige un plan de marcha atrás. | Con efectos: escribe en el registro de cambios; solo se llama con autorización humana explícita. | Registro de cambios de Atlántica (ATL-OPS-008). |

## 4. Bucle

- **Máximo de pasos:** 6 llamadas a herramientas por petición.
- **Termina cuando:** puede responder con resultados respaldados; necesita que el usuario complete datos; detecta un incumplimiento que debe explicar; la persona no autoriza el registro; o alcanza el máximo de pasos.
- **Si una herramienta falla:** devuelve el error al agente para que pueda corregir los argumentos y reintentar una vez. Si vuelve a fallar, detiene ese flujo, explica qué no pudo comprobar y no registra la solicitud ni presenta el resultado como satisfactorio.
- Nunca interpreta un error como validación correcta. Si no puede validar o estimar el coste, no continúa a la generación/registro que dependa de ese resultado.

## 5. Puntos de intervención humana

| Momento | Qué decide la persona | Cómo se presenta |
| --- | --- | --- |
| Faltan datos o la petición es ambigua | Completa o aclara proyecto, entorno, recursos, etiquetas u otros parámetros; el agente no los inventa. | Preguntas concretas antes de validar o generar Terraform. |
| Antes de `registrar_solicitud_cambio` | Revisa y autoriza explícitamente el resumen, la validación, el coste, el Terraform y el plan de marcha atrás. Sin confirmación no se registra nada. | Presentación de la propuesta y confirmación acción a acción. |
| Toda solicitud para `pro` | El CAB revisa y aprueba el cambio. La validación del agente o la confirmación del solicitante no sustituyen esa aprobación. | Solicitud en estado pendiente; aprobación por el proceso CAB de ATL-OPS-008. |
| Después de la aprobación | El pipeline autorizado ejecuta el cambio. | Fuera del agente y del registro de solicitudes. El agente nunca aplica ni ejecuta Terraform (ADR-002; ATL-OPS-008 §5). |

## 6. Diagrama

```mermaid
flowchart TD
    U[Usuario: petición] --> A[Agente ReAct]
    A --> Q{¿Faltan datos?}
    Q -->|Sí| ASK[Solicitar aclaración]
    ASK --> U
    Q -->|No| D{¿Qué necesita?}
    D -->|Normativa| RAG[buscar_documentacion: 5 fuentes]
    D -->|Catálogo o coste| CAT[consultar_catalogo / estimar_coste]
    D -->|Comprobar petición| VAL[validar_peticion]
    RAG --> A
    CAT --> A
    VAL -->|Error o incumplimiento| A
    VAL -->|Conforme| TF[generar_terraform]
    TF --> H{Persona revisa y confirma registro}
    H -->|No| STOP[Informar; no registrar]
    H -->|Sí| REG[registrar_solicitud_cambio]
    REG --> P{¿Entorno pro?}
    P -->|Sí| CAB[CAB revisa y aprueba]
    P -->|No| DONE[Agente informa del estado]
    CAB -->|Aprobado| PIPE[Pipeline autorizado aplica fuera del agente]
    CAB -->|Rechazado| DENIED[Informar del rechazo]
    PIPE --> DONE
```
