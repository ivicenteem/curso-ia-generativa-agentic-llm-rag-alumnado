"""Pruebas deterministas de búsqueda híbrida con embeddings falsos."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import rag.busqueda as busqueda
import rag.indice as indice
from comun import llm

ARCHIVO_PREGUNTAS = Path(__file__).resolve().parents[1] / "evals" / "preguntas_recuperacion.jsonl"
IDS_PRUEBA_HUMO = {"R-01", "R-02", "R-03"}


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
    permitidos = set(busqueda.FILTRO_OPERACIONES)
    resultados = busqueda.buscar(
        "¿Cuándo se reúne el Comité de Cambios?",
        k=3,
        documentos=list(permitidos),
    )

    assert resultados
    assert {resultado["fuente"] for resultado in resultados} <= permitidos
    assert "08_procedimiento_gestion_cambios.md" in {resultado["fuente"] for resultado in resultados}


def test_no_recalcula_embeddings_de_fragmentos_ya_indexados(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(busqueda, "CHROMA_PATH", tmp_path / "chroma")
    trozos = busqueda._cargar_trozos_infrapilot()
    coleccion = busqueda._crear_coleccion()
    busqueda._indexar(coleccion, trozos)

    def embeddings_no_esperados(textos: list[str]) -> list[list[float]]:
        pytest.fail(f"No debe recalcular embeddings para {len(textos)} fragmentos ya indexados")

    monkeypatch.setattr(llm, "embeddings", embeddings_no_esperados)
    busqueda._indexar(coleccion, trozos)


def test_indice_usa_busqueda_semantica_y_conserva_formatos(monkeypatch: pytest.MonkeyPatch):
    llamadas = []
    resultado = {
        "fuente": "08_procedimiento_gestion_cambios.md",
        "seccion": "2. Comité de Cambios",
        "referencia": "08_procedimiento_gestion_cambios.md › 2. Comité de Cambios",
        "puntuacion": 0.9,
        "texto": "El CAB se reúne los jueves a las 10:00.",
    }

    def buscar_falso(consulta: str, k: int = 3) -> list[dict]:
        llamadas.append((consulta, k))
        return [resultado]

    monkeypatch.setattr(llm, "es_falso", lambda: False)
    monkeypatch.setattr(busqueda, "buscar", buscar_falso)

    assert indice.buscar("¿Cuándo se reúne el Comité de Cambios?", k=5) == [resultado]
    assert indice.contexto("¿Cuándo se reúne el Comité de Cambios?", k=5) == (
        "[1] 08_procedimiento_gestion_cambios.md › 2. Comité de Cambios\n"
        "El CAB se reúne los jueves a las 10:00."
    )
    assert llamadas == [
        ("¿Cuándo se reúne el Comité de Cambios?", 5),
        ("¿Cuándo se reúne el Comité de Cambios?", 5),
    ]


def test_indice_con_llm_falso_no_usa_busqueda_persistente(monkeypatch: pytest.MonkeyPatch):
    assert llm.es_falso()

    def busqueda_persistente_no_esperada(consulta: str, k: int = 3) -> list[dict]:
        pytest.fail("Con el LLM falso, indice.buscar() no debe consultar Chroma")

    monkeypatch.setattr(busqueda, "buscar", busqueda_persistente_no_esperada)

    resultados = indice.buscar("¿Cuándo se reúne el Comité de Cambios?")

    assert resultados
    assert {resultado["fuente"] for resultado in resultados} <= set(busqueda.FUENTES)
