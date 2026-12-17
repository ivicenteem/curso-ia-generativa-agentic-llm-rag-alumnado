# Sesión 12 · Respuestas de los ejercicios 1 a 3

Alex · Equipo 2 (InfraPilot). Ejecutado el 17/12/2026 con `granite4:micro` en Ollama; el ejercicio 3, también con `gemma3:4b` como juez. Los 23 tests de la sesión pasan.

## Ejercicio 1. Extracción de actas

**Acta del 24 de noviembre (en prosa).** Extrae bien las cuatro acciones, con su responsable y su fecha (25, 26, 26 y 28 de noviembre).

**Trazabilidad.** No detecta ningún problema en las cuatro actas, pero eso no significa que no haya errores:

| Acta | Qué está mal | Por qué no se detecta |
| --- | --- | --- |
| 10/11 | Da como acción pendiente «Escalar el tema de las credenciales», cuando el acta dice que Lucía ya lo ha escalado | Lucía sí aparece en el acta; solo se comprueban los nombres |
| 17/11 | Dos acciones llevan la fecha dentro del texto («antes del 19/11», «antes del 1/12») y el campo `fecha` vacío | No se comprueba que falte la fecha |
| 3/11 | La fecha se queda como «3 de noviembre de 2026, 10:00-11:00», sin pasar a ISO | El modelo añade la hora; `normalizar_fecha` la deja como estaba, según el enunciado |

La comprobación garantiza que nadie es inventado, no que la acción sea correcta.

## Ejercicio 2. Informe de estado

La estructura, las tablas y las cifras salen del código y son correctas. Los errores están en lo único que redacta el modelo, el resumen:

- Puso la congelación de alcance el **12/12/2026**; es el 11/12/2026, como dice la tabla del mismo informe.
- Convirtió «sprint 22» en «22 sprints completados».
- Escribió una línea en vez de tres.

Frente al informe real del 20 de noviembre: el real tiene además la columna «Alcance» en el semáforo, una explicación de cada color y el plan de cada riesgo. El nuestro añade «¿Escalar?» y las fuentes. El real pone el plazo en ámbar con el piloto «En riesgo»; con la regla del ejercicio (hito en peligro → Rojo) sale rojo.

## Ejercicio 3. Validación: qué capa detecta cada error

Partí de un informe correcto, con el resumen escrito a mano, y lo estropeé de cuatro maneras. Cada juez evaluó cada versión dos veces. Guion: `prueba_juez_s12.py`; salida completa: `prueba_juez_s12.txt`.

| Informe | Comprobaciones | Juez granite4:micro | Juez gemma3:4b |
| --- | --- | --- | --- |
| Correcto | Pasa | 3/5, no cumple | 1/5, cumple |
| Cifra cambiada en el resumen (33 de 34) | **No lo detectan** | 3/5, no cumple | 1/5, cumple |
| Sin la sección de riesgos | **Lo detectan** | 3/5, no cumple | 1/5, cumple |
| Hito en riesgo cambiado a «En plazo» | **No lo detectan** | 3/5, no cumple | 1/5, cumple |
| Frase inventada en el resumen | **No lo detectan** | 3/5, no cumple | 1/5, cumple |

- **El veredicto de los dos jueces no sirve.** Cada uno da siempre lo mismo, también al informe correcto. Además, gemma se contradice: 1 sobre 5 y «cumple».
- **En los motivos sí hay pistas, pero no son fiables.** La cifra cambiada la señalan granite (2 de 2, aunque confunde qué número es el del informe) y gemma (1 de 2). La frase inventada, solo gemma (2 de 2). El hito cambiado, solo granite (2 de 2), mezclado con quejas falsas; gemma llega a decir que los hitos son fieles.
- **La comprobación de cifras se queda corta.** Busca «30 de 34 puntos» en cualquier parte del informe y lo encuentra en la sección 3, aunque el resumen diga otra cosa.

**Límites:** un solo informe, dos repeticiones y modelos pequeños. No demuestra que un juez no sirva nunca, sino que hay que calibrarlo antes de fiarse de él.

**Para el proyecto:** un «cumple» del juez no puede librar a un documento de la revisión humana. Por eso la política revisa siempre lo que alguien marca y, además, una muestra del resto con `muestra_revision`.
