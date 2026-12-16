"""Sesión 9: contratos con tipos cerrados y robustez de la búsqueda (timeout y reintentos con espera exponencial).

Deterministas: LLM falso (conftest), sin red y sin esperas reales. La confirmación humana de la herramienta con efectos
y el modo degradado los prueba la capa de guardarraíles."""

from __future__ import annotations

import json
import time

import httpx
import pytest

from agente import asistente
from agente.asistente import crear_registro
from herramientas import robustez
from herramientas.robustez import ServicioNoDisponible, con_timeout, reintentar

PETICION = {"proyecto": "faro", "entorno": "pre", "centro_coste": "4120",
            "recursos": [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"}]}
# ------------------------------------------------------------------ robustez
def test_reintentar_absorbe_fallos_transitorios_con_espera_exponencial():
    fallos, esperas = [httpx.ConnectError("caído"), TimeoutError("lento")], []

    def llamada():
        if fallos:
            raise fallos.pop(0)
        return "ok"

    assert reintentar(llamada, reintentos=2, dormir=esperas.append) == "ok"
    assert esperas == [0.5, 1.0]


def test_reintentar_no_repite_un_error_definitivo():
    llamadas = []

    def llamada():
        llamadas.append(1)
        raise ValueError("dato mal formado")

    with pytest.raises(ValueError):
        reintentar(llamada, reintentos=3, dormir=lambda s: None)
    assert len(llamadas) == 1


def test_reintentar_agota_y_lanza_servicio_no_disponible():
    def llamada():
        raise ConnectionError("rechazada")

    with pytest.raises(ServicioNoDisponible, match="tras 3 intentos"):
        reintentar(llamada, reintentos=2, dormir=lambda s: None)


def test_con_timeout_corta_una_llamada_lenta():
    inicio = time.perf_counter()
    with pytest.raises(TimeoutError):
        con_timeout(time.sleep, 2, segundos=0.1)
    assert time.perf_counter() - inicio < 1


def test_busqueda_caida_se_reintenta_y_llega_al_modelo_como_error(monkeypatch):
    llamadas = []

    def caido(consulta, k=3):
        llamadas.append(consulta)
        raise httpx.ConnectError("Ollama no responde")

    monkeypatch.setattr(asistente.indice, "contexto", caido)
    monkeypatch.setattr(robustez.time, "sleep", lambda s: None)
    salida = crear_registro().ejecutar("buscar_documentacion", json.dumps({"consulta": "regiones permitidas"}))
    assert salida.startswith("ERROR: ServicioNoDisponible") and "tras 3 intentos" in salida
    assert len(llamadas) == 1 + asistente.REINTENTOS_BUSQUEDA


# ------------------------------------------------------------------ contrato: tipos cerrados y formatos
@pytest.mark.parametrize("cambio", [{"entorno": "produccion"}, {"centro_coste": "41200"}, {"proyecto": "proyecto faro"},
                                    {"region": "Irlanda"}])
def test_contrato_rechaza_valores_fuera_de_formato(cambio):
    salida = crear_registro().ejecutar("validar_peticion", json.dumps({**PETICION, **cambio}))
    assert salida.startswith("ERROR: argumentos no válidos") and next(iter(cambio)) in salida


def test_tipo_no_permitido_pasa_el_contrato_y_lo_explica_la_politica():
    """Abierto a propósito (E2-03): si Pydantic lo rechazara, el modelo lo cambiaría sin decirlo."""
    peticion = {**PETICION, "recursos": [{"modulo": "vm_linux", "tipo_instancia": "g5.xlarge"}]}
    salida = json.loads(crear_registro().ejecutar("validar_peticion", json.dumps(peticion)))
    assert salida["conforme"] is False and any("Arquitectura" in a for a in salida["alternativas"])


# ------------------------------------------------------------------ errores claros de estimar_coste
@pytest.mark.parametrize("recurso, explicacion", [
    ({"modulo": "vm_linux"}, "vm_linux necesita «tipo_instancia» (uno de: t3.micro"),
    ({"modulo": "vm_linux", "tipo_instancia": "t3.large"}, "tipo_instancia 't3.large' no tiene precio"),
    ({"modulo": "eks_cluster"}, "el módulo 'eks_cluster' no está en el catálogo"),
    ({"modulo": "cluster_k8s", "tipo_nodo": "m6i.large"}, "cluster_k8s necesita «nodos»"),
    ({"modulo": "postgres_gestionado"}, "postgres_gestionado necesita «clase» (uno de: db.t3.medium"),
])
def test_estimar_coste_explica_que_falta_en_vez_de_keyerror(recurso, explicacion):
    respuesta = crear_registro().ejecutar("estimar_coste", json.dumps({"recursos": [recurso]}))
    assert respuesta.startswith("ERROR: no se puede calcular el coste")
    assert explicacion in respuesta
    assert "KeyError" not in respuesta


def test_estimar_coste_con_datos_completos_sigue_calculando():
    respuesta = json.loads(crear_registro().ejecutar("estimar_coste", json.dumps({"recursos": [
        {"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"},
        {"modulo": "postgres_gestionado", "clase": "db.t3.medium", "dias_copia": 7}]})))
    assert respuesta["total"] == 2 * 36 + 70
