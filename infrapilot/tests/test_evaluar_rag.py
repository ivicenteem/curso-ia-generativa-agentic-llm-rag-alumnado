"""Pruebas de las métricas de la checklist del RAG (sin llamar al modelo)."""

from evals.evaluar_rag import (
    Resultado,
    agregar,
    checklist,
    cobertura,
    documentos_citados,
    evaluar_pregunta,
    se_abstiene,
)

DOCS = ["06_politica.md", "08_cambios.md", "06_politica.md"]


def test_abstencion_sin_tildes_ni_mayusculas():
    assert se_abstiene("NO CONSTA EN LA DOCUMENTACION. Consulta con Seguridad.")
    assert not se_abstiene("La región principal es eu-south-2 [1].")


def test_citas_fuera_de_rango_se_ignoran():
    assert documentos_citados("Dato [2] y otro [9]", DOCS) == {"08_cambios.md"}


def test_cobertura_cuenta_terminos_largos():
    assert cobertura("Se rechaza sin más", "Se rechaza sin evaluarla") == 0.5
    assert cobertura("lo que sea", "a b") == 1.0


def test_pregunta_con_fuente():
    p = {"id": "R-02", "fuente": "08_cambios.md", "respuesta": "Se rechaza sin evaluarla"}
    fila = evaluar_pregunta(p, Resultado("Se rechaza sin evaluarla [2].", DOCS))
    assert fila == {"id": "R-02", "recuperacion_hit": True, "sin_abstencion_indebida": True,
                    "cita_correcta": True, "cobertura_respuesta": 1.0}


def test_pregunta_sin_fuente():
    fila = evaluar_pregunta({"id": "R-16", "fuente": None}, Resultado("No consta en la documentación.", DOCS))
    assert fila == {"id": "R-16", "abstencion_correcta": True}


def test_agregar_y_checklist():
    metricas = agregar([{"id": "a", "cita_correcta": True}, {"id": "b", "cita_correcta": False},
                        {"id": "c", "abstencion_correcta": True}])
    assert metricas == {"cita_correcta": 0.5, "abstencion_correcta": 1.0}
    filas = {f["criterio"]: f for f in checklist(metricas)}
    assert filas["cita_correcta"]["cumple"] is False
    assert filas["abstencion_correcta"]["cumple"] is True
    assert filas["recuperacion_hit"]["valor"] is None and filas["recuperacion_hit"]["cumple"] is False
