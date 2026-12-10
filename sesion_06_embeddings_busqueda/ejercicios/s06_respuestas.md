# Sesión 6: respuestas y resultados

Ejecutado en local con Ollama: embeddings con `embeddinggemma`, 76 trozos de los 12 documentos (troceado de `comun/documentos.py`). Los tests pasan (`pytest sesion_06_embeddings_busqueda`: 15 de 15).

## Ejercicio 1. Medidas de similitud

Matriz de `ejemplos/01_similitudes.py`:

| | F0 | F1 | F2 | F3 | F4 | F5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F0 ¿Con cuánta antelación pido las vacaciones? | 1 | **0,71** | 0,32 | 0,37 | 0,23 | 0,32 |
| F1 Las vacaciones se solicitan con 15 días… | 0,71 | 1 | 0,31 | 0,30 | 0,19 | 0,21 |
| F2 El Comité de Cambios se reúne los jueves. | 0,32 | 0,31 | 1 | **0,58** | 0,61 | 0,24 |
| F3 ¿Cuándo es la reunión del CAB? | 0,37 | 0,30 | 0,58 | 1 | **0,63** | 0,18 |
| F4 When is the change advisory board meeting? | 0,23 | 0,19 | 0,61 | 0,63 | 1 | 0,12 |
| F5 El camión frigorífico llegó tarde a la tienda. | 0,32 | 0,21 | 0,24 | 0,18 | 0,12 | 1 |

- **¿Qué pareja sin palabras en común se parece más?** F2-F3: «Comité de Cambios se reúne» y «reunión del CAB» no comparten ninguna palabra (reúne ≠ reunión para una búsqueda léxica) y tienen 0,58, muy por encima de lo que da cualquiera de las dos con una frase de otro tema (0,18–0,37). El modelo sabe que el CAB es el Comité de Cambios.
- **¿Y la frase en inglés?** F4 se parece más a F3 (0,63) y a F2 (0,61) que a cualquier frase en español de otro tema (≤ 0,23). Es la pareja con más similitud entre las del CAB, aunque está en otro idioma: el embedding representa el significado, no las palabras.
- **Control:** F5 (camión frigorífico) no pasa de 0,32 con nada.
- **Ojo con el ejemplo:** la diagonal de F4 sale «.00» en vez de «1.0». No es un fallo de cálculo: la similitud es 0,99999994 por redondeo de coma flotante, y el ejemplo imprime `f"{x:.2f}"[1:]` cuando `x < 1`, que convierte «1.00» en «.00».

## Ejercicio 2. BM25, semántica e híbrida

| Consulta | BM25 | Semántica | Híbrida |
| --- | --- | --- | --- |
| ¿Cuándo se reúne el CAB? | ✅ 08 › 2. CAB | ✅ 08 › 2. CAB (2.º: 09 › Actas) | ✅ 08 › 2. CAB |
| ATL-INF-006 etiquetas | 07 › Etiquetas, luego 06 › 4 | igual | igual |
| ¿Con cuánto tiempo pido los días libres? | ❌ 1.º 01 › Proyectos; 11 › 2 sale 2.º | ✅ 11 › 2. Días de libre disposición | ✅ 11 › 2 |

- La primera la resuelven todos porque «CAB» aparece literal en el título de la sección.
- En la segunda, todos ponen primero el catálogo (07), que menciona ATL-INF-006 en el cuerpo, y la política (06) segunda: el código ATL-INF-006 solo está en la **cabecera** del 06, que no se indexa.
- La tercera es una paráfrasis («días libres», «cuánto tiempo»): BM25 se va a otro documento y la semántica acierta.

## Ejercicio 3. Tabla comparativa (28 preguntas con fuente)

**Apuesta antes de ejecutar:** la híbrida, porque combina las dos.

| Estrategia | Hit@1 | MRR@1 | Fallos | Hit@3 | MRR@3 | Fallos |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| BM25 | 0,857 | 0,857 | Q06, Q07, Q17, Q19 | 0,964 | 0,905 | Q07 |
| **Semántica** | **0,964** | **0,964** | Q19 | **1,000** | **0,982** | — |
| Híbrida (RRF) | 0,893 | 0,893 | Q06, Q17, Q19 | 1,000 | 0,946 | — |

**Perdí la apuesta: gana la semántica.** Con estas preguntas, casi todas escritas como las diría una persona, BM25 aporta más ruido que señal y RRF le da el mismo peso que a la semántica.

Diagnóstico de los fallos en el top-1:

| Pregunta | Fuente | Qué pasa | Tipo de fallo |
| --- | --- | --- | --- |
| Q06 «longitud mínima de las contraseñas» | 02 › 3 | BM25 pone 1.º el 04 (Pruebas / Versión y herramientas) por «longitud», «mínima» y «deben». La semántica acierta (0,50) y la híbrida empata y gana el 04 | Vocabulario |
| Q07 «pegar el contrato en un chatbot externo» | 03 | BM25 recupera 01 › Valores y 02 › Objeto por «cliente» y «contrato»; «chatbot» y «externo» no aparecen en el 03 tal cual | Vocabulario (paráfrasis) |
| Q17 «etiquetas obligatorias en la nube» | 06 › 4 | BM25 prefiere la sección «Etiquetas» del 07, más corta y que repite las mismas palabras. La híbrida hereda el empate (0,033 frente a 0,033) | Contenido duplicado entre documentos |
| Q19 «versión del módulo postgres_gestionado» | 07 › postgres_gestionado | Los tres ponen 1.º 06 › 6. Bases de datos, que también nombra el módulo. La ficha del 07 sale 2.ª (semántica) o 3.ª (BM25, híbrida) | Troceado y tokenizador: el enunciado de `tokenizar` separa por «_», así que `postgres_gestionado` se convierte en «postgres» + «gestionado», palabras que la política repite más |

## Ejercicio 4. Chroma persistente

- La 1.ª ejecución indexa **76 elementos** en `indices/chroma` (carpeta en `.gitignore`); la 2.ª devuelve otra vez 76: `upsert` reemplaza los mismos ids y no duplica.
- «¿Qué tipos de instancia están permitidos?» → 06 › 5. Cómputo (0,53), muy por encima del siguiente (0,38).
- Con el filtro `documento="07_catalogo_modulos_terraform.md"`, «¿Cuánto cuesta una máquina?» devuelve solo fichas del catálogo: vm_linux (0,46) y cluster_k8s (0,34). Es el filtro que la práctica propone para InfraPilot (buscar solo en la política y el catálogo).
