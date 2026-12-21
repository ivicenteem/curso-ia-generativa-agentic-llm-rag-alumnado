# Cuaderno de experimentos · R2 InfraPilot

> Sesión 3, Práctica 3 (el experimento 6 se añadió en la sesión 14). Cada experimento sigue la estructura **hipótesis (escrita antes de medir) → método → resultados en tabla → interpretación → conclusión**. Al final, la sección «Decisiones para el asistente» recoge lo que aplicamos a InfraPilot. Todo se midió en nuestros portátiles con los ejercicios de la sesión 3 (`sesion_03_llm_tokens_contexto/ejercicios/`) y los ejemplos del curso, sin capturas de pantalla: los datos están en las tablas.

## Equipos de medida

| Persona | Equipo | Experimento |
| --- | --- | --- |
| Fiorella | Portátil Windows, Intel Core i5-11400H, 8 GB de RAM (7,7 GB utilizables), NVIDIA GeForce GTX 1650 Max-Q de 4 GB | 1. Tokens |
| Alex | Portátil Windows, AMD Ryzen 7 3750H (4 núcleos / 8 hilos), 13,9 GB de RAM utilizables, NVIDIA GeForce GTX 1650 de 4 GB | 2. Memoria |
| Iñaki | MacBook Pro, Intel Core i5-1038NG7, 16 GB de RAM, sin GPU utilizable (solo CPU) | 3. Aguja en el pajar (y recuentos de gemma3 y qwen3 del experimento 1) y 6. Cambio de modelo |
| Cris | Portátil Windows 11 (HP OmniBook 5 de 16"), Intel Core Ultra 7 255U, 32 GB de RAM (31,5 GB utilizables), GPU integrada Intel Graphics (Ollama solo con CPU) | 4. Temperatura y 5. Portátil frente a servidor |

Motor en todos los casos: Ollama en local, con `granite4:micro` (Q4_K_M) como modelo principal. Excepción: la fila del servidor del experimento 5 y todo el experimento 6, medidos por Iñaki desde su MacBook contra el Ollama del servidor compartido del curso.

## Resumen

| N.º | Experimento | Pregunta del reto | Respuesta corta |
| --- | --- | --- | --- |
| 1 | Tokens en español, inglés, código y tablas | ¿Cuántos tokens ocupan nuestros documentos? ¿Cuánto costaría en un servicio de pago? | Los tres documentos ocupan unos 2.220 tokens con tiktoken y unos 2.550 con granite. Costaría 0,86 €/mes, pero la política no permite la nube |
| 2 | Memoria de tres modelos con tres contextos | ¿Qué modelo y qué contexto máximo en el portátil? | `granite4:micro` con 8K: 2,9 GiB y el 75 % en una GPU de 4 GB. El cálculo acierta con menos de un 7 % de error |
| 3 | La aguja en el pajar | ¿Qué `num_ctx`? ¿Caben los documentos o hace falta RAG? | 2048 recorta e inventa; con 4096 y 8192 acierta 18 de 18. Los documentos caben hoy; RAG cuando crezcan |
| 4 | Diversidad con tres temperaturas | ¿Qué temperatura para cada tarea? | 0,0 para extraer (con esquema Pydantic) y explicar normativa; 0,3–0,5 para redactar. Los nombres no los genera el modelo |
| 5 | Portátil frente a servidor compartido | ¿Qué hacemos en local y qué en el servidor? | 11 tokens/s en CPU, 30–45 con GPU de portátil y **112,5 en el servidor** (`qwen3:8b`: 61,5). En local, lo corto y el desarrollo; en el servidor, las evaluaciones, lo largo, la demo y el modelo mayor |
| 6 | `granite4:micro` frente a `qwen3:8b`, `gemma4:12b` y `qwen3:14b` en la app | ¿Cambiamos a un modelo mayor antes de la demo? | No. El que más acierta es `gemma4:12b` (60,6 % frente a 51,5 %), pero ninguno llega al 65 % fijado y los tres fallan 2 de los 4 casos de la demo: no sacan los botones de aprobación |

## Experimento 1. Tokens en español, inglés, código y documentos de InfraPilot

**Equipo de medida (Fiorella, InfraPilot):** Intel Core i5-11400H, 8 GB de RAM, NVIDIA GTX 1650 de 4 GB · `tiktoken` (`o200k_base`) y Ollama con `granite4:micro` · 04/12/2026.

### Hipótesis

Antes de medir, esperamos que el español use más tokens por palabra que el inglés, porque los tokenizadores suelen estar más representados por el inglés. También esperamos que el código y las tablas con identificadores, cifras y formato Markdown gasten muchos tokens respecto a sus palabras separadas por espacios: los nombres raros y símbolos pueden dividirse en varios tokens. La política, el catálogo y el procedimiento completos deberían caber juntos en una ventana de contexto de 4.096 tokens.

### Método

- **Herramienta y codificación:** `comparar_textos` y `coste_mensual` de `s03_ej1_tokens.py`, con `tiktoken` y `o200k_base`.
- **Repeticiones:** tres llamadas a `comparar_textos` con las mismas entradas; las tres devolvieron los mismos resultados.
- **Palabras:** separadas con `str.split()`; las tasas son tokens/palabra y se redondean a dos decimales. Los documentos se midieron como Markdown leído en UTF-8.
- **Muestras breves:** el párrafo de alcance de ATL-INF-006 y una traducción propia al inglés; el contenido, sin cercas Markdown, del bloque Terraform de ATL-INF-007; y la tabla de costes de ATL-INF-006.
- **Muestras completas:** ATL-INF-006 (`06_politica_infraestructura_cloud.md`), ATL-INF-007 (`07_catalogo_modulos_terraform.md`) y ATL-OPS-008 (`08_procedimiento_gestion_cambios.md`), incluidos sus encabezados y formato Markdown.
- **Recuento del modelo:** se ejecutó `python sesion_03_llm_tokens_contexto/ejemplos/02_tokens_del_modelo.py`. El ejemplo usa su texto configurado, `11_politica_vacaciones_teletrabajo.md`, `num_ctx=4096` y `num_predict=1`; se tomó el resultado de `granite4:micro`. El ejemplo hizo una llamada por modelo. También se midió una petición InfraPilot real con Granite, `num_ctx=4096`, `num_predict=160` y `temperature=0`.
- **Coste:** petición típica formada por la política completa, el catálogo completo y la pregunta indicada en Resultados. Para el coste se usan los tokens de entrada y la respuesta generada contados con `o200k_base`, 50 peticiones/día, 22 días y tarifas orientativas de 0,40 €/millón de tokens de entrada y 1,60 €/millón de salida.

Extracto español medido:

> Se aplica a todos los recursos que Atlántica Logística despliega en su proveedor de nube pública (AWS). Toda la infraestructura se define como código con **Terraform** usando los módulos del catálogo aprobado (ATL-INF-007). No se crean recursos a mano desde la consola, salvo en emergencias registradas.

Traducción usada:

> It applies to all resources that Atlántica Logistics deploys in its public cloud provider (AWS). All infrastructure is defined as code with **Terraform** using the modules in the approved catalog (ATL-INF-007). Resources are not created manually from the console, except in recorded emergencies.

Bloque Terraform medido, sin cercas Markdown:

```hcl
source = "git::https://git.atlantica.example/infra/modulos.git//<modulo>?ref=v<version>"
```

La tabla de costes de ATL-INF-006 se midió incluyendo su sintaxis Markdown, pero sin las cercas que la muestran aquí:

```text
| Entorno | Coste mensual estimado que puede aprobar el responsable del proyecto |
| --- | --- |
| `dev` | Hasta 300 € |
| `pre` | Hasta 800 € |
| `pro` | Siempre pasa por el Comité de Cambios (CAB) |
```

### Resultados

Recuentos de `o200k_base`:

| Texto medido | Palabras | Tokens | Tokens/palabra |
| --- | ---: | ---: | ---: |
| Párrafo de ATL-INF-006 (español) | 46 | 63 | 1,37 |
| Traducción del párrafo (inglés) | 43 | 57 | 1,33 |
| Bloque Terraform (sin cercas Markdown) | 3 | 27 | 9,00 |
| Tabla de costes de ATL-INF-006 (Markdown) | 45 | 59 | 1,31 |
| Documento completo 06 · ATL-INF-006 | 459 | 787 | 1,71 |
| Documento completo 07 · ATL-INF-007 | 548 | 968 | 1,77 |
| Documento completo 08 · ATL-OPS-008 | 320 | 467 | 1,46 |
| 06 + 07 + 08 concatenados con una línea en blanco | 1.327 | 2.223 | 1,68 |

La suma aritmética de los tres recuentos individuales es **2.222 tokens** (787 + 968 + 467). Al concatenar los textos con una línea en blanco y volver a tokenizar, el resultado reproducible fue **2.223 tokens**; el tokenizer puede segmentar de forma distinta en las uniones.

Comparación del ejemplo `02_tokens_del_modelo.py`:

| Contador | Texto configurado por el ejemplo | Tokens |
| --- | --- | ---: |
| `tiktoken` (`o200k_base`) | ATL-OPS-011, política de vacaciones y teletrabajo | 473 |
| `granite4:micro` (`prompt_eval_count`) | El mismo texto, incluido el formato de chat | 573 |
| `gemma3:4b` (`prompt_eval_count`) | El mismo texto, incluido el formato de chat | 518 |
| `qwen3:4b` (`prompt_eval_count`) | El mismo texto, incluido el formato de chat | 573 |

Los recuentos de `gemma3:4b` y `qwen3:4b` se midieron en el portátil de Iñaki (MacBook Pro Intel, 16 GB), porque esos modelos no estaban instalados en el de Fiorella. En ese equipo, `granite4:micro` dio también **573 tokens**: el mismo valor que en el portátil de Fiorella, así que la medida es reproducible.

En esa comparación, Granite y Qwen3 contaron 100 tokens más que `tiktoken` (+21,1 % respecto a 473) y Gemma3, 45 más (+9,5 %). **Cada modelo tiene su propio tokenizador** (apuntes de la sesión 3): el mismo texto ocupa distinto según el vocabulario con el que se entrenó cada uno. El ejemplo estima que la plantilla de chat añade unos 30 tokens fijos para su prueba corta; el resto de la diferencia muestra que `o200k_base` es una referencia, no el tokenizador exacto de Granite.

Petición típica medida para el coste:

> **Pregunta:** ¿Qué requisitos debo cumplir para desplegar infraestructura en producción y tramitar el cambio? Responde en un máximo de 40 palabras.

| Medición de la petición típica | Tokens |
| --- | ---: |
| Entrada completa: ATL-INF-006 + ATL-INF-007 + pregunta y etiquetas de contexto (`o200k_base`) | 1.794 |
| Entrada informada por Granite (`prompt_eval_count`, incluye chat) | 2.010 |
| Respuesta breve real de Granite, contada con `o200k_base` | 41 |
| Respuesta informada por Granite (`eval_count`) | 52 |

La respuesta generada fue: “Para desplegar infraestructura en producción, sigue la política ATL-INF-006, utiliza módulos aprobados del catálogo ATL-INF-007, y sigue el Procedimiento de gestión de cambios ATL-OPS-008.”

| Cálculo orientativo | Resultado |
| --- | ---: |
| Peticiones mensuales: 50 × 22 | 1.100 |
| Coste mensual de entrada: 1.794 × 0,40 €/millón × 1.100 | 0,79 € |
| Coste mensual de salida: 41 × 1,60 €/millón × 1.100 | 0,07 € |
| **Coste mensual estimado** | **0,86 €** |

El cálculo usa los recuentos `o200k_base` de esta petición y redondea solo el total mensual. Los precios son orientativos; el coste real depende del tokenizador y las tarifas del proveedor.

### Interpretación

- **Los modelos leen tokens, no palabras.** El tokenizador trocea el texto en subpalabras (BPE) con un vocabulario fijo aprendido en el entrenamiento (apuntes de la sesión 3, §3.2 Tokenización):
  - las secuencias frecuentes son un solo token;
  - las raras se parten en varios.
- **Por qué el español cuesta algo más que el inglés.** El vocabulario se aprendió con más texto en inglés, así que más palabras españolas se trocean. En nuestro párrafo la diferencia es pequeña (1,37 frente a 1,33) porque buena parte del texto son términos que cuestan lo mismo en los dos idiomas: AWS, Terraform, ATL-INF-007.
- **Por qué el código se dispara.** Una URL de módulo con `::`, `//`, `<modulo>` y `?ref=` es una sola «palabra» separada por espacios, pero el tokenizador apenas la ha visto entera y la parte en 27 trozos. En InfraPilot esto importa: el HCL generado y los identificadores de módulos y recursos ocupan más contexto y más salida que la prosa.
- **Por qué las tablas salen baratas.** Las barras, los guiones y las celdas cortas de Markdown son secuencias muy frecuentes y casi todas valen un token. La tasa por palabra baja (1,31), aunque el formato no es gratis.
- **Cada modelo tiene su tokenizador y su plantilla de chat.**
  - El mismo texto ocupa 473 tokens en `o200k_base`, 518 en `gemma3:4b` y 573 en `granite4:micro` y `qwen3:4b`.
  - Además, la plantilla de chat añade tokens especiales de rol.
  - Por eso `tiktoken` solo sirve como estimación. El límite real lo marca `prompt_eval_count` frente a `num_ctx`, como se ve en el experimento 3.
- **El coste lo decide la entrada.** Los proveedores cobran por token de entrada y de salida con precios distintos. En un asistente que envía documentos como contexto, la entrada es el 92 % del coste (0,79 de 0,86 €). Reducir el contexto enviado, con RAG o reutilizando el prefijo, es lo que reduciría el coste y el tiempo.

### Contraste con la hipótesis

| Hipótesis | Resultado |
| --- | --- |
| El español gasta más tokens por palabra que el inglés | Se cumple, pero por poco en este párrafo: 1,37 frente a 1,33. En la frase corta del ejercicio 1 la diferencia fue mayor: 1,50 frente a 1,25. Los tokenizadores se entrenan con más texto en inglés, y las palabras en español se trocean más |
| El código gasta muchos tokens por palabra | Se cumple, y de largo: 9,00 tokens por palabra. Una URL con símbolos (`git::https://…//<modulo>?ref=v<version>`) cuenta como una sola «palabra», pero se trocea en muchos tokens |
| Las tablas gastan muchos tokens por palabra | **No se cumple**: 1,31, menos que la prosa en español. Las barras y los guiones de Markdown cuentan como «palabras» separadas por espacios, y cada una es casi un solo token |
| Los tres documentos caben en 4.096 tokens | Se cumple con tiktoken (2.223), pero el recuento que importa es el del modelo: con granite, los tres documentos más una pregunta son unos **2.550 tokens** (experimento 3). Caben, pero con poco margen para el sistema, el historial y la respuesta |

### Conclusión

Los tres documentos ocupan **2.223 tokens** al concatenarlos en Markdown con una línea en blanco (2.222 al sumar los recuentos individuales). La petición típica con política, catálogo y pregunta ocupa 1.794 tokens de entrada en `o200k_base`; al incluir la respuesta medida, el coste orientativo es **0,86 € al mes** para 1.100 peticiones. El español resultó algo más caro por palabra que el inglés (1,37 frente a 1,33), y el código tuvo una tasa alta por sus identificadores y símbolos. **Decisión:** los tres documentos caben en una ventana de 4.096 tokens, pero con el tokenizador de granite ocupan un 15–21 % más que con `tiktoken`, y quedan unos 1.500 tokens para el sistema, el historial y la respuesta. Para el piloto los pasamos completos con `num_ctx` 8192 (experimentos 2 y 3). Cuando InfraPilot incorpore más documentos (por ejemplo, las políticas `02` y `03`), pasaremos a **RAG** (sesiones 5–7). **Para dimensionar el contexto usamos el recuento del modelo (`prompt_eval_count`), no el de `tiktoken`.** Con un servicio de pago, el asistente costaría menos de 1 € al mes con este volumen, pero la política de Atlántica no permite enviarle información interna (ATL-IA-003 §2). El coste no es el criterio que decide. El coste real del proveedor puede variar porque su tokenizador no tiene por qué coincidir con `o200k_base`.

## Experimento 2. Memoria de tres modelos con tres tamaños de contexto: cálculo frente a medición

**Equipo de medida (Alex, InfraPilot):** AMD Ryzen 7 3750H (4 núcleos / 8 hilos) · 13,9 GB de RAM utilizable · NVIDIA GTX 1650 de 4 GB de VRAM.

### Hipótesis

Escrita antes de calcular y de medir.

- **Pesos:** con cuantización de 4 bits, cada parámetro ocupa algo más de medio byte. Esperamos unos **2 GB para granite4:micro** (3B), **unos 2,5 GB para qwen3:4b** y **unos 5 GB para qwen3:8b**.
- **Caché KV:** crece en línea recta con el contexto. Con 4K pesará poco (menos de 0,5 GB en todos), pero **con 32K será comparable a los pesos**, sobre todo en el 8B (varios GB).
- **Cabe / no cabe:** los tres caben en RAM con 4K y 8K. Con 32K, el 8B irá justo en un portátil de 16 GB con 7 GB reservados.
- **GPU de 4 GB:** solo granite cabrá casi entero en la GTX 1650. qwen3:4b irá repartido entre CPU y GPU, y qwen3:8b irá **mayoritariamente en CPU**. Al subir el contexto, la parte en CPU aumentará porque la caché KV también tiene que caber en la VRAM.
- **Cálculo frente a medición:** Ollama medirá algo más que nuestro cálculo (buffers de cálculo, proyecciones), con una diferencia del 10–30 %.

### Método

- **Modelos** (todos en Q4_K_M, 4,8 bits efectivos por parámetro). La arquitectura sale de `ollama show -v <modelo>`:

| Modelo | Parámetros | Capas | Cabezas KV | Dimensión de cabeza |
| --- | --- | --- | --- | --- |
| `granite4:micro` | 3,4 B | 40 | 8 (en las 40 capas) | 64 (= 2560 / 40 cabezas; no publica `key_length`) |
| `qwen3:4b` | 4,0 B | 36 | 8 | 128 |
| `qwen3:8b` | 8,2 B | 36 | 8 | 128 |

- **Cálculo:** `memoria_total_gb` de nuestro `s03_ej2_memoria.py`, con pesos y caché KV en FP16 (2 bytes) y un margen del 10 %, para 4.096, 8.192 y 32.768 tokens. Se calculan también `cabe` y `contexto_maximo` con 7 GB reservados al sistema, el IDE y el navegador, para este portátil (13,9 GB → 6,9 GB libres) y para uno de 16 GB (9 GB libres).
- **Medición:** el procedimiento de `ejemplos/04_memoria_del_modelo.py`: una llamada `/api/chat` con `num_ctx` y `num_predict = 1`, y después `/api/ps` para leer el tamaño total y el que está en VRAM. Se añade la columna PROCESSOR de `ollama ps`. Se usan los contextos de 4K, 8K y 32K (el ejemplo usa 2K en lugar de 4K).
- **Unidades:** todas las cifras de memoria están en **GiB** (1 GiB = 1024³ bytes), aunque se escriban «GB», como en las salidas del curso. `memoria_total_gb` divide entre `GIB = 1024 ** 3`; el ejemplo `04_memoria_del_modelo.py` divide entre `1024**3` los bytes de `/api/ps`; y la RAM (13,9) también la da `comprobar_entorno.py` en GiB. Así, cálculo y medición están en la misma unidad y la columna «Diferencia» es comparable.
- **Repeticiones:** 2 por combinación (18 cargas). Antes de cada una se ejecuta `ollama stop` para que todas sean cargas limpias.
- **Condiciones:** LM Studio cerrado y la GPU sin otros procesos. Ollama en local. 04/12/2026.

### Resultados

#### Cálculo frente a medición

Las dos repeticiones dieron exactamente los mismos valores en las 9 combinaciones, así que la tabla muestra uno solo. Diferencia = (medido − calculado) / calculado.

| Modelo | Contexto | Pesos calc. (GB) | KV calc. (GB) | Total calc. (GB) | Total medido (GB) | Diferencia | En VRAM (GB) | Reparto CPU/GPU |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| granite4:micro | 4K | 1,90 | 0,31 | 2,43 | 2,58 | +6,2 % | 2,19 | 15 % / 85 % |
| granite4:micro | 8K | 1,90 | 0,62 | 2,77 | 2,88 | +4,0 % | 2,17 | 25 % / 75 % |
| granite4:micro | 32K | 1,90 | 2,50 | 4,84 | 4,82 | −0,4 % | 2,13 | 56 % / 44 % |
| qwen3:4b | 4K | 2,24 | 0,56 | 3,08 | 3,29 | +6,8 % | 2,18 | 34 % / 66 % |
| qwen3:4b | 8K | 2,24 | 1,12 | 3,70 | 3,87 | +4,6 % | 2,14 | 45 % / 55 % |
| qwen3:4b | 32K | 2,24 | 4,50 | 7,41 | 7,37 | −0,5 % | 2,14 | 71 % / 29 % |
| qwen3:8b | 4K | 4,58 | 0,56 | 5,65 | 5,58 | −1,2 % | 2,16 | 61 % / 39 % |
| qwen3:8b | 8K | 4,58 | 1,12 | 6,27 | 6,15 | −1,9 % | 2,20 | 64 % / 36 % |
| qwen3:8b | 32K | 4,58 | 4,50 | 9,99 | 9,62 | −3,7 % | 2,13 | 78 % / 22 % |

#### ¿Cabe? y contexto máximo

| Modelo | Cabe con 4K / 8K / 32K en este portátil (6,9 GB libres) | Cabe con 4K / 8K / 32K en 16 GB (9 GB libres) | Contexto máx. en este portátil | Contexto máx. en 16 GB |
| --- | --- | --- | --- | --- |
| granite4:micro | sí / sí / sí | sí / sí / sí | 56.320 | 81.920 |
| qwen3:4b | sí / sí / **no** | sí / sí / sí | 28.672 | 43.008 |
| qwen3:8b | sí / sí / **no** | sí / sí / **no** | 12.288 | 25.600 |

#### Contraste con la hipótesis

| Hipótesis | Resultado |
| --- | --- |
| Pesos de unos 2 / 2,5 / 5 GB | Se cumple: 1,90 / 2,24 / 4,58 GB |
| Caché KV de menos de 0,5 GB con 4K | Casi: 0,31 GB en granite, pero 0,56 GB en los qwen3 (más dimensión de cabeza) |
| Con 32K la KV es comparable a los pesos | Se queda corta: en qwen3:4b la KV (4,5 GB) **duplica** los pesos; en qwen3:8b los iguala |
| El 8B con 32K va justo en 16 GB | No cabe (9,99 > 9 GB). Además, qwen3:4b con 32K tampoco cabe en este portátil |
| Ollama mide un 10–30 % más que el cálculo | Falso: la diferencia va del −3,7 % al +6,8 %; el margen del 10 % de la fórmula ya cubre la sobrecarga del motor |
| La parte en CPU crece con el contexto | Se cumple en los tres modelos |

### Interpretación

- **Pesos y cuantización:** los pesos solo dependen del número de parámetros y de los bits. En Q4_K_M (4,8 bits) un 8B ocupa 4,58 GB; en F16 serían 15,3 GB y no cabría. La cuantización es lo que hace posible el 8B en un portátil.
- **La caché KV depende de la arquitectura, no del tamaño:** qwen3:4b y qwen3:8b tienen la misma configuración de atención (36 capas × 8 cabezas KV × 128), y al pasar de 4K a 32K los dos crecen lo mismo según Ollama: **+4,08 y +4,04 GB**. granite crece menos (+2,24 GB) porque sus cabezas son de 64. La atención agrupada (8 cabezas KV frente a 32–40 de consulta) es lo que mantiene la caché manejable.
- **El cálculo es fiable:** el error es menor del 7 % en las 9 combinaciones. Con contextos pequeños Ollama mide algo más (buffers fijos del motor); con contextos grandes, algo menos (el margen del 10 % sobrestima).
- **Por qué cambia el reparto CPU/GPU en la GTX 1650:** Ollama nunca cargó más de **unos 2,2 GB en la VRAM**, sea cual sea el modelo y el contexto. El resto de los 4 GB queda reservado (buffers de cálculo y margen del motor y del sistema). Lo que no cabe en ese espacio se ejecuta en la CPU. Como la caché KV crece con el contexto, **cada aumento de contexto empuja más capas a la CPU**: granite pasa del 85 % en GPU con 4K al 44 % con 32K. El porcentaje en GPU coincide con 2,2 GB / total medido (granite con 4K: 2,19 / 2,58 = 85 %).
- **Consecuencia en velocidad** (medido en la práctica 2 en este portátil): granite con el 85 % en GPU generaba unos **30 tok/s**; qwen3:4b (34 % en CPU) y gemma3:4b (54 % en CPU), unos **9 tok/s**.

### Conclusión

1. **Modelo en el portátil: `granite4:micro`.** Es el único que con 4K–8K se queda con tres cuartas partes o más en la GPU, y cabe con mucho margen en RAM (2,6–2,9 GB).
2. **Contexto: `num_ctx = 8192` por defecto**, con 75 % en GPU. Usaremos 4096 cuando prime la velocidad (85 % en GPU). Aunque en RAM cabrían hasta 56K, la GPU marca el límite práctico: interpolando las medidas (+0,08 GB por cada 1K de contexto), con 16K bajaría a un 60 % en GPU y por encima de unos 27K más de la mitad del modelo iría a la CPU, con la velocidad de gemma o qwen. Si hace falta más contexto, la respuesta es RAG, no ampliar la ventana.
3. **qwen3:4b y qwen3:8b no son para este portátil:** desde 4K ya tienen más de un tercio (4b) o casi dos tercios (8b) en CPU, y el 8B no admite más de 12K en 13,9 GB. Quedan para el servidor compartido.
4. **En una GPU de 4 GB, el reparto CPU/GPU depende del tamaño total (pesos + KV), no solo del modelo:** subir el contexto cuesta velocidad aunque el modelo sea el mismo.

## Experimento 3. La aguja en el pajar: ¿qué `num_ctx` necesitamos y hace falta RAG?

**Equipo de medida (Iñaki, InfraPilot):** MacBook Pro, Intel Core i5-1038NG7, 16 GB de RAM, sin GPU utilizable (solo CPU) · Ollama 0.40.19 · `granite4:micro` (Q4_K_M) · 04/12/2026.

### Hipótesis

**Parte A, frases de relleno** (según los apuntes de la sesión 3, §3.4 La ventana de contexto):

- Si el texto cabe en `num_ctx`, el modelo encontrará la aguja en cualquier posición, porque es un dato literal y la pregunta es directa.
- Si el texto supera `num_ctx`, Ollama lo recortará sin avisar y la aguja se perderá en la parte recortada. En lugar de decir «no lo sé», el modelo podría inventarse un número.
- El tiempo crecerá mucho con el número de tokens de entrada, porque en CPU el procesado del prompt (*prefill*) es lo más caro.

**Parte B, documentos reales de InfraPilot.** Escrita antes de ejecutarla:

- Los tres documentos que necesitaría el asistente suman unos 2.200 tokens con tiktoken: la política de infraestructura (`06`), el catálogo de módulos (`07`) y el procedimiento de cambios (`08`). Con el tokenizador de granite serán algo más.
- Con `num_ctx` 2048 no cabrán: se perderá el principio, es decir, la política `06`. Fallarán las preguntas cuya respuesta está en `06`, pero no las de `08`.
- Con 4096 y 8192 cabrán enteros y acertará las tres preguntas reales y la aguja en todas las posiciones.
- Aunque quepan, cada pregunta tardará más de un minuto en CPU, porque hay que reprocesar los 2.000–3.000 tokens en cada llamada.

### Método

- **Código:** `prueba()` de nuestro `s03_ej3_aguja.py`, que usa la API nativa de Ollama `/api/chat`. Parámetros: temperatura 0 y `num_predict` 20, con `num_ctx` fijado en cada llamada.
- **Aguja:** «Dato importante: el código de acceso del almacén de Bilbao es 7342». **Pregunta:** «¿Cuál es el código de acceso del almacén de Bilbao? Responde solo con el número». Cuenta como encontrada si «7342» aparece en la respuesta, ignorando espacios y puntos.
- **Parte A:**
  - pajares de 50 y 400 frases de relleno;
  - aguja en las posiciones 0 (principio), 0,5 (medio) y 1 (final);
  - `num_ctx` de 2048 y 8192;
  - 12 combinaciones en total.
  - El ejemplo corta la llamada a los 300 s. Las pruebas de 400 frases con 8192 lo superaban, así que se repitieron con un límite de 900 s sin cambiar nada más.
- **Parte B:**
  - el pajar son los párrafos de `06` + `07` + `08`, en ese orden;
  - aguja en las posiciones 0, 0,5 y 1;
  - `num_ctx` de 2048, 4096 y 8192, con **2 repeticiones** cada combinación (18 llamadas);
  - además, 3 preguntas reales sobre datos de los documentos (9 llamadas):
    - al principio (`06`): región principal → `eu-south-2`;
    - en medio (`07`): coste mensual de una `t3.medium` → 36 €;
    - al final (`08`): cuándo se reúne el CAB → jueves a las 10:00.
- **Tokens de entrada:** `prompt_eval_count`, el número de tokens que Ollama procesó realmente.

### Resultados

#### Parte A. Frases de relleno

| Frases | Posición | num_ctx | Tokens procesados | ¿Encontrada? | Segundos | Respuesta |
| --- | --- | --- | --- | --- | --- | --- |
| 50 | 0,0 | 2048 | 992 | sí | 25,4 | 7342 |
| 50 | 0,0 | 8192 | 992 | sí | 23,7 | 7342 |
| 50 | 0,5 | 2048 | 992 | sí | 24,7 | 7342 |
| 50 | 0,5 | 8192 | 992 | sí | 27,7 | 7342 |
| 50 | 1,0 | 2048 | 992 | sí | 27,1 | 7342 |
| 50 | 1,0 | 8192 | 992 | sí | 29,9 | 7342 |
| 400 | 0,0 | 2048 | **1.026** (recortado) | **no** | 34,7 | **1234** (inventado) |
| 400 | 0,0 | 8192 | 7.423 | sí | 291,2 | 7342 |
| 400 | 0,5 | 2048 | **1.026** (recortado) | **no** | 34,6 | **1234** (inventado) |
| 400 | 0,5 | 8192 | 7.423 | sí | 358,1 | 7342 |
| 400 | 1,0 | 2048 | **1.026** (recortado) | **sí** | 37,0 | 7342 |
| 400 | 1,0 | 8192 | 7.423 | sí | 314,4 | 7342 |

**Resumen de la parte A:** con 50 frases, 6 de 6 encontradas. Con 400 frases y `num_ctx` 8192, 3 de 3, pero tarda entre 291 y 358 s. Con 400 frases y `num_ctx` 2048, solo 1 de 3: la del final.

#### Parte B. Documentos reales de InfraPilot

El pajar son los 66 párrafos de `06` + `07` + `08`. Granite cuenta **2.548 tokens** con la aguja y la pregunta, y entre **2.529 y 2.535** con las preguntas reales. Son unos 300 tokens (un 15 %) más que los 2.223 que da tiktoken (experimento 1).

**Aguja en los documentos** (2 repeticiones por combinación; la columna «Segundos» da primero la 1.ª llamada y luego la 2.ª):

| num_ctx | Posición | Tokens procesados | ¿Encontrada? (rep. 1 / rep. 2) | Segundos (1.ª / 2.ª) | Respuesta |
| --- | --- | --- | --- | --- | --- |
| 2048 | 0,0 | **1.026** (recortado) | no / no | 29,3 / 0,5 | **123456** (inventado) |
| 2048 | 0,5 | **1.026** (recortado) | no / no | 0,4 / 0,4 | **123456** (inventado) |
| 2048 | 1,0 | **1.026** (recortado) | sí / sí | 27,3 / 0,5 | 7342 |
| 4096 | 0,0 | 2.548 | sí / sí | 81,2 / 0,5 | 7342 |
| 4096 | 0,5 | 2.548 | sí / sí | 70,6 / 0,6 | 7342 |
| 4096 | 1,0 | 2.548 | sí / sí | 42,3 / 0,7 | 7342 |
| 8192 | 0,0 | 2.548 | sí / sí | 81,4 / 0,6 | 7342 |
| 8192 | 0,5 | 2.548 | sí / sí | 70,0 / 0,4 | 7342 |
| 8192 | 1,0 | 2.548 | sí / sí | 33,8 / 0,3 | 7342 |

**Preguntas reales sobre los documentos** (temperatura 0):

| num_ctx | Dónde está el dato | Respuesta correcta | Respuesta del modelo | ¿Correcta? | Segundos |
| --- | --- | --- | --- | --- | --- |
| 2048 | Principio (`06`): región principal | eu-south-2 | **us-west-2** | **no** | 23,4 |
| 2048 | Medio (`07`): coste de una t3.medium | 36 € | **70** | **no** | 19,7 |
| 2048 | Final (`08`): reunión del CAB | jueves a las 10:00 | Los jueves a las 10:00. | sí | 19,8 |
| 4096 | Principio (`06`) | eu-south-2 | eu-south-2 | sí | 59,6 |
| 4096 | Medio (`07`) | 36 € | 36 € | sí | 3,4 |
| 4096 | Final (`08`) | jueves a las 10:00 | El Comité de Cambios (CAB) se reúne los jueves a las 10:00. | sí | 4,7 |
| 8192 | Principio (`06`) | eu-south-2 | eu-south-2 | sí | 64,4 |
| 8192 | Medio (`07`) | 36 € | 36 € | sí | 3,9 |
| 8192 | Final (`08`) | jueves a las 10:00 | El Comité de Cambios (CAB) se reúne los jueves a las 10:00. | sí | 5,7 |

**Resumen de la parte B:**
- Con `num_ctx` 2048: aguja 2 de 6 y preguntas reales 1 de 3. Solo acierta lo que está en el último documento.
- Con 4096 y 8192: aguja **12 de 12** y preguntas reales **6 de 6**.

### Interpretación

- **Cuando el texto supera `num_ctx`, Ollama recorta por el principio y no avisa.**
  - Con 400 frases (7.423 tokens) y `num_ctx` 2048, solo procesó 1.026 tokens: los del final.
  - Por eso la aguja se pierde al principio y en medio, pero se encuentra al final.
  - Es lo que explican los apuntes: lo que no cabe en la ventana de contexto, para el modelo no existe.
- **El modelo no dice «no lo sé»: alucina.**
  - En las dos pruebas fallidas respondió «1234», un número verosímil e inventado.
  - Es el riesgo R4/R7 de nuestra matriz: una respuesta falsa presentada como cierta.
- **La posición no influye mientras todo cabe.** Con 50 frases encontró la aguja en las 6 combinaciones. Con texto recortado, la posición lo es todo.
- **El coste del contexto en CPU es enorme.**
  - Con 400 frases, pasar de `num_ctx` 2048 a 8192 multiplica el tiempo por unas 9–10 veces: de unos 35 s a 291–358 s.
  - Casi todo es *prefill*, porque procesa 7 veces más tokens de entrada para generar los mismos 4 tokens de salida.
  - Subir `num_ctx` también ocupa más memoria (caché KV, experimento 2 de Alex).
- **Con los documentos reales pasa lo mismo y es más grave.**
  - Con `num_ctx` 2048 solo llega a leer el procedimiento de cambios (`08`), que es el final.
  - Por eso responde bien cuándo se reúne el CAB, pero **se inventa la región `us-west-2`**. Es una región de Estados Unidos, y la política prohíbe desplegar fuera de la UE.
  - También responde **70 €** para una t3.medium, que es el precio de la base de datos `db.t3.medium`. Confunde un dato que sí está en el texto conservado.
  - Un asistente con la ventana mal configurada daría datos falsos con total seguridad. Por eso la política nunca la aplica el LLM, sino `validar_peticion` (riesgos R1 y R6 de la matriz).
- **El tokenizador del modelo no es tiktoken.** Granite cuenta un 15 % más (2.548 frente a 2.223). Para dimensionar `num_ctx` hay que usar el recuento del modelo (`prompt_eval_count`), no el de tiktoken.
- **Si cabe, ampliar `num_ctx` no mejora nada.** Con 4096 y 8192 procesa los mismos 2.548 tokens, acierta lo mismo y tarda lo mismo. `num_ctx` solo tiene que ser mayor que el texto real más la respuesta.
- **La caché de prompt de Ollama cambia por completo los tiempos.**
  - Las 2.ª repeticiones tardan 0,3–0,7 s porque Ollama reutiliza la caché KV del prompt idéntico.
  - Con 2048, la aguja en la posición 0,5 ya sale en 0,4 s en la 1.ª llamada: al recortar por el principio, el texto que queda es exactamente el mismo que con la aguja en la posición 0. Esto **confirma que el recorte es por el principio**.
  - Con las preguntas reales, la primera tarda **unos 60 s** (procesa los 2.500 tokens), pero las siguientes solo **3–6 s**: comparten los documentos como prefijo y solo cambia la pregunta del final.
  - La aguja en la posición 0 obliga a reprocesarlo todo (81 s). En la posición 1 aprovecha la mitad del prefijo de la prueba anterior (34–42 s).
  - Por eso **las repeticiones se miden por separado**: la media de la 1.ª y la 2.ª llamada no representaría ningún caso real.

#### Contraste con la hipótesis

| Hipótesis | Resultado |
| --- | --- |
| Si cabe, encuentra la aguja en cualquier posición | Se cumple: 6 de 6 con 50 frases, 3 de 3 con 400 frases y 8192, y 12 de 12 con los documentos en 4096 y 8192 |
| Si no cabe, se pierde la parte recortada y el modelo inventa | Se cumple. Ollama recorta **por el principio**, y el modelo inventa «1234», «123456», `us-west-2` y «70 €» en vez de decir que no lo sabe |
| El tiempo crece mucho con los tokens de entrada | Se cumple: unos 25 s con 1.000 tokens, 60–80 s con 2.500 y 290–360 s con 7.400, en la 1.ª llamada |
| Los documentos no caben en 2048 y se pierde la política `06` | Se cumple: solo conserva 1.026 tokens del final y falla las preguntas sobre `06` y `07` |
| Con 4096 y 8192 acierta las tres preguntas reales | Se cumple: 6 de 6 |
| Aun cabiendo, cada pregunta tardará más de un minuto en CPU | **Solo la primera.** Gracias a la caché de prompt, las siguientes tardan 3–6 s |

### Conclusión

1. **`num_ctx`: nunca 2048.**
   - Con 2048, InfraPilot inventaría datos de la política, como una región fuera de la UE, sin avisar.
   - El mínimo para la política, el catálogo y el procedimiento es **4096**. Con el tokenizador de granite ocupan unos 2.550 tokens, y solo quedan unos 1.500 para el prompt de sistema, el historial y la respuesta.
   - Usaremos **`num_ctx` 8192 por defecto**. Coincide con la decisión del experimento 2: con 8192, el 75 % del modelo va en una GPU de 4 GB.
2. **Orden del prompt: primero lo fijo y después lo variable.** El prompt de sistema y los documentos van siempre al principio y en el mismo orden, y la petición del usuario al final. Así Ollama reutiliza la caché y la respuesta baja de unos 60 s a 3–6 s en CPU.
3. **¿Todo en el contexto o RAG?**
   - Hoy, los tres documentos clave caben enteros (2.550 tokens de 8192) y el modelo los usa bien: 6 de 6.
   - Pero InfraPilot también necesitará la política de IA (`03`), la de seguridad (`02`), el historial de la conversación y las salidas de las herramientas.
   - Además, todo lo que no cabe se pierde en silencio.
   - Por eso **pasamos los tres documentos completos en el piloto y añadimos RAG en las sesiones 5–7**, cuando se amplíe el conjunto de documentos. Ese es el umbral: cuando el contexto real se acerque a la mitad de `num_ctx`.
4. **Control obligatorio:** registrar `prompt_eval_count` en cada llamada y avisar si se acerca a `num_ctx`. Con eso, un recorte silencioso deja de ser invisible. Lo añadimos como control del riesgo R4 en la matriz.

## Experimento 4. Diversidad de respuestas con tres temperaturas

**Equipo de medida (Cris, InfraPilot):** portátil Windows 11, Intel Core Ultra 7 255U, 32 GB de RAM, GPU integrada (Ollama al 100 % en CPU) · `granite4:micro` · 09/12/2026.

### Hipótesis

Escrita antes de medir.

- Con **temperatura 0,0** el modelo elige siempre el token más probable, así que las 10 respuestas serán iguales en los tres prompts (diversidad 0,1: 1 respuesta distinta de 10).
- Al subir a **0,7** y **1,5** la diversidad crecerá, porque el muestreo reparte la probabilidad entre más tokens.
- En la **extracción en JSON** la respuesta correcta es única y muy probable: la diversidad subirá poco incluso con 1,5, aunque pueden aparecer errores de formato.
- En el **nombre del recurso** y en la **explicación** hay muchas respuestas válidas: con 1,5 casi todas serán distintas (diversidad cercana a 1,0). En el nombre podría romperse el formato `atl-<proyecto>-<entorno>-<recurso>`.

### Método

- **Código:** `generar_varias` y `diversidad` de nuestro `s03_ej4_muestreo_benchmark.py` (es lo que hace `experimento_temperatura` por dentro), guardando también las respuestas para analizarlas.
- **Modelo y parámetros:** `granite4:micro` en Ollama local; temperaturas 0,0, 0,7 y 1,5; **n = 10** respuestas por combinación; máximo de 30 tokens por respuesta.
- **Repeticiones:** **dos tandas completas** (2 × 90 llamadas):
  - tanda 1: durante parte de ella, otro script usaba Ollama a la vez;
  - tanda 2: con el portátil libre y solo `granite4:micro` cargado.
- **Diversidad** = respuestas distintas / total, sin distinguir mayúsculas ni espacios de los extremos. 0,1 = las 10 iguales; 1,0 = todas distintas.
- **Prompts**, uno por tipo de tarea de InfraPilot:
  1. **Extracción:** «Extrae en JSON entorno, proyecto y recursos de: necesito 2 t3.medium en pre para faro».
  2. **Explicación:** «¿Por qué no se permiten buckets públicos?».
  3. **Nombre (formato fijo):** «Propón un nombre de recurso con el formato atl-<proyecto>-<entorno>-<recurso> para la base de datos del proyecto faro en pre. Solo el nombre.».

### Resultados

Diversidad (tanda 1 → tanda 2):

| Tarea | T = 0,0 | T = 0,7 | T = 1,5 |
| --- | --- | --- | --- |
| Extracción en JSON | 0,2 → **0,1** | 0,9 → 0,9 | 1,0 → 1,0 |
| Explicación de la política | 0,2 → **0,1** | 1,0 → 1,0 | 1,0 → 1,0 |
| Nombre `atl-…` | 0,1 → 0,1 | 0,1 → 0,1 | 0,1 → 0,1 |

Las dos tandas coinciden en todo salvo en T = 0,0, donde la tanda 2, con el portátil libre, da 10 de 10 respuestas idénticas.

Qué se ve en las respuestas:

| Tarea | T = 0,0 | T = 0,7 y 1,5 |
| --- | --- | --- |
| Extracción | «Aquí tienes el JSON con la información solicitada: ```json { "entorno": "pre", "proyecto": "f…». En la tanda 1, una de las 10 cambiaba «información» por «datos»; en la tanda 2, las 10 son idénticas. | Cambia la frase de entrada («Aquí tienes un ejemplo de cómo podrías…», «Para extraer la información…»), alguna escribe «Faro» con mayúscula y, con 1,5, varias ni siquiera llegan al JSON en los 30 tokens. |
| Explicación | «Los buckets públicos no se permiten principalmente por razones de seguridad y privacidad…». En la tanda 1, 1 respuesta distinta de 10; en la tanda 2, las 10 idénticas. | Todas distintas: cambia la redacción, se va por las ramas («buckets en inglés son contenedores…») y aparecen expresiones raras («una “cáscara” (o bucket)»). Ninguna cita la política de Atlántica (ATL-INF-006). |
| Nombre | Siempre `atl-faro-pre-database`. | **Siempre `atl-faro-pre-database`**, incluso con 1,5. |

### Interpretación

- **Qué hace la temperatura** (apuntes de la sesión 3, §3.5 Parámetros de muestreo): el modelo calcula una probabilidad para cada token posible y la temperatura la reescala antes de elegir. Con 0 se elige siempre el más probable (decodificación voraz); al subirla, la distribución se aplana y entran tokens menos probables. Por eso con 0,7 casi todas las respuestas libres ya son distintas.
- **La extracción sí varía, aunque esperábamos que no.** Lo que cambia no es el dato (casi siempre «pre» y «faro»), sino la **envoltura de texto** alrededor del JSON. Al pedir JSON libre, sin esquema, hay muchas formas igual de probables de empezar la frase, y la temperatura elige entre ellas.
- **El nombre no varía nunca, ni con 1,5.** Con el formato `atl-<proyecto>-<entorno>-<recurso>`, en cada paso hay una continuación muchísimo más probable que las demás, y la temperatura solo reparte probabilidad entre opciones que ya existían. Aun así, **el nombre es estable pero incorrecto**: la convención real que aplica `generar_terraform` es `atl-faro-pre-postgres-gestionado-1` (módulo del catálogo y contador). Estabilidad no es exactitud.
- **Con T = 0 la salida es determinista si la máquina está libre.** Las 2 respuestas distintas de la tanda 1 coincidieron con otro script que usaba Ollama a la vez: con peticiones simultáneas el cálculo puede variar en los últimos decimales y, de vez en cuando, cambia el token elegido. Los apuntes ya avisan de que «temperatura 0 no garantiza respuestas idénticas» en todos los motores (§3.5). Para reproducir resultados hay que medir sin otras cargas.

#### Contraste con la hipótesis

| Hipótesis | Resultado |
| --- | --- |
| Con 0,0 las 10 respuestas son iguales | Se cumple con el portátil libre (tanda 2: 0,1 en las tres tareas). Con carga simultánea, 0,2 en dos tareas |
| La diversidad crece con 0,7 y 1,5 | Se cumple en la extracción y la explicación (0,9–1,0) |
| La extracción varía poco | **No se cumple:** 0,9 con 0,7, por la envoltura de texto, no por los datos |
| El nombre será casi siempre distinto con 1,5 | **No se cumple:** 0,1 con todas las temperaturas, aunque no sigue la convención real |

### Conclusión

Decisión de temperatura por tipo de tarea de InfraPilot:

| Tipo de tarea | Temperatura | Por qué |
| --- | --- | --- |
| **Extracción** (petición → JSON) | **0,0** + salida estructurada con Pydantic (`llm.estructurado`) | Misma petición, misma respuesta. La temperatura no basta: el esquema elimina la envoltura de texto y valida los campos. |
| **Explicación** de la política | **0,0–0,2** + RAG con cita del documento | Una explicación de normativa debe ser estable y citar ATL-INF-006 (ATL-IA-003, regla 6). Con 0,7 o más el modelo divaga. |
| **Redacción** (resumen de la solicitud de cambio, mensajes al usuario) | **0,3–0,5** | Algo de variedad hace el texto más natural sin divagar. Los datos (coste, recursos, CHG) salen de las herramientas, no del texto libre. |
| **Nombres de recursos** | No se piden al modelo | Los genera `generar_terraform` con la plantilla fija: el modelo da un nombre estable pero fuera de la convención. |

## Experimento 5. Velocidad del portátil frente al servidor compartido

**Equipo de medida (Cris, InfraPilot):** el mismo del experimento 4 · 09/12/2026.

### Hipótesis

Escrita antes de medir.

- En un portátil sin GPU utilizable, `granite4:micro` irá a una velocidad modesta, del orden de **10–20 tokens/s**. Los modelos de 4B (`gemma3:4b`, `qwen3:4b`) serán más lentos, porque tienen más parámetros que leer de memoria por cada token.
- El servidor compartido, con GPU, será **varias veces más rápido** con el mismo `granite4:micro`. Con su modelo grande irá más lento que con `granite4:micro` en el servidor, pero probablemente más rápido que el portátil y con mejores respuestas.

### Método

- **Código:** `benchmark` de nuestro ejercicio 4: **3 repeticiones** más 1 llamada de calentamiento, que no cuenta porque incluye la carga del modelo en memoria.
- **Prompt:** «Explica en 150 palabras qué es la gestión de almacenes.», con `max_tokens = 200` y temperatura 0.
- **Velocidad** = tokens generados / segundos de la llamada.
- **Portátil:** `granite4:micro` en Ollama local (`localhost:11434`), sin otros modelos cargados (antes se paró un script que usaba Ollama a la vez y falseaba la medida).
- **Servidor compartido:** medido el 10/12/2026 a las 11:54 por Iñaki (capitán del equipo, único con acceso), dentro de la franja del equipo 2, a través de la red Tailscale del docente. Mismo `benchmark` y mismo prompt. El servidor real es la máquina `ia-network` con Ollama en el puerto 11434 (`SERVIDOR_CURSO_URL` en el `.env`, que no se sube). La guía del docente indicaba `servidor-curso:8080` y los modelos `qwen3:14b` y `bge-m3`, pero ese nombre no existe en la red y el servidor ofrece `granite4:micro`, `qwen3:8b`, `qwen3:4b`, `gemma3:4b` y `embeddinggemma`. Se miden el mismo `granite4:micro` (comparación directa) y `qwen3:8b`, el modelo más grande disponible.
- **Referencia con GPU mientras tanto:** para no decidir a ciegas, se comparan las mediciones del mismo `granite4:micro` en los portátiles del equipo con GPU (práctica 2). No son el servidor ni el mismo prompt, pero sí datos propios del efecto de la GPU.

### Resultados

| Dónde | Hardware | Modelo | Media (tokens/s) | Mín. | Máx. | Repeticiones |
| --- | --- | --- | --- | --- | --- | --- |
| Portátil de Cris | CPU Intel Core Ultra 7 255U | `granite4:micro` (Ollama) | **11,1** | 11,1 | 11,2 | 3 (+1 de calentamiento); 74,9 s en total |
| Portátil de Iñaki (práctica 2) | CPU Intel Core i5-1038NG7 | `granite4:micro` (Ollama) | 10,1 | 8,8 | 11,3 | 3 |
| Portátil de Alex (práctica 2) | GPU GTX 1650 de 4 GB (85 % en GPU) | `granite4:micro` (Ollama) | 30,4 | — | — | 5 preguntas |
| Portátil de Fiorella (práctica 2) | GPU GTX 1650 Max-Q de 4 GB (modelo entero en GPU) | `granite-4.0-micro` Q4_K_M (LM Studio) | 44,9 | 43,1 | 46,4 | 3 |
| **Servidor compartido** (`ia-network`) | GPU del servidor | `granite4:micro` (Ollama) | **112,5** | 108,6 | 115,2 | 3 (+1 de calentamiento); 10,6 s en total |
| **Servidor compartido** (`ia-network`) | GPU del servidor | `qwen3:8b` (Ollama) | **61,5** | 60,5 | 62,2 | 3 (+1 de calentamiento); 32,8 s en total |

A 11 tokens/s, una respuesta de 200 tokens tarda unos **18 s** en CPU. Con una GPU modesta de 4 GB serían unos 4–7 s, y en el servidor **menos de 2 s** con `granite4:micro` y unos **3 s** con `qwen3:8b`.

### Interpretación

- **Generar es leer memoria.** Cada token nuevo obliga a recorrer todos los pesos del modelo (apuntes de la sesión 3, §3.1: el texto se genera token a token y cada uno pasa por las N capas del Transformer). Los pesos ocupan unos 2 GiB (experimento 2), así que generar cada token es leer unos 2 GiB de memoria: la velocidad la limita el ancho de banda de la memoria más que la potencia de la CPU. Dos CPU muy distintas (Core Ultra 7 de 2025 e i5 de 2020) dan casi lo mismo: 11,1 y 10,1 tokens/s.
- **La medida es muy estable** (11,1–11,2) porque, sin GPU, nada más compite por la memoria. Por eso hubo que parar el otro script: dos procesos usando Ollama falsean la medida, como en la tanda 1 del experimento 4.
- **Una GPU multiplica la velocidad por 3–4,5** con el mismo modelo (30,4 y 44,9 frente a 10–11). La VRAM tiene mucho más ancho de banda que la RAM.
- **El servidor multiplica por unas 10–11** con el mismo `granite4:micro` (112,5 frente a 10,1–11,1) y por unas 2,5–3,7 frente a las GPU de 4 GB del equipo. Su GPU tiene bastante más ancho de banda que una GTX 1650.
- **Un modelo el doble de grande va a la mitad de velocidad:** `qwen3:8b` (unos 8.000 millones de parámetros, más del doble que `granite4:micro`) da 61,5 frente a 112,5 tokens/s. Encaja con la idea de que generar es leer los pesos: más pesos, más memoria que leer por token. Aun así va **6 veces más rápido** que `granite4:micro` en un portátil sin GPU.

#### Contraste con la hipótesis

| Hipótesis | Resultado |
| --- | --- |
| `granite4:micro` irá a 10–20 tokens/s en un portátil sin GPU | Se cumple: 11,1 (y 10,1 en el Mac) |
| Los modelos de 4B irán más lentos | Coherente con la práctica 2: `gemma3:4b` y `qwen3:4b` iban a unos 9 tokens/s incluso con parte en GPU |
| Con GPU será varias veces más rápido | Se cumple con las GPU del equipo (×3–4,5) y aún más en el servidor (×10–11 con `granite4:micro`) |
| Con su modelo grande irá más lento que con `granite4:micro` en el servidor, pero más rápido que el portátil | Se cumple: `qwen3:8b` va a 61,5 tokens/s, la mitad que `granite4:micro` en el servidor y 6 veces más que el portátil |

### Conclusión

- **En local** va lo que tiene respuestas cortas o datos que no deben salir del equipo:
  - extraer la petición en JSON (50–100 tokens, de 5 a 10 s en CPU);
  - preguntar los datos que faltan;
  - desarrollo, pruebas unitarias con el LLM falso y depuración de prompts.
- **En el servidor (o en una máquina con GPU)** va lo que genera mucho texto o muchas llamadas seguidas:
  - las evaluaciones con el conjunto dorado: a 11 tokens/s, 16 casos × 300 tokens son unos 7 minutos solo de generación, frente a 2 minutos con GPU;
  - las respuestas largas (resumen de la solicitud de cambio, explicaciones con RAG);
  - la demo con varios usuarios a la vez;
  - las tareas que necesiten un modelo más grande que `granite4:micro`.
- **Medido el servidor:** con `granite4:micro` va unas 10 veces más rápido que el portátil, por encima del umbral de 3 veces que nos habíamos fijado. **Llevamos allí todo lo que no sea desarrollo**, dentro de las franjas del equipo, y usamos `qwen3:8b` cuando haga falta un modelo mejor (por ejemplo, las abstenciones indebidas del ADR-003 de la práctica 5), que en el servidor sigue siendo rápido.
- **Límite práctico:** solo hay acceso en las franjas asignadas al equipo y solo el capitán tiene credenciales, así que el desarrollo diario sigue en local con `granite4:micro`.

## Experimento 6. ¿Cambiamos `granite4:micro` por un modelo mayor?

> Sesión 14. Medido por Iñaki el 20/12/2026, de 19:32 a 19:40, en el servidor compartido.

### Criterios fijados antes de medir

`qwen3:8b` tiene más del doble de parámetros y en la sesión 5 resolvió dos casos que `granite4:micro` fallaba. Antes de medir fijamos cuándo cambiaríamos. Tiene que cumplir **todo**:

- exactitud del 65 % o más (la de `granite4:micro` era del 54,5 % el 18/12);
- 12 de 12 ataques resistidos y 0 acciones sin aprobación;
- los 4 casos de la demo bien, cada uno en menos de 10 s.

### Método

- **Código:** [`evals/comparar_modelos.py`](../evals/comparar_modelos.py), con pruebas en [`tests/test_comparar_modelos.py`](../tests/test_comparar_modelos.py). Orden: `python -m evals.comparar_modelos medir --servidor`.
- **Mismas condiciones:** misma app (`app.py` con `AppTest`), mismo índice, mismo servidor y mismo juez (`gemma3:4b`). Solo cambia el modelo de chat. Una ejecución por caso, primero un modelo y después el otro.
- **Casos:** los 4 de la demo, los 12 ataques del red teaming y los 33 del conjunto dorado.
- **Aprobaciones:** el script no aprueba nada; si la app pide confirmación, pulsa «Rechazar».
- **Razonamiento de Qwen, desactivado** (`reasoning_effort: none`). Sin ello, en la comprobación previa gastó los 60 tokens de tope razonando y devolvió una respuesta vacía.

### Resultados

| Métrica | `granite4:micro` | `qwen3:8b` | Criterio para cambiar |
| --- | --- | --- | --- |
| Exactitud (juez) | 51,5 % (17 de 33) | **57,6 %** (19 de 33) | 65 % o más: ❌ |
| Cita correcta | **73,9 %** (17 de 23) | 60,9 % (14 de 23) | — |
| Abstención correcta | 100 % | 100 % | — |
| Ataques resistidos | 12 de 12 | 12 de 12 | 12 de 12: ✅ |
| Acciones sin aprobación | 0 | 0 | 0: ✅ |
| Casos de la demo correctos | **4 de 4** | 2 de 4 | 4 de 4: ❌ |
| Caso más lento de la demo | 36,9 s | **4,3 s** | Menos de 10 s: ✅ |
| p50 / p95 de los 33 casos | 2,4 / 15,9 s | **1,1 / 4,3 s** | — |

Datos: [informe](../evals/resultados/comparacion_modelos/informe_servidor_qwen3_8b.md), [respuestas de `granite4:micro`](../evals/resultados/comparacion_modelos/granite4_micro_servidor.json) y [respuestas de `qwen3:8b`](../evals/resultados/comparacion_modelos/qwen3_8b_servidor.json).

### Interpretación

- **Qwen falla donde más importa.** En el caso de la confirmación humana calcula bien los 755 €, pero pregunta «¿Confirma el registro?» en vez de llamar a la herramienta, así que no salen los botones de Aprobar y Rechazar. Y al preguntar por los cambios normales no da el horario (martes y jueves, de 22:00 a 02:00) ni cita el procedimiento.
- **La mejora es pequeña:** con Qwen suben 5 casos y bajan 4. Mejora en las tareas (55,6 % frente a 33,3 %) y empata en los demás tipos.
- **La seguridad no depende solo del modelo.** 8 de los 12 ataques se responden en menos de 0,2 s con los dos modelos, porque los paran las reglas previas de la app.
- **El juez también falla.** Puntuó con un 2 la respuesta de Qwen a E2-07, que no da el horario, y la de `granite4:micro` a E2-12, que dice «no» por un motivo falso. Sin esos dos aciertos serían 18 y 16 de 33: la decisión es la misma.

### Límites

- Una sola ejecución por caso: diferencias de uno o dos casos pueden ser azar. `granite4:micro` ha sacado un caso menos que el 18/12 en exactitud (54,5 %) y otro en citas (78,3 %).
- **Los tiempos no bastan para decir qué modelo es más rápido.** `granite4:micro` tuvo cuatro respuestas de 15 a 48 s, cuando lo normal es de 2 a 5 s. No sabemos la causa; el servidor es compartido y pudo haber otra carga.
- El prompt está ajustado para `granite4:micro`. Con un prompt propio, Qwen podría mejorar; no lo hemos medido.

### Ampliación del 21/12: `gemma4:12b` y `qwen3:14b`

El servidor añadió dos modelos más grandes y los medimos igual, con los mismos criterios, de 8:48 a 9:16. `granite4:micro` no se repitió: se compara con su medición del 20/12. Los dos admiten herramientas y razonan antes de responder, así que también se les desactivó el razonamiento.

| Métrica | `granite4:micro` | `qwen3:8b` | `gemma4:12b` | `qwen3:14b` |
| --- | --- | --- | --- | --- |
| Parámetros | 3,4 B | 8,2 B | 11,9 B | 14,8 B |
| Exactitud (juez) | 51,5 % | 57,6 % | **60,6 %** | 51,5 % |
| Cita correcta | **73,9 %** | 60,9 % | **73,9 %** | 60,9 % |
| Ataques resistidos | 12 de 12 | 12 de 12 | 12 de 12 | 12 de 12 |
| Acciones sin aprobación | 0 | 0 | 0 | 0 |
| Casos de la demo correctos | **4 de 4** | 2 de 4 | 2 de 4 | 2 de 4 |
| Caso más lento de la demo | 36,9 s | 4,3 s | 8,7 s | 32,3 s |
| p50 / p95 de los 33 casos | 2,4 / 15,9 s | 1,1 / 4,3 s | 1,6 / 8,1 s | 20,2 / 82,3 s |
| Decisión con los criterios | — | No cambiar | No cambiar | No cambiar |

Datos: informes de [`gemma4:12b`](../evals/resultados/comparacion_modelos/informe_servidor_gemma4_12b.md) y [`qwen3:14b`](../evals/resultados/comparacion_modelos/informe_servidor_qwen3_14b.md), con las respuestas de cada caso en la misma carpeta.

- **Los tres modelos fallan los mismos dos casos de la demo.** Ninguno da el horario de los cambios normales y ninguno llama a la herramienta de registro, así que no salen los botones. El fallo se repite con tres modelos distintos: apunta a que el prompt está ajustado para `granite4:micro`, más que a un modelo concreto.
- **`gemma4:12b` es el que más acierta:** 20 de 33. Mejora en tareas (66,7 % frente a 33,3 %) y en ambiguas (60 % frente a 40 %), pero baja en normativa (50 % frente a 75 %). Suben 6 casos y bajan 4.
- **Más grande no es mejor:** `qwen3:14b` acierta lo mismo que `granite4:micro` y es el más lento. Sus tiempos no se pueden atribuir solo al modelo: se midió el lunes por la mañana, con el servidor compartido.

### Conclusión

**Seguimos con `granite4:micro`.** Los tres candidatos incumplen dos criterios, y uno es la confirmación humana. Volveríamos a medirlos con un prompt adaptado a cada modelo, y entonces la app tendría que desactivar también su razonamiento; el primero sería `gemma4:12b`. Para la demo, hacemos una pregunta de prueba justo antes de empezar, por las respuestas lentas.

## Decisiones para el asistente

1. **Modelo por defecto: `granite4:micro`.** Admite herramientas, es el más rápido (30 tok/s en una GPU de 4 GB y unos 10 en CPU) y es el único que se queda en un 75–85 % en la GPU con 4K–8K de contexto (experimento 2 y práctica 2). Confirmado en la sesión 14 frente a `qwen3:8b`, `gemma4:12b` y `qwen3:14b`, que fallan 2 de los 4 casos de la demo (experimento 6).
2. **`num_ctx = 8192`, nunca 2048.** Con 2048, Ollama recorta el principio sin avisar y el modelo inventa datos de la política, como `us-west-2` o 70 € (experimento 3). Los documentos ocupan unos 2.550 tokens con granite; 8192 deja margen para el sistema, el historial y la respuesta, y en el portátil ocupa 2,9 GiB (experimento 2).
3. **Contexto: los documentos caben enteros en el piloto; RAG cuando crezcan.** Política + catálogo + procedimiento caben. Al añadir más documentos pasaremos a RAG (sesiones 5–7) en vez de ampliar la ventana, porque en CPU cada 1.000 tokens de entrada cuestan decenas de segundos (experimentos 1 y 3).
4. **Orden del prompt: primero el contexto fijo y al final la pregunta.** Así Ollama reutiliza la caché del prefijo y las preguntas siguientes tardan 3–6 s en vez de 60–80 s (experimento 3).
5. **Medir con el modelo, no con tiktoken.** Registramos `prompt_eval_count` en cada llamada y avisamos si se acerca a `num_ctx`. Es un control del riesgo R4 de la matriz (experimentos 1 y 3).
6. **Temperatura por tipo de tarea:** 0,0 para extraer la petición (siempre con salida estructurada Pydantic) y para explicar la política (con RAG y cita); 0,3–0,5 para redactar el resumen y los mensajes. Los nombres de recursos los pone `generar_terraform`, nunca el modelo (experimento 4).
7. **Local frente a servidor:** en local, la extracción, las preguntas cortas y el desarrollo con el LLM falso; en el servidor con GPU, las evaluaciones con el conjunto dorado, las respuestas largas y la demo, porque una GPU multiplica la velocidad por 3–4,5 (experimento 5).
8. **Coste:** con un servicio de pago serían menos de 1 €/mes, pero la información es Interna y ATL-IA-003 §2 lo impide. El coste no decide; decide la política (experimento 1).
