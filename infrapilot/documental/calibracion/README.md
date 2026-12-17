# Cómo puntuar los 5 documentos

Queremos saber si el juez acierta. Para eso, las cuatro personas puntúan los mismos documentos con la misma rúbrica, sin ver la nota del juez ni las de los demás.

1. Copia `plantilla_notas.csv` como `notas_<tu nombre>.csv`: `notas_alex.csv`, `notas_cris.csv`, `notas_fio.csv` o `notas_inaki.csv`.
2. Abre `../rubrica_juez.md` y los cinco documentos de `../../salidas/solicitudes_cab/` (los `.md`). Para la fidelidad, compáralos con los datos de `resultados` en el `.json` del mismo nombre.
3. Pon **0, 1 o 2** en cada criterio. Si das menos de 2, escribe en `comentario` qué has visto, con la frase del documento. No uses punto y coma dentro del comentario.
4. Envía tu fichero a Alex **por privado**. No lo subas al repositorio: los demás lo verían antes de puntuar.

Quien ya haya visto la nota del juez de un documento lo dice en el comentario, y se indica en el informe.

Alex sube los cuatro ficheros a la vez, junto con `notas_juez.csv` (las notas de `validacion.juzgar`, en el mismo formato), y ejecuta desde `infrapilot/`:

    python -m documental.calibracion

El programa se para si falta alguna nota. Si un documento se vuelve a generar, hay que puntuarlo otra vez.
