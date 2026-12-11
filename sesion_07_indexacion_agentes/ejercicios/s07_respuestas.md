# Sesión 7: respuestas y resultados

Ejecutado en local con Ollama el 11/12/2026 (`granite4:micro` para chat y `embeddinggemma` para embeddings). La suite de la sesión pasa: 23/23 tests.

## Ejercicio 1. Ingesta incremental

- Primera ejecución: 12 documentos nuevos, 76 trozos indexados.
- Segunda ejecución: 12 documentos sin cambios, 0 trozos indexados y 76 en el índice. La ingesta incremental no duplica el contenido.
- Consulta «¿Cuántos días se conservan las copias en producción?»:

| Orden | Documento y sección | Similitud |
| --- | --- | ---: |
| 1 | `02_politica_seguridad_informacion.md` › 4. Protección de datos | 0,4287 |
| 2 | `06_politica_infraestructura_cloud.md` › 6. Bases de datos | 0,3909 |

## Ejercicio 2. Evaluación del RAG

Resultados sobre las 30 preguntas:

| Métrica | Valor | Umbral | Cumple |
| --- | ---: | ---: | :---: |
| Recuperación (`recuperacion_hit`) | 1,000 | 0,85 | Sí |
| Abstención (`abstencion_correcta`) | 1,000 | 1,00 | Sí |
| Cita (`cita_correcta`) | 0,357 | 0,80 | **No** |
| Cobertura (`cobertura_respuesta`) | 0,757 | 0,50 | Sí |

La fuente correcta aparece en las recuperaciones, pero en 18 preguntas la respuesta no aporta una cita `[n]` válida hacia esa fuente. El principal fallo está en cómo se generan o formatean las citas, no en la recuperación. Hay que reforzar la instrucción y comprobar que el índice citado apunta al documento correcto.

## Ejercicio 3. Bucle de agente

| Objetivo | Herramientas utilizadas | Resultado observado |
| --- | --- | --- |
| Días de vacaciones disponibles después de gastar 9 | `buscar_documentacion` | Recuperó la política: 25 días al año y calculó 16 restantes. No llamó a `calcular`. |
| Coste mensual de dos `m6i.large` y una `db.t3.medium` | `buscar_documentacion` | Recuperó el catálogo y respondió 240 €. No llamó a `calcular`. |

La instrucción del esquema y del sistema pide usar `calcular` para las operaciones, pero el modelo no la usó en estas dos ejecuciones. En una prueba controlada retiré `calcular` tanto del registro como de las herramientas anunciadas: el agente terminó correctamente usando solo `buscar_documentacion` y volvió a responder 240 € mediante cálculo en el texto. Por tanto, el prompt no garantiza el uso de la herramienta; para operaciones importantes conviene verificar el resultado con código, no confiar en el cálculo del modelo.
