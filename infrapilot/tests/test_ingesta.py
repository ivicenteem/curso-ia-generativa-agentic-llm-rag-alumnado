"""Pruebas de la ingesta incremental con el LLM falso y carpetas temporales."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import rag.busqueda as busqueda
import rag.ingesta as ingesta
from comun import llm

DOC_A, DOC_B, DOC_C = busqueda.FUENTES[:3]
FUERA_DEL_RAG = "07_catalogo_modulos_terraform.md"


def escribir(carpeta: Path, nombre: str, secciones: list[str], codigo: str = "ATL-X") -> None:
    cuerpo = "\n\n".join(f"## {s}\n\nContenido de {s}." for s in secciones)
    (carpeta / nombre).write_text(
        f"---\ntitulo: {nombre}\ncodigo: {codigo}\nclasificacion: Interno\n---\n\n# {nombre}\n\n{cuerpo}\n",
        encoding="utf-8")


@pytest.fixture(autouse=True)
def indice_temporal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(busqueda, "CHROMA_PATH", tmp_path / "indices" / "chroma")


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    carpeta = tmp_path / "docs"
    carpeta.mkdir()
    escribir(carpeta, DOC_A, ["Uno", "Dos"])
    escribir(carpeta, DOC_B, ["Tres"])
    escribir(carpeta, DOC_C, ["Cuatro"])
    escribir(carpeta, FUERA_DEL_RAG, ["Catálogo"])
    return carpeta


def trozos_por_documento() -> dict[str, list[str]]:
    resultado: dict[str, list[str]] = {}
    for m in busqueda._crear_coleccion().get(include=["metadatas"])["metadatas"]:
        resultado.setdefault(m["documento"], []).append(m["seccion"])
    return {nombre: sorted(secciones) for nombre, secciones in resultado.items()}


def test_ingesta_incremental(docs: Path, monkeypatch: pytest.MonkeyPatch):
    assert ingesta.procesar(docs) == {"nuevos": 3, "modificados": 0, "eliminados": 0, "sin_cambios": 0,
                                      "trozos_indexados": 4, "total": 4}
    assert FUERA_DEL_RAG not in trozos_por_documento()

    embebidos: list[str] = []
    original = llm.embeddings
    monkeypatch.setattr(llm, "embeddings", lambda textos: embebidos.extend(textos) or original(textos))
    assert ingesta.procesar(docs) == {"nuevos": 0, "modificados": 0, "eliminados": 0, "sin_cambios": 3,
                                      "trozos_indexados": 0, "total": 4}
    assert embebidos == []

    escribir(docs, DOC_A, ["Uno"])  # pierde una sección
    (docs / DOC_B).unlink()
    assert ingesta.procesar(docs) == {"nuevos": 0, "modificados": 1, "eliminados": 1, "sin_cambios": 1,
                                      "trozos_indexados": 1, "total": 2}
    assert len(embebidos) == 1 and "Contenido de Uno" in embebidos[0]
    assert trozos_por_documento() == {DOC_A: ["Uno"], DOC_C: ["Cuatro"]}
    assert json.loads(ingesta.ruta_manifiesto().read_text(encoding="utf-8")).keys() == {DOC_A, DOC_C}


def test_cambiar_la_cabecera_o_el_modelo_obliga_a_reindexar(docs: Path, monkeypatch: pytest.MonkeyPatch):
    ingesta.procesar(docs)
    escribir(docs, DOC_A, ["Uno", "Dos"], codigo="ATL-NUEVO")
    assert ingesta.procesar(docs)["modificados"] == 1
    monkeypatch.setattr(llm, "MODELO_EMBEDDINGS", "otro-modelo")
    assert ingesta.procesar(docs)["modificados"] == 3


def test_una_carpeta_sin_fuentes_no_vacia_el_indice(docs: Path, tmp_path: Path):
    ingesta.procesar(docs)
    vacia = tmp_path / "vacia"
    vacia.mkdir()
    with pytest.raises(FileNotFoundError):
        ingesta.procesar(vacia)
    assert busqueda._crear_coleccion().count() == 4


def test_sin_coleccion_se_ignora_el_manifiesto(docs: Path):
    ingesta.procesar(docs)
    coleccion = busqueda._crear_coleccion()
    coleccion.delete(ids=coleccion.get()["ids"])
    assert ingesta.procesar(docs)["nuevos"] == 3


def test_buscar_lee_el_indice_de_la_ingesta(monkeypatch: pytest.MonkeyPatch):
    informe = ingesta.procesar()  # documentos reales de Atlántica
    assert informe["nuevos"] == len(busqueda.FUENTES)
    metadatos = busqueda._crear_coleccion().get(include=["metadatas"])["metadatas"]
    assert all(m.keys() == {"documento", "seccion", "codigo", "clasificacion", "huella"} for m in metadatos)

    pregunta = "¿Cuándo se reúne el Comité de Cambios?"
    original = llm.embeddings

    def solo_la_pregunta(textos):
        assert textos == pregunta, "buscar() no debe reindexar lo que ya indexó la ingesta"
        return original(textos)

    monkeypatch.setattr(llm, "embeddings", solo_la_pregunta)
    assert "08_procedimiento_gestion_cambios.md" in {r["fuente"] for r in busqueda.buscar(pregunta, k=3)}
    assert busqueda._crear_coleccion().count() == informe["total"]
