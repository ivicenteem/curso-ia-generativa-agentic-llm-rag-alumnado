"""Pruebas del formato común de la solicitud de cambio (documental/modelo.py)."""
import pytest

from documental.modelo import (
    DOCUMENTOS,
    NORMA,
    SECCIONES,
    SECCIONES_NORMA,
    Dato,
    Fuente,
    SolicitudCAB,
    cargar,
    guardar,
    huella,
)


def solicitud_de_prueba(**cambios) -> SolicitudCAB:
    secciones = {s: f"Texto de {s.lower()}." for s in SECCIONES}
    datos = [
        Dato("total_mensual", "755 €", Fuente("herramienta", "estimar_coste", "total_mensual")),
        Dato("ventana", "martes 22:00-02:00", Fuente("documento", NORMA, "§3")),
        Dato("proyecto", "faro", Fuente("peticion", "E2-04", "proyecto")),
    ]
    base = dict(id_entrada="E2-04", secciones=secciones, datos=datos, texto="# Solicitud\n", metadatos={"modelo": "falso"})
    base.update(cambios)
    return SolicitudCAB(**base)


def test_las_secciones_de_la_norma_son_las_ocho_de_08_y_estan_en_el_documento():
    assert len(SECCIONES_NORMA) == 8
    assert set(SECCIONES_NORMA) <= set(SECCIONES)
    norma = (DOCUMENTOS / NORMA).read_text(encoding="utf-8").lower()
    for palabra in ("descripción", "motivo", "sistemas afectados", "plan de despliegue",
                    "plan de marcha atrás", "pruebas realizadas en preproducción", "ventana propuesta", "responsable"):
        assert palabra in norma


def test_fuente_rechaza_tipos_desconocidos_y_referencias_vacias():
    with pytest.raises(ValueError):
        Fuente("inventada", "x")
    with pytest.raises(ValueError):
        Fuente("documento", "  ")
    assert str(Fuente("documento", NORMA, "§3")) == f"{NORMA} §3"


def test_secciones_que_faltan_detecta_ausentes_y_vacias():
    solicitud = solicitud_de_prueba()
    assert solicitud.secciones_que_faltan() == []
    del solicitud.secciones["Plan de marcha atrás"]
    solicitud.secciones["Responsable"] = "   "
    assert solicitud.secciones_que_faltan() == ["Plan de marcha atrás", "Responsable"]


def test_guardar_y_cargar_conservan_todo(tmp_path):
    solicitud = solicitud_de_prueba()
    ruta_md, ruta_json = guardar(solicitud, tmp_path)
    assert ruta_md.read_text(encoding="utf-8") == "# Solicitud\n"
    assert ruta_json.name == "E2-04.json"
    leida = cargar("E2-04", tmp_path)
    assert leida == solicitud
    assert leida.dato("total_mensual").fuente == Fuente("herramienta", "estimar_coste", "total_mensual")
    assert leida.dato("no_existe") is None


def test_huella_es_corta_y_estable():
    assert huella("prompt") == huella("prompt")
    assert huella("prompt") != huella("prompt ")
    assert len(huella("prompt")) == 12
