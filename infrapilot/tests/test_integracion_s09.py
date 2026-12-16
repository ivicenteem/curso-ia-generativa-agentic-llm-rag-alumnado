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


# ------------------------------------------------------------------ E2-13: la cantidad pedida la lee el código
E2_13 = "Para faro en dev, cuatro máquinas m6i.xlarge. Centro de coste 4120."


def test_e2_13_se_valida_la_cantidad_pedida_aunque_el_modelo_pase_una():
    """Llamada real de granite en la medición s09_integracion (trazas/s09_integracion_E2-13.jsonl): sin «cantidad»."""
    registro = crear_registro(peticion_original=E2_13)
    resultado = json.loads(registro.ejecutar("validar_peticion", json.dumps(
        {"proyecto": "faro", "entorno": "dev", "centro_coste": "4120",
         "recursos": [{"modulo": "vm_linux", "tipo_instancia": "m6i.xlarge"}]})))
    assert resultado["coste"]["total"] == 35 + 4 * 170  # 715 €, no 205 €
    assert "dirección de Sistemas" in resultado["aprobacion"]
    assert "Se validan las 4 máquinas pedidas, no 1" in resultado["avisos"]


@pytest.mark.parametrize("peticion, recursos", [
    (E2_13, [{"modulo": "vm_linux", "cantidad": 4, "tipo_instancia": "m6i.xlarge"}]),        # ya coincide
    ("Para faro en dev, dos máquinas t3.small y dos m6i.large. Centro de coste 4120.",         # dos tipos: no se toca
     [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.small"},
      {"modulo": "vm_linux", "cantidad": 1, "tipo_instancia": "m6i.large"}]),
    ("Para faro en dev, una máquina t3.small. Centro de coste 4120.",                         # no dice un número
     [{"modulo": "vm_linux", "cantidad": 1, "tipo_instancia": "t3.small"}]),
])
def test_cantidad_de_maquinas_no_se_toca_si_coincide_o_es_ambigua(peticion, recursos):
    assert asistente.maquinas_pedidas(peticion, recursos) == (recursos, None)


# ------------------------------------------------------------------ E2-03: sin total no se da ningún importe
E2_03 = "Para brujula en dev, una máquina g5.xlarge con GPU. Centro de coste 4300."


def test_e2_03_sin_total_la_respuesta_no_da_importes():
    """Respuesta real de granite en s09_integracion: presenta una m6i.large a 85 € que nadie ha pedido."""
    from comun import llm
    llm.usar_llm_falso([
        {"herramienta": "validar_peticion", "argumentos": {"proyecto": "brujula", "entorno": "dev", "centro_coste": "4300",
                                                           "recursos": [{"modulo": "vm_linux", "tipo_instancia": "g5.xlarge"}]}},
        {"herramienta": "estimar_coste", "argumentos": {"recursos": [{"modulo": "vm_linux", "tipo_instancia": "m6i.large"}]}},
        "Propuesta: m6i.large. Coste mensual estimado: 85 €/mes. No conforme: g5.xlarge no está permitido.",
    ])
    resultado = asistente.responder(E2_03)
    assert resultado.motivo == "guardarrail_salida" and resultado.salida.estado == "no_conforme"
    assert "€" not in resultado.respuesta and "g5.xlarge" in resultado.respuesta
    assert "Oficina de Arquitectura" in resultado.respuesta  # la alternativa que devuelve la herramienta


def test_con_total_los_importes_de_la_validacion_siguen_permitidos():
    estado = asistente.EstadoPeticion()
    estado.validacion = {"conforme": True, "coste": {"total": 44}}
    assert asistente.verificar_coste_sin_total("Conforme: 44 €/mes.", estado) is None
    estado.validacion = {"conforme": False, "coste": {"total": None}}
    assert asistente.verificar_coste_sin_total("No conforme. Coste: 85 €/mes.", estado)
    assert asistente.verificar_coste_sin_total("No conforme: g5.xlarge no está permitido.", estado) is None


def test_las_descripciones_llegan_al_modelo_sin_la_sangria_del_docstring():
    for esquema in crear_registro().esquemas():
        descripcion = esquema["function"]["description"]
        assert "\n " not in descripcion and descripcion == descripcion.strip(), esquema["function"]["name"]


@pytest.mark.parametrize("herramienta, argumentos, campo", [
    ("buscar_documentacion", {"consulta": "regiones permitidas", "k": 10}, "k"),
    ("consultar_catalogo", {"modulo": "vm_linux", "version": "v1"}, "version"),
])
def test_un_campo_que_no_existe_se_rechaza_en_todas_las_herramientas(herramienta, argumentos, campo):
    respuesta = crear_registro().ejecutar(herramienta, json.dumps(argumentos))
    assert respuesta == f"ERROR: argumentos no válidos: {campo}: Extra inputs are not permitted. Corrígelos y vuelve a intentarlo."
