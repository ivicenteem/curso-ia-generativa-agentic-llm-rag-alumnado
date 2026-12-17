"""Pruebas de documental/calibracion.py. Las notas de aquí son de ejemplo, no de la calibración real."""
import json
from pathlib import Path

import pytest

from documental import calibracion as cal

DOCUMENTAL = Path(cal.__file__).parent
CABECERA = "id;fidelidad_datos;no_inventa;marcha_atras;claridad_cab;comentario\n"


def _notas(*valores: int) -> dict[str, int]:
    return dict(zip(cal.CRITERIOS, valores, strict=True))


def test_entradas_salen_tal_cual_del_conjunto_dorado():
    lineas = (DOCUMENTAL.parent / "evals" / "golden_set.jsonl").read_text(encoding="utf-8").splitlines()
    dorado = {caso["id"]: caso["entrada"] for caso in map(json.loads, filter(str.strip, lineas))}
    entradas = json.loads((DOCUMENTAL / "entradas.json").read_text(encoding="utf-8"))
    assert len({e["id"] for e in entradas}) == 5
    assert all(e["texto"] == dorado[e["id"]] and e["motivo"] for e in entradas)


def test_la_plantilla_tiene_las_cinco_entradas_y_vacia_no_vale():
    ruta = DOCUMENTAL / "calibracion" / "plantilla_notas.csv"
    ids = [linea.split(";")[0] for linea in ruta.read_text(encoding="utf-8").splitlines()[1:]]
    assert ids == [e["id"] for e in json.loads((DOCUMENTAL / "entradas.json").read_text(encoding="utf-8"))]
    with pytest.raises(ValueError, match="falta la nota"):
        cal.leer_notas(ruta)


@pytest.mark.parametrize("nota", ["", "3", "x", "1,5"])
def test_rechaza_notas_que_no_son_0_1_o_2(tmp_path, nota):
    ruta = tmp_path / "notas_x.csv"
    ruta.write_text(f"{CABECERA}E2-01;2;2;{nota};2;\n", encoding="utf-8")
    with pytest.raises(ValueError, match="marcha_atras"):
        cal.leer_notas(ruta)


@pytest.mark.parametrize(("notas", "apta"), [
    ((2, 2, 1, 1), True), ((2, 2, 2, 0), True), ((2, 2, 0, 2), False), ((1, 1, 1, 2), False),
])
def test_es_apta_sigue_la_regla_de_la_rubrica(notas, apta):
    assert cal.es_apta(_notas(*notas)) is apta


def test_comparar_detecta_el_apto_falso_del_juez():
    personas = {"a": {"D": _notas(2, 2, 0, 2)}, "b": {"D": _notas(2, 1, 0, 2)}}
    fila = cal.comparar({"D": _notas(2, 2, 2, 2)}, personas)[0]
    assert (fila["juez"], fila["equipo"], fila["rango"]) == (8, 5.5, (5, 6))
    assert fila["apta_juez"] and not fila["apta_equipo"]
    salida = cal.tablas([fila], 2)
    assert "| D | 8/8 | 5,5/8 (5–6) | +2,5 | Marcha atrás (+2) | sí / no (0 de 2) |" in salida
    assert "(el error grave): D." in salida


def test_comparar_exige_los_mismos_documentos():
    with pytest.raises(ValueError, match="mismos documentos"):
        cal.comparar({"D": _notas(2, 2, 2, 2)}, {"a": {}})
