"""Ingesta incremental del índice de InfraPilot (Práctica 7, parte 1.1).

Mantiene al día la colección Chroma que consulta ``rag.busqueda``: solo reprocesa los documentos
nuevos o modificados y borra los eliminados. Configuración ganadora de la sesión 6
(``docs/comparativa_busqueda.md``): ``embeddinggemma``, trozos por secciones de hasta 1500
caracteres y las 5 fuentes del ADR-002.

Ejecución (desde ``infrapilot/``)::

    python -m rag.ingesta
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import rag.busqueda as busqueda
from comun import llm
from comun.documentos import CARPETA_DOCUMENTOS, Documento, cargar_documentos, trocear_por_secciones

MODELO_GANADOR = "embeddinggemma"
MAX_CARACTERES = 1500


def ruta_manifiesto() -> Path:
    """Junto a la carpeta de Chroma, para que borrar ``indices/`` elimine las dos cosas."""
    return busqueda.CHROMA_PATH.parent / f"{busqueda.NOMBRE_COLECCION}_manifiesto.json"


def huella(documento: Documento) -> str:
    """SHA-256 (16 caracteres) de todo lo que determina los trozos guardados del documento.

    Además del texto incluye la cabecera, porque ``codigo`` y ``clasificacion`` se guardan como
    metadatos, y el modelo de embeddings, porque los vectores de dos modelos no son comparables.
    """
    contenido = [llm.MODELO_EMBEDDINGS, MAX_CARACTERES, documento.titulo, documento.metadatos, documento.texto]
    return hashlib.sha256(json.dumps(contenido, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def clasificar_cambios(actuales: dict[str, str], manifiesto: dict[str, str]) -> dict[str, list[str]]:
    """Compara las huellas actuales ``{nombre: huella}`` con las de la última ingesta."""
    comunes = actuales.keys() & manifiesto.keys()
    return {
        "nuevos": sorted(actuales.keys() - manifiesto.keys()),
        "modificados": sorted(n for n in comunes if actuales[n] != manifiesto[n]),
        "eliminados": sorted(manifiesto.keys() - actuales.keys()),
        "sin_cambios": sorted(n for n in comunes if actuales[n] == manifiesto[n]),
    }


def _indexar_documento(coleccion, documento: Documento, marca: str) -> int:
    trozos = trocear_por_secciones(documento, MAX_CARACTERES)
    if not trozos:  # Chroma no admite un upsert sin elementos
        return 0
    coleccion.upsert(
        ids=[t.id for t in trozos],
        documents=[t.texto for t in trozos],
        embeddings=llm.embeddings([t.texto for t in trozos]),
        metadatas=[
            {
                "documento": t.documento,
                "seccion": t.seccion,
                "codigo": t.metadatos.get("codigo", ""),
                "clasificacion": t.metadatos.get("clasificacion", ""),
                "huella": marca,
            }
            for t in trozos
        ],
    )
    return len(trozos)


def procesar(carpeta: Path | str = CARPETA_DOCUMENTOS) -> dict[str, int]:
    """Ejecuta una ingesta incremental de ``busqueda.FUENTES`` y guarda el manifiesto.

    Devuelve ``{"nuevos", "modificados", "eliminados", "sin_cambios", "trozos_indexados", "total"}``.
    """
    documentos = {d.nombre: d for d in cargar_documentos(Path(carpeta)) if d.nombre in busqueda.FUENTES}
    if not documentos:  # una ruta equivocada no debe vaciar el índice
        raise FileNotFoundError(f"No hay ninguna fuente de InfraPilot en {carpeta}")

    coleccion = busqueda._crear_coleccion()
    ruta = ruta_manifiesto()
    # Si la colección está vacía, el manifiesto no vale: se indexa todo.
    manifiesto = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() and coleccion.count() else {}
    huellas = {nombre: huella(documento) for nombre, documento in documentos.items()}
    cambios = clasificar_cambios(huellas, manifiesto)

    # Primero se borra: el upsert no quita los trozos sobrantes de un documento que pierde secciones.
    # También los nuevos, porque buscar() pudo haberlos indexado antes sin pasar por el manifiesto.
    a_indexar = cambios["nuevos"] + cambios["modificados"]
    for nombre in a_indexar + cambios["eliminados"]:
        coleccion.delete(where={"documento": nombre})
    trozos = sum(_indexar_documento(coleccion, documentos[n], huellas[n]) for n in a_indexar)

    # El manifiesto va al final: si la ingesta falla a medias, la siguiente repite lo pendiente.
    ruta.write_text(json.dumps(huellas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {**{tipo: len(nombres) for tipo, nombres in cambios.items()},
            "trozos_indexados": trozos, "total": coleccion.count()}


def main() -> None:
    print(f"Modelo de embeddings: {llm.MODELO_EMBEDDINGS} en {llm.URL_BASE}")
    if MODELO_GANADOR not in llm.MODELO_EMBEDDINGS:
        print(f"AVISO: la configuración del equipo usa {MODELO_GANADOR}; revisa EMBED_MODEL en el .env")
    informe = procesar()
    print("Ingesta: " + " · ".join(f"{clave.replace('_', ' ')}: {valor}" for clave, valor in informe.items()))


if __name__ == "__main__":
    main()
