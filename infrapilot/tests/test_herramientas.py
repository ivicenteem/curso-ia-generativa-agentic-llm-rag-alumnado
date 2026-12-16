"""Sesión 9, reto 2: pruebas deterministas de las herramientas, la validación de argumentos y el bucle del agente.

Sin modelo real: LLM falso (conftest), sin red y sin esperas. Reparto con el resto de pruebas de la sesión:

- Robustez de la búsqueda y formatos del contrato: ``test_integracion_s09.py``.
- Confirmación humana de la herramienta con efectos: la capa de guardarraíles (no se repite aquí).

Los importes esperados están calculados a mano con el catálogo ATL-INF-007.
"""

from __future__ import annotations

import json

import httpx
import pytest

from agente import asistente
from agente.asistente import crear_registro, responder
from agente.estado import EstadoPeticion
from comun import llm
from equipos.e2_infrapilot import herramientas as sistema
from herramientas import robustez

BASE = {"proyecto": "faro", "entorno": "dev", "centro_coste": "4120"}
RED, MICRO = {"modulo": "red_base"}, {"modulo": "vm_linux", "tipo_instancia": "t3.micro"}


def validar(recursos: list[dict], **cambios) -> dict:
    return json.loads(crear_registro().ejecutar("validar_peticion", json.dumps({**BASE, "recursos": recursos, **cambios})))


# ------------------------------------------------------------------ 1. herramientas: casos normales y límite
@pytest.mark.parametrize("gb, euros", [(1, 5), (100, 5), (101, 10)])
def test_estimar_coste_cobra_el_bucket_por_tramos_de_100_gb(gb, euros):
    salida = json.loads(crear_registro().ejecutar("estimar_coste", json.dumps(
        {"recursos": [{"modulo": "bucket_privado", "gb": gb}]})))
    assert salida["total"] == euros


def test_validar_peticion_en_el_limite_de_coste_de_dev():
    """300 € justos los aprueba el responsable; un bucket más (305 €) ya es cosa de la dirección de Sistemas."""
    bucket = {"modulo": "bucket_privado"}
    justo = [RED, {"modulo": "vm_linux", "tipo_instancia": "m6i.xlarge"}, {"modulo": "vm_linux", "tipo_instancia": "m6i.large"},
             bucket, bucket]  # 35 + 170 + 85 + 5 + 5
    en_limite, por_encima = validar(justo), validar([*justo, bucket])
    assert en_limite["coste"]["total"] == 300 and en_limite["avisos"] == []
    assert en_limite["aprobacion"].startswith("el responsable del proyecto")
    assert por_encima["coste"]["total"] == 305 and "supera el límite de 300 €" in por_encima["avisos"][0]
    assert por_encima["conforme"] is True and por_encima["aprobacion"].startswith("la dirección de Sistemas")


@pytest.mark.parametrize("nodos, conforme", [(1, False), (2, True), (10, True), (11, False)])
def test_validar_peticion_limites_de_nodos_del_cluster(nodos, conforme):
    salida = validar([{"modulo": "cluster_k8s", "nodos": nodos, "tipo_nodo": "m6i.large"}])
    assert salida["conforme"] is conforme
    assert any("entre 2 y 10 nodos" in i for i in salida["incumplimientos"]) is not conforme


def test_validar_peticion_en_pro_requiere_cab_aunque_sea_barata():
    salida = validar([{"modulo": "bucket_privado"}], entorno="pro")
    assert salida["coste"]["total"] == 40 and salida["conforme"] is True
    assert salida["requiere_cab"] is True and salida["aprobacion"].startswith("el CAB")


def test_responsable_lo_pone_el_codigo_y_la_peticion_sale_conforme():
    """E2-01, E2-04 y E2-10: sin responsable, el sistema del cliente rechaza una petición correcta. Nadie lo dice en el
    texto, así que el modelo no debe inventarlo: lo pone la sesión («por_confirmar» mientras no haya identidad)."""
    directa = sistema.validar_peticion({**BASE, "etiquetas": BASE, "recursos": [RED, MICRO]})
    assert directa["incumplimientos"] == ["Faltan etiquetas obligatorias: responsable"]

    for responsable, esperado in [({}, "por_confirmar"), ({"responsable": "ana@atlantica.example"}, "ana@atlantica.example")]:
        estado = EstadoPeticion()
        salida = json.loads(crear_registro(estado=estado, **responsable).ejecutar(
            "validar_peticion", json.dumps({**BASE, "recursos": [MICRO]})))
        assert salida["conforme"] is True and salida["coste"]["total"] == 44
        assert estado.peticion["etiquetas"]["responsable"] == esperado


# ------------------------------------------------------------------ 2. argumentos que se deben rechazar
def rechazar(cambios: dict) -> str:
    """Comprueba que se rechaza ANTES de ejecutar (no queda ninguna validación en el estado) y devuelve el error."""
    estado = EstadoPeticion()
    salida = crear_registro(estado=estado).ejecutar("validar_peticion", json.dumps({**BASE, "recursos": [MICRO], **cambios}))
    assert salida.startswith("ERROR: argumentos no válidos") and estado.validacion is None
    return salida


def test_rechaza_un_tipo_incorrecto():
    """Hueco H4 del estudio de herramientas: ``nodos: "tres"`` rompía el validador del cliente con un ValueError."""
    assert "recursos.0.nodos" in rechazar({"recursos": [{"modulo": "cluster_k8s", "nodos": "tres", "tipo_nodo": "m6i.large"}]})


@pytest.mark.parametrize("campo, valor", [("cantidad", 0), ("cantidad", 21), ("dias_copia", 36), ("gb", 0)])
def test_rechaza_un_valor_fuera_de_rango(campo, valor):
    assert f"recursos.0.{campo}" in rechazar({"recursos": [{**MICRO, campo: valor}]})


def test_rechaza_un_campo_que_no_existe():
    """Si el modelo intenta poner el responsable, se rechaza: no es un argumento suyo."""
    assert "responsable" in rechazar({"responsable": "ana@atlantica.example"})


def test_rechaza_una_peticion_sin_recursos():
    assert "recursos" in rechazar({"recursos": []})


# ------------------------------------------------------------------ 3. bucle del agente con el LLM falso
def test_bucle_con_la_secuencia_correcta_de_herramientas():  # E2-10
    falso = llm.usar_llm_falso([
        {"herramienta": "consultar_catalogo", "argumentos": {"modulo": "vm_linux"}},
        {"herramienta": "validar_peticion", "argumentos": {**BASE, "recursos": [MICRO]}},
        "Conforme: red_base y una t3.micro, 44 €/mes. Lo aprueba el responsable del proyecto.",
    ])
    resultado = responder("Una máquina pequeña en dev para pruebas de faro, la más barata. Centro de coste 4120.")
    assert [p["herramienta"] for p in resultado.pasos] == ["consultar_catalogo", "validar_peticion"]
    assert '"t3.micro": 9' in falso.recibidos[1][-1]["content"]  # cada resultado llega al modelo antes del paso siguiente
    assert '"total": 44' in falso.recibidos[2][-1]["content"]
    assert resultado.motivo == "respuesta" and resultado.llamadas_modelo == 3
    assert resultado.salida.estado == "completa" and resultado.salida.coste["total"] == 44


def test_bucle_se_recupera_si_una_herramienta_falla(monkeypatch):  # E2-06 con la búsqueda caída
    def caida(consulta, k=3):
        raise httpx.ConnectError("Ollama no responde")

    monkeypatch.setattr(asistente.indice, "contexto", caida)
    monkeypatch.setattr(robustez.time, "sleep", lambda segundos: None)
    falso = llm.usar_llm_falso([
        {"herramienta": "buscar_documentacion", "argumentos": {"consulta": "regiones permitidas"}},
        {"herramienta": "validar_peticion", "argumentos": {"proyecto": "faro", "entorno": "pre", "region": "us-east-1",
                                                           "recursos": [{"modulo": "postgres_gestionado"}]}},
        "No es conforme: us-east-1 no está permitida. Usa eu-south-2 (ATL-INF-006 §2).",
    ])
    resultado = responder("Despliega una base de datos en us-east-1 para faro pre.")
    assert falso.recibidos[1][-1]["content"].startswith("ERROR: ServicioNoDisponible")  # el modelo ve el fallo…
    assert [p["herramienta"] for p in resultado.pasos] == ["buscar_documentacion", "validar_peticion"]  # …y sigue
    assert resultado.terminado and resultado.motivo == "respuesta" and resultado.salida.estado == "no_conforme"
    assert any("Región no permitida: us-east-1" in i for i in resultado.salida.validacion["incumplimientos"])
