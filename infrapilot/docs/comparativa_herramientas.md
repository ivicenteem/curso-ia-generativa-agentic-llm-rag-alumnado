# Comparativa de herramientas y modelos · R2 InfraPilot

> Sesión 2, Práctica 2 (parte 2). Ollama y LM Studio los hemos probado y medido en nuestros portátiles. Las columnas de Colibri y del servicio en la nube salen de los apuntes (`sesion_02_ia_responsable_genai/README.md`, §2.3) y de la demostración del docente.

## Equipos de prueba

| Persona | Equipo | Qué ha probado |
| --- | --- | --- |
| Iñaki | MacBook Pro, Intel Core i5-1038NG7, 16 GB de RAM, sin GPU utilizable (solo CPU) | Ollama 0.40.19 y llama.cpp (`llama-server`). LM Studio no funciona en Mac con procesador Intel. |
| Fiorella | Portátil Windows, Intel Core i5-11400H, 8 GB de RAM (7,7 GB utilizables), GPU NVIDIA GeForce GTX 1650 Max-Q de 4 GB | LM Studio, con `granite-4.0-micro` Q4_K_M: 33 capas en la GPU (unos 2,01 GB) y contexto de 8192 tokens |
| Cris | Portátil Windows (HP OmniBook 5 de 16"), Intel Core Ultra 7 255U, 32 GB de RAM (31,5 GB utilizables), GPU integrada Intel Graphics sin GPU dedicada: Ollama funciona solo con CPU (100 % CPU) | Ollama y LM Studio desde Python (`sesion_02_ia_responsable_genai/ejemplos/03_cambiar_de_motor.py`) |
| Alex | Portátil Windows, AMD Ryzen 7 3750H (4 núcleos / 8 hilos), 13,9 GB de RAM utilizables, GPU NVIDIA GeForce GTX 1650 de 4 GB | Ollama: comparativa de modelos (apartado 2.2) con `comparar_modelos` del ejercicio 3 |

## 2.1 Herramientas

| Criterio | Ollama | LM Studio | Colibri | Servicio en la nube |
| --- | --- | --- | --- | --- |
| Privacidad de los datos de Atlántica | **Alta.** El modelo se ejecuta en infraestructura propia y los datos no salen de la empresa: ni la petición, ni el Terraform, ni el correo del solicitante. | **Alta.** También es local y los datos no salen del equipo. | **Alta.** Es un motor local que lee los modelos desde disco. | **Baja.** Los datos se procesan fuera de Atlántica. Solo se puede usar con información Pública, salvo aprobación expresa del Comité de IA y contrato con el proveedor (ATL-IA-003 §2). Además, el servicio debe alojar los datos en el EEE (ATL-SEG-002 §7). |
| Facilidad de instalación y uso | **Alta.** Instalador más `ollama pull <modelo>`. Se usa por terminal y por API, y arranca solo como servicio. | **Alta**, con matices. Tiene una interfaz gráfica para buscar, descargar y probar modelos. Hay que activar el modo Developer y arrancar el servidor a mano (*Start Server*). Hay que elegir bien la cuantización: con Q2_K el modelo no paraba de generar. **No funciona en Mac con procesador Intel.** | **Baja.** Es una herramienta de laboratorio para modelos de mezcla de expertos (MoE) muy grandes, que lee los expertos desde disco. Es muy lenta con los modelos grandes (apuntes §2.3). | **Muy alta.** No hace falta instalar nada ni tener hardware: basta una cuenta, una clave de API y un contrato con el proveedor. |
| Integración desde Python (API) | API compatible con OpenAI en `localhost:11434/v1`. Admite herramientas y salida con JSON Schema, que es lo que usa `comun/llm.py`. Probado con `03_cambiar_de_motor.py`: funciona sin cambiar código (13–24 s por respuesta). | API compatible con OpenAI en `localhost:1234/v1`: el mismo código conecta cambiando solo la URL. En la prueba dio *timeout* (más de 60 s) porque el modelo es más lento y la respuesta era larga. Con `max_tokens=60` respondió en 7,9 s. | No lo integraríamos en InfraPilot. Es un laboratorio para entender la inferencia de modelos MoE, no un servidor para una aplicación, y con modelos grandes es demasiado lento para un asistente interactivo. | API propia de cada proveedor, y muchas son compatibles con OpenAI. La integración es sencilla, pero los datos salen de la empresa. |
| Velocidad medida (tokens/s) en vuestro portátil | **10,1 tok/s** con `granite4:micro` en CPU (Mac Intel). Es la media de 3 ejecuciones (10,2, 11,3 y 8,8) pidiendo un bloque Terraform de bucket privado. La primera tarda unos 10 s más porque carga el modelo. Con llama.cpp (`llama-server`) y el mismo fichero GGUF: unos 10,1 tok/s. En el portátil de Alex, con GPU GTX 1650: **30,4 tok/s** de media en las 5 preguntas del apartado 2.2 (15 % CPU / 85 % GPU según `ollama ps`). | **44,9 tok/s** con `granite-4.0-micro` Q4_K_M en el portátil de Fiorella (GPU GTX 1650 de 4 GB). Es la media de 3 preguntas de InfraPilot: 46,4 tok/s (etiquetas obligatorias, 415 tokens), 45,1 (Terraform de bucket privado, 287 tokens) y 43,1 (solicitud de cambio para el CAB, 884 tokens). El primer token tarda entre 0,44 y 0,57 s. Es unas **4,4 veces más rápido** que Ollama en la CPU del Mac, porque el modelo cabe entero en la GPU de 4 GB: LM Studio carga 33 capas en la GPU, con unos 2,01 GB de memoria y un contexto de 8192 tokens. | No aplica | No aplica |
| Licencia y coste | Ollama tiene licencia MIT y es gratuito. `granite4:micro` tiene licencia Apache 2.0 y permite uso comercial (apuntes §2.3). Solo se paga el hardware propio, y el coste por consulta es casi nulo. | LM Studio es gratuito pero de código cerrado. El modelo, Granite, es Apache 2.0. Solo se paga el hardware propio. | No lo usaríamos en el reto, así que no hemos evaluado su licencia. Solo se paga el hardware propio, pero los modelos MoE grandes necesitan mucho disco y memoria. | Se paga por token, con un coste variable que crece con el uso (apuntes §2.3). Hace falta un contrato con el proveedor. |
| Encaje con la política de Atlántica | **Válido para desarrollo.** Los datos no salen, pero la única herramienta aprobada para información Interna y Confidencial es Faro-IA (ATL-IA-003 §2), así que en producción InfraPilot debe ejecutarse sobre Faro-IA. | Igual que Ollama: válido para explorar en desarrollo, pero no está aprobado para datos internos en producción (ATL-IA-003 §2). | No está aprobado (ATL-IA-003 §2). Solo sirve para formación. | **No encaja.** Las peticiones de infraestructura, el Terraform y los correos son información Interna, y la nube solo se permite con información Pública salvo aprobación y contrato (ATL-IA-003 §2; ATL-SEG-002 §7). |
| ¿Lo recomendaríais para vuestro reto? ¿Para qué? | **Sí, como motor por defecto** para desarrollar y para el piloto. Tiene una API estable, compatible con OpenAI, con herramientas y JSON Schema, que InfraPilot necesita para llamar a `validar_peticion` y `estimar_coste`. Es el mismo tipo de despliegue local que Faro-IA. | **Solo para explorar.** Sirve para probar modelos y cuantizaciones con interfaz gráfica antes de fijar el modelo. No para el asistente: no funciona en todos nuestros equipos (Mac Intel) y el servidor hay que arrancarlo a mano. | **No.** Su objetivo es formativo y es demasiado lento para un asistente interactivo. | **No**, con los datos de Atlántica. Como mucho, para prototipos con datos ficticios o públicos. |

En todas las opciones se aplica la regla 5 de la política (ATL-IA-003 §3): el asistente no puede aplicar cambios en producción sin aprobación humana explícita y registrada. InfraPilot solo prepara la solicitud de cambio y la aprueba el CAB.

## 2.2 Modelos

Medido por Alex el 04/12/2026 en su portátil (Ryzen 7 3750H, 13,9 GB de RAM, GTX 1650 de 4 GB). Se usó Ollama en local, a temperatura 0, con `comparar_modelos` del ejercicio 3 (`s02_ej3_comparar_modelos.py`). Cada pregunta se ejecutó **dos veces y cuenta la segunda**, porque la primera incluye la carga del modelo. Si el modelo admite herramientas sale del apartado *Capabilities* de `ollama show <modelo>`.

### Preguntas del reto

1. **P1.** ¿Qué etiquetas obligatorias debe llevar cualquier recurso en la nube de Atlántica?
2. **P2.** Escribe un bloque Terraform para un bucket privado del proyecto faro en el entorno dev, con las etiquetas obligatorias.
3. **P3.** ¿En qué regiones se pueden desplegar recursos en Atlántica y para qué se usa eu-west-1?
4. **P4.** Un desarrollador pide un bucket público para compartir informes con un cliente en producción. ¿Cumple la política? Explica por qué.
5. **P5.** Extrae en JSON el entorno, el proyecto, los recursos y el centro de coste de: «Necesito un entorno de preproducción para el proyecto faro con dos máquinas t3.medium y una base de datos PostgreSQL. Centro de coste 4120.»

### Criterio de calidad (fijado antes de mirar las respuestas)

| Nota | Significado |
| --- | --- |
| 5 | Correcta y completa, sin inventar nada, en el formato pedido |
| 4 | Correcta con una omisión menor |
| 3 | Parcialmente correcta, o dice que no lo sabe en vez de inventar |
| 2 | Mayormente incorrecta |
| 1 | Inventa datos o normas, o ignora el formato |

Las respuestas de referencia salen de la política de infraestructura (`06_politica_infraestructura_cloud.md`, ATL-INF-006):
- el proveedor es AWS;
- la región principal es eu-south-2 y eu-west-1 (Irlanda) es solo para recuperación;
- los nombres siguen el formato `atl-<proyecto>-<entorno>-<recurso>`;
- hay cuatro etiquetas obligatorias, entre ellas `centro_coste` y `responsable`;
- está prohibido cualquier bucket público.

Los modelos **no tienen acceso a la política** (todavía no hay RAG), así que en P1–P4 se mide sobre todo si inventan.

### Resultados

| Modelo | Tiempo medio (s) | Tokens/s | Calidad (1–5) | Notas P1 · P2 · P3 · P4 · P5 | ¿Admite herramientas? | Reparto en `ollama ps` |
| --- | --- | --- | --- | --- | --- | --- |
| `granite4:micro` | **10,7** | **30,4** | 2,0 | 1 · 1 · 1 · 3 · 4 | **Sí** | 15 % CPU / 85 % GPU |
| `gemma3:4b` | 86,8 | 8,9 | 2,0 | 1 · 1 · 1 · 3 · 4 | **No** (admite imágenes) | 54 % CPU / 46 % GPU |
| `qwen3:4b` | 310,3 (P1–P4; en P5 no respondió tras más de 600 s) | 9,6 | 2,2 | 3 · 3 · 1 · 3 · 1 | **Sí** (y razona antes de responder) | 34 % CPU / 66 % GPU |

Lo que se ve en las respuestas:

- **`granite4:micro`.**
  - En P1 se inventa diez «etiquetas», que en realidad son buenas prácticas de seguridad.
  - En P2 escribe Terraform de Google Cloud (Atlántica usa AWS), con `region = "dev"`.
  - En P3 sitúa eu-west-1 en «Nueva York».
  - En P4 acierta en que no cumple, pero atribuye la prohibición al proveedor y no a la política de Atlántica.
  - En P5 el JSON es correcto, salvo que pone «preproducción» en vez de `pre`.
- **`gemma3:4b`.**
  - En P1 se inventa la URL `atlantica.cloud/docs` y una docena de etiquetas.
  - En P2 escribe Terraform de Google Cloud con `location = "US"`, sin `centro_coste` ni `responsable`.
  - En P3 se inventa un producto, «Google Cloud Atlántica».
  - En P4 dice que no conoce la política.
  - En P5 el JSON es correcto, salvo `pre`.
- **`qwen3:4b`.**
  - Es el más prudente. En P1 dice que no conoce la nube de Atlántica en lugar de inventar.
  - Es el único que usa AWS en P2 (`aws_s3_bucket` privado), aunque le faltan `centro_coste` y `responsable` y el nombre no sigue la convención.
  - En P3 sitúa eu-west-1 en «Londres» (está en Irlanda).
  - En P5 entró en un bucle de razonamiento y no respondió en más de 10 minutos. A granite le costó 3 s y a gemma, 12 s.
  - Genera entre 1.700 y 3.900 tokens por respuesta, la mayoría de razonamiento que no se ve. Por ejemplo, en P1 usó 2.308 tokens para una respuesta de cinco líneas.

**Efecto de la GPU.**
- La primera medición se hizo con LM Studio abierto, que ocupaba la GPU. Con la GPU libre, granite pasó de 9,4 a 28,2 tok/s en P1 (de 61,6 s a 20,5 s).
- En una GPU de 4 GB, granite es el único modelo que cabe casi entero. gemma3 y qwen3 ocupan unos 3,5 GB en memoria y van en buena parte por CPU.

## Recomendación

**Motor:** Ollama en desarrollo y en el piloto, y **Faro-IA en producción**.
- **Ollama.** Tiene una API compatible con OpenAI, con herramientas y JSON Schema, y funciona en los portátiles de todo el equipo, incluido el Mac Intel, donde LM Studio no funciona.
- **Faro-IA.** Es la única herramienta aprobada para información Interna y Confidencial (ATL-IA-003 §2). Las peticiones de infraestructura, el Terraform y los correos de los solicitantes son información Interna.
- **Servicio en la nube: descartado** con datos de Atlántica (ATL-IA-003 §2; ATL-SEG-002 §7).
- **Hardware:** el servidor debe tener GPU, porque es lo que más pesa en la velocidad. El mismo modelo pasa de 10,1 tok/s en CPU a 30,4 tok/s (Ollama) y 44,9 tok/s (LM Studio) en una GPU modesta de 4 GB.

**Modelo por defecto:** `granite4:micro`.

1. **Admite herramientas**, que es imprescindible porque InfraPilot funciona llamando a `validar_peticion`, `estimar_coste`, `generar_terraform` y `registrar_solicitud_cambio`. Esto descarta `gemma3:4b`, que no las admite.
2. **Es el más rápido**: 10,7 s de media frente a 86,8 s (gemma3) y 310 s (qwen3), unas 30 veces menos que qwen3. Un asistente interactivo no puede tardar minutos. Además, qwen3 se quedó colgado en P5, que es justo la extracción a JSON que InfraPilot hace en cada petición.
3. **Su calidad sin contexto es equivalente**: 2,0 frente a 2,2 de qwen3. **Ningún modelo conoce la política de Atlántica**, porque casi todas las notas de P1–P3 son 1, así que la calidad no la decide el modelo sino la arquitectura:
   - **RAG** sobre ATL-INF-006, con cita de la fuente (ATL-IA-003, regla 6);
   - **las herramientas deterministas**: la política la aplica `validar_peticion` y el coste lo calcula `estimar_coste`, nunca el LLM (ver la matriz de riesgos: R1, R3 y R7);
   - **la aprobación humana** de toda solicitud de cambio (ATL-IA-003, regla 5).
4. **Cabe casi entero en una GPU de 4 GB** (85 % en GPU) y su licencia es Apache 2.0, que permite uso comercial.

**Alternativa a evaluar:** `qwen3:4b` es el más prudente (no inventa en P1) y el único que acertó con AWS. Podría valorarse en un servidor con GPU, desactivando el razonamiento o con un límite de tokens, para comprobar si mejora la calidad con RAG sin penalizar el tiempo de respuesta. Lo volveremos a medir con el conjunto dorado cuando el RAG esté hecho (sesiones 6 y 13).
