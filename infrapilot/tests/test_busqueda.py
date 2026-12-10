"""Pruebas deterministas de búsqueda híbrida con embeddings falsos."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import rag.busqueda as busqueda
from comun import llm

ARCHIVO_PREGUNTAS = Path(__file__).resolve().parents[1] / "evals" / "preguntas_recuperacion.jsonl"
IDS_PRUEBA_HUMO = {"R-02", "R-03", "R-04"}


@pytest.fixture
def chroma_temporal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    ruta = tmp_path / "chroma"
    monkeypatch.setattr(busqueda, "CHROMA_PATH", ruta)
    return ruta


@pytest.mark.usefixtures("chroma_temporal")
def test_preguntas_de_evaluacion_recuperan_su_fuente():
    casos = [
        json.loads(linea)
        for linea in ARCHIVO_PREGUNTAS.read_text(encoding="utf-8").splitlines()
        if linea.strip()
    ]
    casos = [caso for caso in casos if caso["id"] in IDS_PRUEBA_HUMO]
    assert len(casos) == 3

    for caso in casos:
        resultados = busqueda.buscar(caso["pregunta"], k=3)
        assert caso["fuente"] in {resultado["fuente"] for resultado in resultados}


@pytest.mark.usefixtures("chroma_temporal")
def test_filtro_restringe_los_resultados_a_los_documentos_pedidos():
    permitidos = set(busqueda.FILTRO_POLITICA_Y_CATALOGO)
    resultados = busqueda.buscar(
        "¿Qué versión y coste tiene postgres_gestionado?",
        k=10,
        documentos=list(permitidos),
    )

    assert resultados
    assert {resultado["fuente"] for resultado in resultados} <= permitidos
    assert "07_catalogo_modulos_terraform.md" in {resultado["fuente"] for resultado in resultados}


def test_no_recalcula_embeddings_de_fragmentos_ya_indexados(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(busqueda, "CHROMA_PATH", tmp_path / "chroma")
    trozos = busqueda._cargar_trozos_infrapilot()
    coleccion = busqueda._crear_coleccion()
    busqueda._indexar(coleccion, trozos)

    def embeddings_no_esperados(textos: list[str]) -> list[list[float]]:
        pytest.fail(f"No debe recalcular embeddings para {len(textos)} fragmentos ya indexados")

    monkeypatch.setattr(llm, "embeddings", embeddings_no_esperados)
    busqueda._indexar(coleccion, trozos)
