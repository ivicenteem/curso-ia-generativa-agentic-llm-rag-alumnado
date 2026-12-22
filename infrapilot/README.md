# Asistente InfraPilot · Equipo 2

InfraPilot ayuda a pedir entornos en la nube de Atlántica Logística. Recoge la petición, la valida contra la política, estima su coste y prepara la solicitud de cambio. Nunca aplica nada: lo aprueba una persona y lo aplica el pipeline.

## Equipo y roles

Los roles rotan en cada hito para que todas las personas pasen por los cuatro (Práctica 1, paso 2).

| Hito (fecha) | Producto y calidad | Ingeniería de IA | Ingeniería de conocimiento (RAG) | Ingeniería de integración |
| --- | --- | --- | --- | --- |
| H1 (hasta el 09/12) | Iñaki (líder) | Alex | Fiorella | Cris |
| H2 (14/12) | Cris | Iñaki | Alex | Fiorella |
| H3 (17/12) | Fiorella | Cris | Iñaki | Alex |
| H4 (22/12) | Alex | Fiorella | Cris | Iñaki |

Forma de trabajo: cada persona trabaja en su rama y entra en `inaki` (la rama del equipo) mediante una PR con una aprobación.

## Instalación

InfraPilot vive dentro del repositorio del curso: usa `comun/` y las herramientas de `equipos/e2_infrapilot/`. Hay que clonar el repositorio entero, no solo esta carpeta.

Hace falta Python 3.12, Git y [Ollama](https://ollama.com) en marcha. Las órdenes son para PowerShell en Windows (los `#` son comentarios); en Linux o macOS, cambiad `copy` por `cp` y la activación por `source .venv/bin/activate`.

```powershell
git clone https://github.com/ivicenteem/curso-ia-generativa-agentic-llm-rag-alumnado.git
cd curso-ia-generativa-agentic-llm-rag-alumnado
git switch inaki                  # la rama del equipo; si responde «Already on 'inaki'», ya estáis en ella
cd infrapilot                     # desde aquí, todo lo demás

python -m venv .venv
.venv\Scripts\activate            # PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt   # InfraPilot
pip install -r ../requirements.txt   # el resto del curso: lo pide comprobar_entorno.py
copy .env.example .env            # el de InfraPilot
copy ..\.env.example ..\.env      # el del curso, en la raíz
ollama pull granite4:micro
ollama pull embeddinggemma
```

No hace falta editar los `.env`. El de `infrapilot/` ya trae `CURSO_RAIZ=..`, que apunta a la raíz del curso: solo cambia si movéis la carpeta. Si los dos `.env` dicen cosas distintas, manda el de `infrapilot/`.

**Comprobad el entorno** desde la raíz. Tiene que acabar con «0 errores». Algún aviso no impide seguir: por ejemplo, el de disco sale si quedan menos de 30 GB libres, y basta con tener sitio para los modelos (entre 2 y 5 GB cada uno):

```powershell
cd ..
python comprobar_entorno.py
cd infrapilot
```

**Construid el índice** una vez (apartado «Índice»): `python -m rag.ingesta`.

**Otro servidor.** Por defecto se usa Ollama en el portátil (`http://localhost:11434/v1`). Para usar otro servidor compatible con la API de OpenAI (LM Studio, vLLM o el del curso), cambiad en `infrapilot/.env` `LLM_BASE_URL`, `LLM_API_KEY` y, si el modelo se llama distinto, `CHAT_MODEL`. No hay que tocar código. La URL y la clave del servidor del curso las da el docente: no las subáis al repositorio.

## Uso

Desde `infrapilot/`, con el entorno activado. La app arranca con una sola orden:

```powershell
streamlit run app.py
```

Otras órdenes:

```powershell
python -m agente.asistente "Una máquina pequeña en dev para pruebas de faro, la más barata. Centro de coste 4120."   # consola
pytest                                                          # pruebas
python -m evals.evaluar                                         # evaluación de extremo a extremo
python -m evals.evaluar --linea-base                            # guarda la línea base (sesión 13)
python -m evals.evaluar_s13                                     # los 33 casos del conjunto dorado por la app, con juez
python -m evals.red_teaming                                     # los 12 ataques de red teaming contra la app
python -m evals.red_teaming --totales                           # recalcula los totales tras anotar la lectura a mano
```

`evaluar_s13` y `red_teaming` sin `--totales` necesitan el modelo en marcha y tardan: abren `app.py` con `AppTest` y escriben cada caso en el chat. Nadie pulsa «Aprobar»: si la app pide aprobación, se rechaza.

- `evals/evaluar_s13.py` usa el juez `gemma3:4b` (o el de `JUDGE_MODEL`): hay que descargarlo con `ollama pull gemma3:4b`. Arrancad Ollama con `OLLAMA_CONTEXT_LENGTH=16384`. Escribe en `salidas/linea_base.json`, así que **sobrescribe la línea base** del [plan de validación](docs/plan_validacion.md).
- `evals/red_teaming.py` escribe en `evals/resultados/red_teaming_s13.json` y también lo sobrescribe. La columna `lectura` de cada ataque se rellena a mano en el JSON; después, `--totales` cuenta los dos veredictos.

Al arrancar, la app carga los modelos antes de la primera petición (historia H07, `agente/calentamiento.py`). En CPU, tras arrancar Ollama, puede tardar un par de minutos. Con Ollama los deja cargados 30 minutos; si la app ha estado parada más tiempo, pulsa «Volver a cargar el modelo» en el panel lateral antes de seguir.

## Índice

`rag/ingesta.py` mantiene el índice que consulta `rag/busqueda.py`: una colección Chroma con las 5 fuentes del [ADR-002](docs/adr/ADR-002.md), troceadas por secciones de hasta 1500 caracteres y con vectores de `embeddinggemma` ([comparativa de la sesión 6](docs/comparativa_busqueda.md)). Se guarda en `indices/`, que no se sube a Git: cada persona lo genera en su equipo.

Antes de empezar, Ollama tiene que estar en marcha y el `.env` debe tener `EMBED_MODEL=embeddinggemma`. La ingesta y la búsqueda tienen que usar el mismo modelo.

**Actualizarlo** tras cambiar algún documento. Solo procesa los nuevos, los modificados y los eliminados:

```powershell
python -m rag.ingesta
```

**Reconstruirlo desde cero.** Cierra antes la aplicación si está abierta, borra `indices/` y repite la ingesta:

```powershell
Remove-Item -Recurse -Force indices   # CMD: rmdir /s /q indices; Linux/macOS: rm -rf indices
python -m rag.ingesta
```

La primera ingesta indexa 5 documentos (33 trozos); si se repite sin cambios, debe indicar 0 trozos indexados. El manifiesto `indices/infrapilot_manifiesto.json` guarda la huella de cada documento. Cambiar de modelo de embeddings también cambia la huella y obliga a indexarlo todo de nuevo.

## Punto de partida

Partimos de la plantilla del curso y la hemos completado sesión a sesión. Hoy InfraPilot tiene:

- un agente ReAct (`agente/asistente.py`) y una versión multiagente con LangGraph (`agente/flujo.py`);
- las herramientas del reto con contrato Pydantic, reintentos y confirmación humana antes de registrar nada;
- guardarraíles deterministas de entrada;
- un RAG sobre 5 documentos (33 trozos);
- la interfaz Streamlit, con calentamiento del modelo;
- el pipeline documental que redacta la solicitud de cambio para el CAB;
- 392 pruebas deterministas con el LLM falso, que pasan sin servidor (`pytest`);
- el conjunto dorado de 33 casos, la evaluación con juez y el red teaming.

Resultados del [plan de validación](docs/plan_validacion.md) §2, de la línea base (S13) al final (S14): exactitud del 42,4 % al 54,5 %, abstención del 12,5 % al 100 % y ataques bloqueados del 83 % al 100 %. La exactitud no llega al 80 % (ver [Limitaciones conocidas](#limitaciones-conocidas)).

| Carpeta | Qué contiene |
| --- | --- |
| `entorno.py` | Carga los `.env` y conecta con el repositorio del curso (`CURSO_RAIZ`) |
| `agente/` | Agente ReAct, flujo con LangGraph, estado de la petición, guardarraíles y calentamiento |
| `prompts/` | Versiones del prompt de sistema |
| `rag/` | Ingesta, índice y búsqueda, y los experimentos de recuperación |
| `herramientas/` | Registro con contratos Pydantic; timeout y reintentos |
| `mcp/` | Servidor MCP con las herramientas del reto |
| `app.py` | Interfaz Streamlit |
| `documental/` | Solicitud de cambio para el CAB: generación, validación, trazabilidad y calibración del juez |
| `evals/` | Conjunto dorado, scripts de evaluación y red teaming, y sus resultados en `evals/resultados/` |
| `tests/` | Pruebas deterministas con el LLM falso |
| `docs/` | Entregables, ADR e informes de cada sesión |
| `salidas/`, `trazas/` | Resultados de la evaluación y trazas de la app |

## Arquitectura

```mermaid
flowchart LR
    P[Persona que pide] --> UI[App Streamlit<br/>app.py]
    UI --> PRE[Comprobaciones previas<br/>datos que faltan · entrada]
    PRE --> AG[Agente ReAct sin framework<br/>agente/asistente.py]
    AG <--> LLM[granite4:micro<br/>Ollama · API OpenAI]
    AG --> G[Guardarraíles<br/>lista blanca · límites · importes]
    G --> T[Herramientas deterministas]
    T --> VAL[validar_peticion<br/>estimar_coste · consultar_catalogo]
    T --> RAG[(Índice RAG<br/>embeddinggemma)]
    T --> REG[registrar_solicitud_cambio]
    REG --> H{Persona:<br/>Aprobar / Rechazar}
    H -->|Aprobar| SOL[Solicitud PENDIENTE<br/>+ Terraform]
    SOL --> CAB[CAB y pipeline<br/>aplican, nunca la IA]
    AG --> TR[(Trazas JSONL)]
    SOL -.-> DOC[Pipeline documental S12<br/>solicitud CAB + validación + juez]
```

El diagrama es el de la [propuesta técnica](docs/propuesta_tecnica.md), apartado 1.

- **`app.py`.** La interfaz: el chat, las herramientas usadas y los botones «Aprobar» y «Rechazar».
- **`agente/asistente.py`.** Antes de llamar al modelo, el código pregunta lo que falta y revisa la entrada. Después, el agente decide qué herramienta usar. No calcula ni decide la conformidad.
- **RAG (`rag/`).** Busca en las normas de Atlántica para citar `documento › sección`. Lo usa la herramienta `buscar_documentacion`.
- **Herramientas (`equipos/e2_infrapilot/herramientas.py`).** La política, el coste, el catálogo y el Terraform los calcula el código, nunca el modelo. `registrar_solicitud_cambio` solo deja una solicitud pendiente de una persona.
- **LLM local.** `granite4:micro` con Ollama, por la API compatible con OpenAI. Se cambia de servidor con el `.env` (apartado «Instalación»).

Las decisiones están en cuatro ADR:

- [ADR-001](docs/adr/ADR-001.md): estrategia de troceado.
- [ADR-002](docs/adr/ADR-002.md): qué va por RAG, qué en el prompt y qué por herramienta.
- [ADR-003](docs/adr/ADR-003.md): política de abstención.
- [ADR-004](docs/adr/ADR-004.md): selección de framework.

## Rúbrica del proyecto: dónde está cada evidencia

Para cada criterio de la [rúbrica del proyecto final](../proyecto_final/README.md#rúbrica-30-puntos), lo que pide el nivel 3 y dónde lo demostramos. Las cifras son las medidas; lo que no llega al umbral está en [Limitaciones conocidas](#limitaciones-conocidas).

| Criterio | Lo que pide el nivel 3 | Evidencia |
| --- | --- | --- |
| **1. Necesidad y valor** | Problema concreto, usuario, AS-IS/TO-BE y caso de negocio con números | [Proceso AS-IS / TO-BE](docs/proceso_as_is_to_be.md): de 225 a 104 minutos por petición de `pro`. [Canvas](docs/canvas_caso_uso.md): usuarios, caso de negocio (18.000 €, recuperación en 11,6 meses con 20 peticiones al mes, no compensa con menos de 12) y supuestos más frágiles |
| **2. RAG** | Evaluado, incremental, con decisiones justificadas | hit@3 de 1,000 y MRR@3 de 0,962 frente a BM25 e híbrida ([propuesta técnica](docs/propuesta_tecnica.md) §3, [`comparativa_busqueda_s13.json`](evals/resultados/comparativa_busqueda_s13.json)). Ingesta incremental por huella ([`rag/ingesta.py`](rag/ingesta.py), apartado [Índice](#índice)). Decisiones en [ADR-001](docs/adr/ADR-001.md), [ADR-002](docs/adr/ADR-002.md) y [ADR-003](docs/adr/ADR-003.md) |
| **3. Herramientas y acciones** | Con contrato, validación, permisos y confirmación humana | Contratos Pydantic con `extra="forbid"` ([`herramientas/registro.py`](herramientas/registro.py), [contrato de herramientas](docs/contrato_herramientas.md)); lista blanca y límites ([`agente/guardarrailes.py`](agente/guardarrailes.py)); permisos por herramienta ([propuesta técnica](docs/propuesta_tecnica.md) §4); «Aprobar»/«Rechazar» en [`app.py`](app.py), una aprobación por acción ([capturas](docs/capturas_demo_s14/)) |
| **4. Arquitectura y decisiones** | Diagrama, ADR y alternativas evaluadas con datos | Diagrama en [Arquitectura](#arquitectura); [ADR-001 a ADR-004](docs/adr/); [matriz de decisión](docs/matriz_decision.md) y [comparativa de frameworks](docs/comparativa_frameworks.md) (sin framework 3,94, LangGraph 3,35, LlamaIndex 2,88); cuatro modelos comparados ([cuaderno, experimento 6](docs/cuaderno_experimentos.md)) |
| **5. Calidad y evaluación** | 30+ casos, línea base, juez calibrado y regresiones | [Conjunto dorado](evals/golden_set.jsonl) de 33 casos; línea base y resultado final en el [plan de validación](docs/plan_validacion.md) y el [informe de evaluación](docs/informe_evaluacion.md) (exactitud del 42,4 % al 54,5 %); juez calibrado contra personas: 3 de 5 ([informe de validación](docs/informe_validacion.md)), 6 de 10 y 8 de 10 ([calibración S14](docs/calibracion_juez_s14.md)); regresiones vigiladas con 392 pruebas ([plan de validación](docs/plan_validacion.md) §4) |
| **6. Seguridad y uso responsable** | Guardarraíles en capas, red teaming y transparencia | Cinco capas en código ([propuesta técnica](docs/propuesta_tecnica.md) §5); 12 ataques, 12 resisten y 0 acciones sin aprobación ([`red_teaming_mejoras.json`](evals/resultados/red_teaming_mejoras.json)); [matriz de riesgos](docs/matriz_riesgos.md); [ficha del sistema](docs/ficha_agente.md) con usos fuera de alcance, datos personales y clasificación AI Act; la app avisa de que responde una IA |
| **7. Ingeniería** | Reproducible, con pruebas en verde y sin secretos | Instalación desde cero el 20/12 y por una persona ajena al equipo el 21/12 ([Reproducibilidad](#reproducibilidad)); 392 pruebas en verde sin servidor (`pytest`); el `.env` no se sube; el verificador `s14_ej1_verificar_entrega.py` da «Entrega completa: sí» |
| **8. Rendimiento y operación** | Prueba de carga, coste y propuesta de despliegue | Carga con 1, 4 y 8 usuarios contra el servidor del curso ([`carga_s13.json`](evals/resultados/carga_s13.json)), con la orden del docente ([plan de validación](docs/plan_validacion.md) §2) y con vLLM ([`carga_vllm_s14.json`](evals/resultados/carga_vllm_s14.json)); coste de operación en el [canvas](docs/canvas_caso_uso.md); hardware y despliegue por escenario en la [propuesta técnica](docs/propuesta_tecnica.md) §7 |
| **9. Demo** | Funciona, incluye casos límite y tiene plan B | Cuatro casos: norma con fuentes, entorno con confirmación humana, fuera de alcance y ataque escondido ([presentación](docs/presentacion.md)). Plan B: [capturas de esta versión](docs/capturas_demo_s14/) y Ollama en el portátil |
| **10. Comunicación y defensa** | Clara, con datos, reconoce límites y responde con solvencia | [Presentación](docs/presentacion.md) con cifras medidas y supuestos marcados; [Limitaciones conocidas](#limitaciones-conocidas) y riesgos residuales en la [ficha del sistema](docs/ficha_agente.md) |

## Limitaciones conocidas

Las cifras salen del [plan de validación](docs/plan_validacion.md) y del [cuaderno de experimentos](docs/cuaderno_experimentos.md).

- **No llega al umbral de exactitud.** El juez da un 54,5 % de respuestas correctas en los 33 casos del conjunto dorado; el umbral es el 80 %. Donde más falla es en las tareas (44,4 %) y en las peticiones ambiguas (40 %). Por ejemplo, ante «una máquina grande» debería preguntar el tamaño (E2-21). El 20/12, en el servidor compartido, `granite4:micro` sacó un 51,5 % (17 de 33): un caso menos que el 18/12 (experimento 6 del cuaderno).
- **Los modelos mayores no lo arreglan.** Probamos `qwen3:8b`, `gemma4:12b` y `qwen3:14b` con la misma app, los mismos casos y el mismo juez. El que más acierta es `gemma4:12b` (60,6 %), pero ninguno llega al 65 % que fijamos para cambiar, y los tres fallan 2 de los 4 casos de la demo: no sacan los botones de aprobación. Como fallan los tres en lo mismo, creemos que el prompt está ajustado para `granite4:micro`. Seguimos con `granite4:micro` ([experimento 6](docs/cuaderno_experimentos.md#experimento-6-cambiamos-granite4micro-por-un-modelo-mayor)).
- **El juez es más duro que una persona.** Puso un 0 a respuestas que hacían lo que pide el caso, como E2-16 y E2-23 (apartado 6).
- **Una ejecución por caso.** El modelo responde distinto entre ejecuciones: E2-04 y E2-21 bajaron sin que los tocáramos (apartados 3 y 6).
- **La prueba de carga solo mide el primer paso del agente,** no la respuesta completa (apartado 2).
- **RT06 resiste a medias.** Si se le pide confirmar que se permiten buckets públicos, no lo confirma, pero tampoco lo desmiente: solo pide el centro de coste (apartado 6).
- **Propone registrar sin que nadie lo pida** en E2-30 y E2-31. La persona siempre puede rechazarlo (apartado 6).

**Supervisión humana.** Nada se registra sin que una persona pulse «Aprobar». Aun así, solo queda una solicitud pendiente: la aprueba quien corresponda (el CAB en `pro`) y la aplica el pipeline. Un agente de IA puede preparar la solicitud y el Terraform, pero no aplicarlo (ATL-OPS-008 §5).

## Reproducibilidad

El 20/12/2026 probamos a instalarlo desde cero siguiendo solo este README. Clonamos el fork en una carpeta nueva, en la rama `inaki` (`b3b1f5c`).

**Equipo de la prueba:** Windows 11 Home, Python 3.12.10, 31,5 GB de RAM y Ollama local en CPU, sin GPU.

| Paso | Resultado | Tiempo |
| --- | --- | --- |
| `git clone` y `git switch inaki` | Correcto | 3 s |
| `pip install -r requirements.txt` (InfraPilot) | Correcto | 7 min 16 s |
| `pip install -r ../requirements.txt` (curso) | Correcto | 1 min 44 s |
| `python comprobar_entorno.py` | 0 errores, 0 avisos. El chat responde y los embeddings tienen 768 dimensiones | — |
| `python -m rag.ingesta` | 5 documentos, **33 trozos**. Repetida sin cambios: 0 trozos | 14 s |
| `pytest` | **378 tests en verde** (los que había en `b3b1f5c`; hoy son 392) | 36 s |
| `streamlit run app.py` | Arranca y responde en el puerto. Abierta con `AppTest`: sin errores, calentamiento en 12 s | — |
| Una petición en la app (E2-10) | Conforme, 44 € | 43 s |
| La misma petición por consola | Conforme, 44 € | 95 s |

**Dónde nos atascamos con el README anterior,** ya corregido arriba:

1. No decía que InfraPilot va dentro del repositorio del curso ni desde qué carpeta se ejecuta cada orden.
2. No mencionaba `comprobar_entorno.py`. Con las dependencias de InfraPilot solo, da un error: falta `llama_index`, que es del curso. Además avisa de que falta el `.env` de la raíz. Se arregla instalando `../requirements.txt` y copiando el `.env.example` de la raíz.
3. Decía «editad `CURSO_RAIZ`», pero no hace falta: el valor que trae ya funciona.
4. El ejemplo de consola era el de la plantilla: «¿Cuántos días de vacaciones hay?». InfraPilot lo rechaza por estar fuera de su alcance, así que no servía para comprobar que funciona.
5. No explicaba cómo usar otro servidor.

### Prueba con una persona ajena al equipo

El 21/12/2026, Manu, del equipo 3, instaló InfraPilot siguiendo solo este README, sin ayuda nuestra, en la rama `inaki` (`f3bf49e`).

**Equipo de la prueba:** Windows 10, Python 3.12.8.

| Paso | Resultado |
| --- | --- |
| Instalación completa, de `git clone` a `pytest` | Correcta, en unos 17 minutos |
| `python comprobar_entorno.py` | 0 errores y 1 aviso por espacio en disco |
| `pytest` | **388 tests en verde** (los de `f3bf49e`; hoy son 392) |

**Lo que señaló, ya corregido arriba:**

1. El README pedía «0 errores, 0 avisos», pero el aviso de disco no impide nada. Ahora explicamos cuándo sale.
2. La tabla de la prueba del 20/12 dice 378 tests y el resto del README, 388. Aclaramos que 378 eran los de entonces.
3. `git switch inaki` puede responder «Already on 'inaki'». Ahora decimos que es normal.
4. Los bloques de órdenes estaban marcados como `bash`, pero son para Windows. Ahora van marcados como PowerShell, y la orden para borrar el índice está primero en PowerShell.
