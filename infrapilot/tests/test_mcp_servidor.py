"""Sesión 10: servidor MCP (``mcp/servidor.py``) probado con un cliente MCP de verdad.

Sin modelo ni red. Casi todas las pruebas usan el cliente en memoria del SDK; una arranca el servidor por stdio, como
lo haría un IDE. La confirmación se prueba en las dos versiones del protocolo, porque cada una pregunta de una forma.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from pathlib import Path

import pytest
from mcp import Client, ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp_types import ElicitResult

from agente import asistente

RUTA = Path(__file__).resolve().parents[1] / "mcp" / "servidor.py"
# Se carga por ruta: «import mcp.servidor» buscaría dentro del SDK, que se llama igual que la carpeta.
especificacion = importlib.util.spec_from_file_location("infrapilot_mcp_servidor", RUTA)
modulo = importlib.util.module_from_spec(especificacion)
especificacion.loader.exec_module(modulo)

PETICION = {"proyecto": "faro", "entorno": "dev", "centro_coste": "4120",
            "recursos": [{"modulo": "vm_linux", "tipo_instancia": "t3.micro"}]}
NO_CONFORME = {**PETICION, "region": "us-east-1"}
CAMBIO = {"resumen": "Máquina de pruebas para faro", "plan_marcha_atras": "Destruir la máquina con el pipeline"}
REGISTRAR = ("registrar_solicitud_cambio", CAMBIO)
PROTOCOLOS = pytest.mark.parametrize("protocolo", ["legacy", "2026-07-28"])


@pytest.fixture
def solicitudes(tmp_path, monkeypatch):
    """Registro de cambios temporal: devuelve una función que lee lo registrado."""
    fichero = tmp_path / "solicitudes.jsonl"
    monkeypatch.setattr(asistente.sistema, "REGISTRO_CAMBIOS", fichero)
    return lambda: [json.loads(x) for x in fichero.read_text(encoding="utf-8").splitlines()] if fichero.exists() else []


def persona(accion: str, confirmo: bool | None = None, al_preguntar=None):
    """Simula a la persona que contesta. Guarda en ``preguntas`` lo que se le ha enseñado."""
    async def contestar(contexto, parametros):
        contestar.preguntas.append(parametros.message)
        if al_preguntar:
            await al_preguntar()
        return ElicitResult(action=accion, content=None if confirmo is None else {"confirmo": confirmo})

    contestar.preguntas = []
    return contestar


def llamar(*llamadas, protocolo: str = "auto", contesta=None, servidor=None) -> list[tuple[str, bool]]:
    """Hace las llamadas en una misma sesión MCP. Devuelve ``(texto, es_error)`` de cada una."""
    async def sesion():
        async with Client(servidor or modulo.crear_servidor(), mode=protocolo, elicitation_callback=contesta) as cliente:
            resultados = [await cliente.call_tool(nombre, argumentos) for nombre, argumentos in llamadas]
        return [(r.content[0].text, bool(r.is_error)) for r in resultados]

    return asyncio.run(sesion())


# ------------------------------------------------------------------ lista de herramientas
def test_lista_las_herramientas_con_el_mismo_contrato_que_el_agente():
    async def listar():
        async with Client(modulo.crear_servidor()) as cliente:
            return {h.name: h for h in (await cliente.list_tools()).tools}

    herramientas = asyncio.run(listar())
    del_agente = {e["function"]["name"]: e["function"]["parameters"] for e in asistente.crear_registro().esquemas()}
    assert set(herramientas) == set(del_agente) == {"buscar_documentacion", "consultar_catalogo", "estimar_coste",
                                                    "validar_peticion", "registrar_solicitud_cambio"}
    for nombre, herramienta in herramientas.items():
        assert herramienta.input_schema["additionalProperties"] is False
        if nombre != "buscar_documentacion":
            assert herramienta.input_schema == del_agente[nombre]
    k = herramientas["buscar_documentacion"].input_schema["properties"]["k"]
    assert (k["minimum"], k["maximum"], k["default"]) == (1, 8, 3)
    assert [n for n, h in herramientas.items() if not h.annotations.read_only_hint] == ["registrar_solicitud_cambio"]


def test_arranca_por_stdio_como_lo_lanzaria_un_ide(tmp_path):
    """Desde otra carpeta y con ``infrapilot/mcp`` en el disco: el SDK no se confunde con la carpeta."""
    async def sesion():
        parametros = StdioServerParameters(command=sys.executable, args=[str(RUTA)], cwd=str(tmp_path))
        async with stdio_client(parametros) as (lectura, escritura), ClientSession(lectura, escritura) as cliente:
            await cliente.initialize()
            return len((await cliente.list_tools()).tools), await cliente.call_tool("validar_peticion", PETICION)

    total, resultado = asyncio.run(sesion())
    assert total == 5 and json.loads(resultado.content[0].text)["coste"]["total"] == 44
    assert not (RUTA.parent / "__init__.py").exists()


# ------------------------------------------------------------------ llamadas correctas
def test_llamadas_correctas_devuelven_los_datos_del_cliente():
    catalogo, coste, validacion = llamar(
        ("consultar_catalogo", {"modulo": "red_base"}),
        ("estimar_coste", {"recursos": [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"}]}),
        ("validar_peticion", PETICION))
    assert json.loads(catalogo[0])["red_base"]["coste"] == 35
    assert json.loads(coste[0])["total"] == 72
    datos = json.loads(validacion[0])
    assert datos["conforme"] is True and datos["coste"]["total"] == 44  # 35 de red_base + 9
    assert not any(es_error for _, es_error in (catalogo, coste, validacion))


def test_buscar_documentacion_respeta_k(monkeypatch):
    pedidos = []
    monkeypatch.setattr(asistente.indice, "contexto", lambda consulta, k: pedidos.append(k) or "[1] Política › Regiones")
    salidas = llamar(*(("buscar_documentacion", {"consulta": "regiones", **k}) for k in ({}, {"k": 1}, {"k": 8})))
    assert pedidos == [3, 1, 8] and not any(es_error for _, es_error in salidas)


# ------------------------------------------------------------------ argumentos que se rechazan
@pytest.mark.parametrize("nombre, argumentos, pista", [
    ("validar_peticion", {**PETICION, "entorno": "produccion"}, "entorno: Input should be 'dev', 'pre' or 'pro'"),  # Literal
    ("validar_peticion", {**PETICION, "centro_coste": "41200"}, "centro_coste: String should match pattern"),  # pattern
    ("validar_peticion", {**PETICION, "responsable": "ana"}, "responsable: Extra inputs are not permitted"),  # extra="forbid"
    ("validar_peticion", {**PETICION, "recursos": [{"modulo": "vm_linux", "cantidad": 21}]}, "recursos.0.cantidad"),
    ("consultar_catalogo", {"modulo": "lambda"}, "modulo: Input should be 'red_base'"),
    ("buscar_documentacion", {"consulta": "regiones", "k": 0}, "k: Input should be greater than or equal to 1"),
    ("buscar_documentacion", {"consulta": "regiones", "k": 9}, "k: Input should be less than or equal to 8"),
    ("estimar_coste", {"recursos": [{"modulo": "vm_linux"}]}, "vm_linux necesita «tipo_instancia» (uno de: t3.micro"),
    ("borrar_todo", {}, "no existe. Disponibles: buscar_documentacion"),
])
def test_argumentos_malos_vuelven_como_error_que_dice_que_corregir(nombre, argumentos, pista):
    [(texto, es_error)] = llamar((nombre, argumentos))
    assert es_error and texto.startswith("ERROR: ") and pista in texto


def test_busqueda_caida_vuelve_como_error(monkeypatch):
    def caida(consulta, k):
        raise ConnectionError("Ollama no responde")

    monkeypatch.setattr(asistente.indice, "contexto", caida)
    monkeypatch.setattr("herramientas.robustez.time.sleep", lambda segundos: None)
    [(texto, es_error)] = llamar(("buscar_documentacion", {"consulta": "regiones"}))
    assert es_error and texto.startswith("ERROR: ServicioNoDisponible")


# ------------------------------------------------------------------ acción con efectos
@PROTOCOLOS
def test_registra_si_es_conforme_y_la_persona_confirma(solicitudes, monkeypatch, protocolo):
    monkeypatch.setenv("INFRAPILOT_RESPONSABLE", "ana@atlantica.example")
    contesta = persona("accept", True)
    _, (texto, es_error) = llamar(("validar_peticion", PETICION), REGISTRAR, protocolo=protocolo, contesta=contesta)
    assert not es_error and json.loads(texto)["estado"] == "pendiente_aprobacion"
    [solicitud] = solicitudes()
    assert solicitud["solicitante"] == "ana@atlantica.example" and "vm_linux" in solicitud["terraform"]
    [pregunta] = contesta.preguntas  # una sola pregunta, con lo que se ha validado
    for dato in ("faro", "dev", "eu-south-2", "4120", "t3.micro", "44 €", CAMBIO["plan_marcha_atras"], "ana@atlantica.example"):
        assert dato in pregunta


@PROTOCOLOS
@pytest.mark.parametrize("accion, confirmo", [("decline", None), ("decline", True), ("cancel", None), ("accept", False),
                                              ("accept", None)])
def test_sin_un_si_explicito_no_se_registra(solicitudes, protocolo, accion, confirmo):
    contesta = persona(accion, confirmo)
    _, (texto, es_error) = llamar(("validar_peticion", PETICION), REGISTRAR, protocolo=protocolo, contesta=contesta)
    assert es_error and texto.startswith("ERROR: acción no autorizada")
    assert len(contesta.preguntas) == 1 and solicitudes() == []


@PROTOCOLOS
def test_si_el_cliente_no_puede_preguntar_no_se_registra(solicitudes, protocolo):
    _, (texto, es_error) = llamar(("validar_peticion", PETICION), REGISTRAR, protocolo=protocolo)
    assert es_error and "no puede pedir confirmación" in texto and solicitudes() == []


@PROTOCOLOS
@pytest.mark.parametrize("antes", [
    [],
    [("validar_peticion", NO_CONFORME)],
    [("validar_peticion", PETICION), ("validar_peticion", NO_CONFORME)],  # manda la última validación…
    [("validar_peticion", PETICION), ("validar_peticion", {**PETICION, "entorno": "produccion"})],  # …aunque falle
], ids=["sin_validar", "no_conforme", "ultima_no_conforme", "ultima_con_error"])
def test_sin_validacion_conforme_ni_se_pregunta(solicitudes, protocolo, antes):
    contesta = persona("accept", True)
    texto, es_error = llamar(*antes, REGISTRAR, protocolo=protocolo, contesta=contesta)[-1]
    assert es_error and texto == asistente.ERROR_SIN_VALIDACION
    assert contesta.preguntas == [] and solicitudes() == []


def test_argumentos_malos_del_registro_se_rechazan_sin_preguntar(solicitudes):
    contesta = persona("accept", True)
    salidas = llamar(("validar_peticion", PETICION),
                     ("registrar_solicitud_cambio", {**CAMBIO, "plan_marcha_atras": " " * 20}),
                     ("registrar_solicitud_cambio", {**CAMBIO, "terraform": "resource {}"}), contesta=contesta)
    assert "plan_marcha_atras" in salidas[1][0] and "terraform" in salidas[2][0]
    assert all(es_error for _, es_error in salidas[1:]) and contesta.preguntas == [] and solicitudes() == []


@PROTOCOLOS
def test_repetir_el_registro_no_lo_duplica(solicitudes, protocolo):
    contesta = persona("accept", True)
    *_, (texto, es_error) = llamar(("validar_peticion", PETICION), REGISTRAR, REGISTRAR, protocolo=protocolo, contesta=contesta)
    assert es_error and texto == asistente.ERROR_SIN_VALIDACION and len(solicitudes()) == 1


@PROTOCOLOS
def test_si_la_peticion_cambia_mientras_confirma_no_se_registra_la_nueva(solicitudes, protocolo):
    """La persona ve una máquina de 9 € y, antes de que conteste, se valida otra de 170 €."""
    servidor = modulo.crear_servidor()
    cara = {**PETICION, "recursos": [{"modulo": "vm_linux", "tipo_instancia": "m6i.xlarge"}]}

    async def cambiar():
        if len(contesta.preguntas) == 1:
            await servidor.call_tool("validar_peticion", cara)

    contesta = persona("accept", True, al_preguntar=cambiar)
    _, (texto, es_error) = llamar(("validar_peticion", PETICION), REGISTRAR, protocolo=protocolo, contesta=contesta, servidor=servidor)
    if protocolo == "legacy":
        assert es_error and texto == modulo.PETICION_CAMBIADA and solicitudes() == []
    else:  # en el protocolo nuevo se vuelve a preguntar, ahora con la petición actual
        assert not es_error and len(contesta.preguntas) == 2
        assert "t3.micro" in contesta.preguntas[0] and "m6i.xlarge" in contesta.preguntas[1]
        assert "m6i.xlarge" in solicitudes()[0]["terraform"]
