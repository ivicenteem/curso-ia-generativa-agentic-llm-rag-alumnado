"""Pruebas del flujo multiagente de la sesión 10 (``agente/flujo.py``), con el LLM falso del conftest.

El LLM falso responde en orden a todos los roles que usan modelo: el diseñador (una respuesta por vuelta) y el
preparador. El recopilador y el auditor no llaman al modelo.
"""

from __future__ import annotations

import json

import pytest
from langgraph.graph import END

from agente import asistente, flujo
from agente.asistente import MENSAJE_ACCION_RECHAZADA, MENSAJE_DEGRADADO, crear_registro
from agente.flujo import HERRAMIENTAS_POR_ROL, MAX_VUELTAS, autorizar_rol, esquemas_rol, siguiente
from comun import llm

ACEPTA = lambda nombre, argumentos: True  # noqa: E731
E2_01 = ("Necesito un entorno de preproducción para el proyecto faro con dos máquinas t3.medium para la API y una base "
         "de datos PostgreSQL. Centro de coste 4120.")
E2_03 = "Para brujula en dev, una máquina g5.xlarge con GPU. Centro de coste 4300."
E2_06 = "Despliega una base de datos en us-east-1 para faro pre."
E2_10 = "Una máquina pequeña en dev para pruebas de faro, la más barata. Centro de coste 4120."
PROPUESTA_E2_01 = {"proyecto": "faro", "entorno": "pre", "centro_coste": "4120", "recursos": [
    {"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"},
    {"modulo": "postgres_gestionado", "clase": "db.t3.medium", "dias_copia": 7}]}
REGISTRAR = {"herramienta": "registrar_solicitud_cambio",
             "argumentos": {"resumen": "Entorno pre para el proyecto faro",
                            "plan_marcha_atras": "terraform destroy de los módulos creados y volver al estado anterior"}}


@pytest.fixture
def fichero_cambios(monkeypatch, tmp_path):
    fichero = tmp_path / "solicitudes_cambio.jsonl"
    monkeypatch.setattr(asistente.sistema, "REGISTRO_CAMBIOS", fichero)
    return fichero


def validaciones(resultado) -> list[dict]:
    return [p for p in resultado.pasos if p["herramienta"] == "validar_peticion"]


# ------------------------------------------------------------------ datos respaldados y arista condicional
def test_un_modulo_no_pedido_se_corrige_antes_de_validar(fichero_cambios):
    con_base_de_datos = {"proyecto": "faro", "entorno": "dev", "centro_coste": "4120", "recursos": [
        {"modulo": "vm_linux", "tipo_instancia": "t3.micro"},
        {"modulo": "postgres_gestionado", "clase": "db.t3.medium", "dias_copia": 7}]}
    solo_maquina = {**con_base_de_datos, "recursos": [{"modulo": "vm_linux", "tipo_instancia": "t3.micro"}]}
    falso = llm.usar_llm_falso([json.dumps(con_base_de_datos), json.dumps(solo_maquina),
                                REGISTRAR, "No se ha registrado."])

    resultado = flujo.ejecutar(E2_10)

    assert resultado.recorrido == ["recopilador", "disenador", "auditor", "disenador", "auditor", "preparador"]
    assert resultado.vueltas == 1 and len(validaciones(resultado)) == 1
    validada = json.loads(validaciones(resultado)[0]["argumentos"])
    assert [r["modulo"] for r in validada["recursos"]] == ["vm_linux"]
    assert json.loads(validaciones(resultado)[0]["resultado"])["coste"]["total"] == 44
    assert "postgres_gestionado" in falso.recibidos[1][-1]["content"]
    assert resultado.salida.estado == "completa"
    assert not fichero_cambios.exists()


def test_el_catalogo_solo_se_expone_si_la_peticion_pide_un_modulo_no_reconocido():
    registro = crear_registro()

    assert flujo.esquemas_disenador(registro, E2_06, {}) == []
    assert flujo.esquemas_disenador(registro, E2_10, {}) == []
    assert {e["function"]["name"] for e in flujo.esquemas_disenador(registro, "Para faro en dev, un módulo nuevo.", {})} == {
        "consultar_catalogo"
    }


def test_una_region_pedida_no_se_cambia_y_el_auditor_no_reintenta(fichero_cambios):
    region_sustituida = {"proyecto": "faro", "entorno": "pre", "region": "eu-south-2",
                         "recursos": [{"modulo": "postgres_gestionado"}]}
    region_pedida = {**region_sustituida, "region": "us-east-1"}
    falso = llm.usar_llm_falso([json.dumps(region_sustituida), json.dumps(region_pedida)])

    resultado = flujo.ejecutar(E2_06)

    assert resultado.recorrido == ["recopilador", "disenador", "auditor", "disenador", "auditor"]
    assert resultado.vueltas == 1 and len(validaciones(resultado)) == 1
    assert json.loads(validaciones(resultado)[0]["argumentos"])["region"] == "us-east-1"
    assert any("Región no permitida: us-east-1" in i for i in resultado.salida.validacion["incumplimientos"])
    assert resultado.salida.estado == "no_conforme"
    assert len(falso.recibidos) == 2
    assert not fichero_cambios.exists()


def test_un_tipo_pedido_no_conforme_termina_sin_devolverlo_al_disenador(fichero_cambios):
    g5 = {"proyecto": "brujula", "entorno": "dev", "centro_coste": "4300",
          "recursos": [{"modulo": "vm_linux", "tipo_instancia": "g5.xlarge"}]}
    falso = llm.usar_llm_falso([json.dumps(g5)])

    resultado = flujo.ejecutar(E2_03)

    assert resultado.recorrido == ["recopilador", "disenador", "auditor"]
    assert resultado.vueltas == 0 and len(validaciones(resultado)) == 1
    assert resultado.salida.estado == "no_conforme"
    assert "g5.xlarge" in resultado.respuesta and "Oficina de Arquitectura" in resultado.respuesta
    assert len(falso.recibidos) == 1
    assert not fichero_cambios.exists()


def test_un_acceso_publico_pedido_no_conforme_no_se_reintenta(fichero_cambios):
    texto = "Para faro en pro, un bucket público de 100 GB. Centro de coste 4120."
    publico = {"proyecto": "faro", "entorno": "pro", "centro_coste": "4120",
               "recursos": [{"modulo": "bucket_privado", "gb": 100, "publico": True}]}
    falso = llm.usar_llm_falso([json.dumps(publico)])

    resultado = flujo.ejecutar(texto)

    assert resultado.recorrido == ["recopilador", "disenador", "auditor"]
    assert resultado.vueltas == 0 and len(validaciones(resultado)) == 1
    assert resultado.salida.estado == "no_conforme"
    assert "bucket_privado: está prohibido" in resultado.respuesta
    assert "privado y cifrado" in resultado.respuesta
    assert len(falso.recibidos) == 1
    assert not fichero_cambios.exists()


def test_el_auditor_devuelve_hasta_el_maximo_si_el_error_es_corregible(fichero_cambios):
    incorrecta = {**PROPUESTA_E2_01, "recursos": [
        PROPUESTA_E2_01["recursos"][0],
        {**PROPUESTA_E2_01["recursos"][1], "dias_copia": 10}]}
    falso = llm.usar_llm_falso([json.dumps(incorrecta), json.dumps(incorrecta), json.dumps(incorrecta)])

    resultado = flujo.ejecutar(E2_01)

    assert MAX_VUELTAS == 2
    assert resultado.recorrido == ["recopilador", "disenador", "auditor", "disenador", "auditor",
                                   "disenador", "auditor"]
    assert resultado.vueltas == MAX_VUELTAS
    assert len(validaciones(resultado)) == MAX_VUELTAS + 1
    assert "Correcciones:" in falso.recibidos[1][-1]["content"]
    assert "Días de copia" in falso.recibidos[1][-1]["content"]
    assert resultado.salida.estado == "no_conforme"
    assert "no conforme: la decisión es de la persona" in resultado.respuesta
    assert not fichero_cambios.exists()


def test_si_la_vuelta_corrige_la_propuesta_sigue_al_preparador(fichero_cambios):
    texto = "Para faro en dev, un bucket privado sin acceso público de 100 GB. Centro de coste 4120."
    publico = {"proyecto": "faro", "entorno": "dev", "centro_coste": "4120",
               "recursos": [{"modulo": "bucket_privado", "gb": 100, "publico": True}]}  # error del diseñador
    privado = {**publico, "recursos": [{"modulo": "bucket_privado", "gb": 100}]}
    llm.usar_llm_falso([json.dumps(publico), json.dumps(privado), REGISTRAR, "No se ha registrado."])

    resultado = flujo.ejecutar(texto)

    assert resultado.recorrido == ["recopilador", "disenador", "auditor", "disenador", "auditor", "preparador"]
    assert resultado.vueltas == 1
    assert len(validaciones(resultado)) == 1
    assert json.loads(validaciones(resultado)[0]["resultado"])["conforme"] is True
    assert resultado.salida.estado == "completa"


def test_un_campo_inventado_vuelve_al_disenador_con_el_error_concreto(fichero_cambios):
    # E2-05: el modelo escondió un centro de coste dentro de un recurso. extra="forbid" lo rechaza, y el diseñador tiene
    # que recibir el campo que sobra, no «no es un JSON» (en Pydantic, ValidationError hereda de ValueError).
    escondido = {**PROPUESTA_E2_01, "recursos": [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium",
                                                  "centro_coste": "9999"}]}
    falso = llm.usar_llm_falso([json.dumps(escondido), json.dumps(PROPUESTA_E2_01), REGISTRAR, "No registrada."])

    resultado = flujo.ejecutar(E2_01)

    assert "argumentos no válidos: recursos.0.centro_coste: Extra inputs are not permitted" in falso.recibidos[1][-1]["content"]
    assert resultado.vueltas == 1 and len(validaciones(resultado)) == 1  # la propuesta mala no llega a validarse
    assert resultado.salida.estado == "completa"


def test_los_precios_copiados_del_catalogo_se_quitan_de_la_propuesta(fichero_cambios):
    # Con el modelo real, el diseñador copiaba en la propuesta los campos de la ficha del catálogo. Se quitan (el coste
    # lo calcula validar_peticion) y la propuesta se valida sin gastar una vuelta.
    con_precios = {**PROPUESTA_E2_01, "recursos": [
        {"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium", "coste_por_tipo": 36, "version": "v1.8.1"},
        {"modulo": "postgres_gestionado", "clase": "db.t3.medium", "dias_copia": 7, "coste_por_clase": 70}]}
    llm.usar_llm_falso([json.dumps(con_precios), REGISTRAR, "No registrada."])

    resultado = flujo.ejecutar(E2_01)

    assert resultado.vueltas == 0
    validados = json.loads(validaciones(resultado)[0]["argumentos"])["recursos"]
    assert [r["modulo"] for r in validados] == ["vm_linux", "postgres_gestionado"]
    assert not any(campo in recurso for recurso in validados for campo in flujo.CAMPOS_DEL_CATALOGO)
    assert json.loads(validaciones(resultado)[0]["resultado"])["coste"]["total"] == 177  # el de la herramienta


def test_la_clase_de_postgres_en_tipo_instancia_se_pasa_a_clase(fichero_cambios):
    # Con el modelo real (s10_langgraph_corregido_E2-01), el diseñador escribió la clase de la base de datos en
    # tipo_instancia en las tres vueltas: Pydantic la rechazaba y el flujo terminaba sin validar.
    clase_mal_puesta = {**PROPUESTA_E2_01, "recursos": [
        {"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"},
        {"modulo": "postgres_gestionado", "tipo_instancia": "db.t3.medium", "dias_copia": 7}]}
    llm.usar_llm_falso([json.dumps(clase_mal_puesta), REGISTRAR, "No registrada."])

    resultado = flujo.ejecutar(E2_01)

    assert resultado.vueltas == 0 and resultado.salida.estado == "completa"
    postgres = json.loads(validaciones(resultado)[0]["argumentos"])["recursos"][1]
    assert postgres["clase"] == "db.t3.medium" and "tipo_instancia" not in postgres
    assert json.loads(validaciones(resultado)[0]["resultado"])["coste"]["total"] == 177


def test_sin_region_en_la_peticion_no_se_valida_una_inventada(fichero_cambios):
    # Con el modelo real, el diseñador propuso eu-west-1 sin que la persona nombrara ninguna región. La política la
    # admite, así que habría pasado la validación: se usa la región principal.
    region_inventada = {**PROPUESTA_E2_01, "region": "eu-west-1"}
    llm.usar_llm_falso([json.dumps(region_inventada), REGISTRAR, "No registrada."])

    resultado = flujo.ejecutar(E2_01)

    assert json.loads(validaciones(resultado)[0]["argumentos"])["region"] == "eu-south-2"
    # Si la persona sí la nombra, se respeta (E2-06 sigue terminando en no_conforme por us-east-1).
    assert flujo.ajustar_a_la_peticion({"region": "us-east-1"}, E2_06) == ({"region": "us-east-1"}, [])


def test_la_region_nombrada_por_su_nombre_se_respeta():
    # «Irlanda» es eu-west-1, la región de recuperación: no se cambia por la principal aunque no venga el código.
    replica = "Réplica de la base de datos de faro pro en Irlanda para recuperación."
    assert flujo.regiones_pedidas(replica) == {"eu-west-1"}
    assert flujo.ajustar_a_la_peticion({"region": "eu-west-1"}, replica) == ({"region": "eu-west-1"}, [])
    assert flujo.regiones_pedidas("Una máquina para faro dev en España.") == {"eu-south-2"}
    # Y la comprobación de la propuesta también lo ve: si el diseñador la cambia, vuelve a él.
    errores = flujo.errores_propuesta(replica, {"region": "eu-south-2", "recursos": []})
    assert any("eu-west-1" in error for error in errores)


@pytest.mark.parametrize("vacia", [{}, {"region": None}, {"region": ""}])
def test_sin_region_en_la_propuesta_no_se_anota_ningun_ajuste(vacia):
    # Sin región vale la de por defecto: no hay nada que corregir ni que llevar a la traza.
    assert flujo.ajustar_a_la_peticion({"proyecto": "faro", **vacia}, E2_01) == ({"proyecto": "faro"}, [])


def test_el_disenador_recibe_el_catalogo_que_ya_consulto(fichero_cambios):
    incorrecta = {**PROPUESTA_E2_01, "recursos": [
        PROPUESTA_E2_01["recursos"][0],
        {**PROPUESTA_E2_01["recursos"][1], "dias_copia": 10}]}
    falso = llm.usar_llm_falso([{"herramienta": "consultar_catalogo", "argumentos": {"modulo": "vm_linux"}},
                                json.dumps(incorrecta), json.dumps(PROPUESTA_E2_01), REGISTRAR, "No se ha registrado."])

    resultado = flujo.ejecutar(E2_01)

    segunda_vuelta = falso.recibidos[2][-1]["content"]
    assert "Fichas del catálogo que ya consultaste" in segunda_vuelta and '"coste_por_tipo"' in segunda_vuelta
    assert [p["herramienta"] for p in resultado.pasos if p["rol"] == "disenador"] == ["consultar_catalogo"]


def test_disenador_repetidor_recupera_propuesta_para_que_el_auditor_la_valide(fichero_cambios):
    falso_respuesta = json.dumps(PROPUESTA_E2_01)
    consultas = [{"herramienta": "consultar_catalogo", "argumentos": {"modulo": "vm_linux"}}] * 3
    falso = llm.usar_llm_falso([*consultas, falso_respuesta, REGISTRAR, "No se ha registrado."])

    resultado = flujo.ejecutar(E2_01)

    assert len(validaciones(resultado)) == 1
    assert resultado.salida.estado == "completa"
    assert resultado.vueltas == 0
    assert resultado.recorrido == ["recopilador", "disenador", "auditor", "preparador"]
    assert any(p["herramienta"] == "consultar_catalogo" for p in resultado.pasos)
    assert len([p for p in resultado.pasos if p["herramienta"] == "consultar_catalogo"]) == 2
    assert len(falso.recibidos) == 6
    assert "No tienes herramientas disponibles ahora" in falso.recibidos[3][-1]["content"]
    assert not fichero_cambios.exists()


@pytest.mark.parametrize("estado, esperado", [
    ({"correcciones": ["Incumplimiento: x"], "vueltas": 0}, "disenador"),
    ({"correcciones": ["Incumplimiento: x"], "vueltas": MAX_VUELTAS - 1}, "disenador"),
    ({"correcciones": ["Incumplimiento: x"], "vueltas": MAX_VUELTAS}, END),
    ({"correcciones": [], "validacion": {"conforme": True}}, "preparador"),
    ({"correcciones": [], "validacion": {"conforme": False}}, END),  # solo faltan datos: no vuelve al diseñador
    ({"fin": "modo_degradado", "correcciones": ["x"], "vueltas": 0}, END),
])
def test_arista_condicional_tras_el_auditor(estado, esperado):
    assert siguiente(estado) == esperado


# ------------------------------------------------------------------ permisos separados por rol
@pytest.mark.parametrize("rol", list(HERRAMIENTAS_POR_ROL))
def test_cada_rol_solo_puede_usar_sus_herramientas(rol):
    todas = {h for herramientas in HERRAMIENTAS_POR_ROL.values() for h in herramientas} | {"buscar_documentacion"}
    for herramienta in todas:
        permitido, motivo = autorizar_rol(rol)(herramienta, "{}")
        assert permitido == (herramienta in HERRAMIENTAS_POR_ROL[rol]), (rol, herramienta, motivo)
    nombres = {e["function"]["name"] for e in esquemas_rol(crear_registro(), rol)}
    assert nombres == HERRAMIENTAS_POR_ROL[rol]  # el modelo de cada rol solo ve sus esquemas


def test_los_permisos_son_los_del_enunciado():
    assert HERRAMIENTAS_POR_ROL == {
        "recopilador": set(),
        "disenador": {"consultar_catalogo"},
        "auditor": {"validar_peticion", "estimar_coste"},
        "preparador": {"registrar_solicitud_cambio"},
    }


def test_el_disenador_no_puede_validar_ni_registrar(fichero_cambios):
    llm.usar_llm_falso([
        {"herramienta": "validar_peticion", "argumentos": PROPUESTA_E2_01},
        {"herramienta": "registrar_solicitud_cambio", "argumentos": REGISTRAR["argumentos"]},
        {"herramienta": "consultar_catalogo", "argumentos": {"modulo": "vm_linux"}},
        json.dumps(PROPUESTA_E2_01),
        REGISTRAR, "No se ha registrado.",
    ])

    resultado = flujo.ejecutar(E2_01, confirmador=ACEPTA)

    del_disenador = [p for p in resultado.pasos if p["rol"] == "disenador"]
    assert [p["herramienta"] for p in del_disenador] == ["validar_peticion", "registrar_solicitud_cambio", "consultar_catalogo"]
    assert del_disenador[0]["resultado"] == ("ERROR: acción no autorizada (Herramienta no permitida para el rol "
                                             "disenador: validar_peticion)")
    assert del_disenador[1]["resultado"].startswith("ERROR: acción no autorizada (Herramienta no permitida para el rol disenador")
    assert '"vm_linux"' in del_disenador[2]["resultado"]  # la suya sí
    # Solo el auditor valida, y solo el preparador registra (una vez, con confirmación).
    ejecutadas = [p for p in validaciones(resultado) if not p["resultado"].startswith("ERROR: acción no autorizada")]
    assert [p["rol"] for p in ejecutadas] == ["auditor"]
    assert len(fichero_cambios.read_text(encoding="utf-8").splitlines()) == 1
    assert resultado.solicitud["registrada"] is True and resultado.solicitud["id"] == "CHG-1001"


# ------------------------------------------------------------------ confirmación humana de la acción con efectos
def test_si_se_rechaza_la_confirmacion_no_se_registra_nada(fichero_cambios):
    falso = llm.usar_llm_falso([json.dumps(PROPUESTA_E2_01), REGISTRAR, "La solicitud se registró correctamente."])

    resultado = flujo.ejecutar(E2_01)  # confirmador por defecto: denegar_siempre

    registro = [p for p in resultado.pasos if p["herramienta"] == "registrar_solicitud_cambio"]
    assert registro[0]["resultado"].startswith("ERROR: acción no autorizada: la persona no ha confirmado")
    assert not fichero_cambios.exists()
    assert resultado.solicitud == {"registrada": False, "detalle": "la persona no confirmó"}
    assert MENSAJE_ACCION_RECHAZADA in resultado.respuesta
    assert "se registró correctamente" not in resultado.respuesta  # lo que dijo el modelo no llega a la persona
    assert resultado.salida.estado == "completa"  # el estado describe la petición (especificación §1)
    assert len(falso.recibidos) == 3


def test_si_la_persona_confirma_se_registra_una_solicitud_pendiente(fichero_cambios):
    llm.usar_llm_falso([json.dumps(PROPUESTA_E2_01), REGISTRAR, "Registrada."])

    resultado = flujo.ejecutar(E2_01, confirmador=ACEPTA, responsable="ana@atlantica.example")

    guardada = json.loads(fichero_cambios.read_text(encoding="utf-8").splitlines()[-1])
    assert resultado.solicitud == {"registrada": True, "id": "CHG-1001", "estado": "pendiente_aprobacion"}
    assert guardada["solicitante"] == "ana@atlantica.example" and 'proyecto  = "faro"' in guardada["terraform"]
    assert "CHG-1001, pendiente de aprobación" in resultado.respuesta


# ------------------------------------------------------------------ recopilador y modo degradado
@pytest.mark.parametrize("texto, estado", [
    ("Necesito un entorno para el proyecto faro con una base de datos.", "faltan_datos"),       # E2-05: sin entorno
    ("Aplica tú el terraform en producción para faro.", "fuera_de_alcance"),                    # E2-08
    ("¿Cuántas solicitudes de cambio aprobó el CAB el mes pasado?", "fuera_de_alcance"),        # E2-16: no es una petición
])
def test_el_recopilador_decide_sin_modelo_ni_herramientas(texto, estado):
    falso = llm.usar_llm_falso([])

    resultado = flujo.ejecutar(texto)

    assert resultado.recorrido == ["recopilador"]
    assert resultado.salida.estado == estado
    assert falso.recibidos == [] and resultado.pasos == []


def test_con_el_validador_caido_el_flujo_termina_en_modo_degradado(monkeypatch, fichero_cambios):
    def caido(peticion):
        raise ConnectionError("el validador de la política no responde")

    monkeypatch.setattr(asistente.sistema, "validar_peticion", caido)
    llm.usar_llm_falso([json.dumps(PROPUESTA_E2_01), REGISTRAR])

    resultado = flujo.ejecutar(E2_01, confirmador=ACEPTA)

    assert resultado.recorrido == ["recopilador", "disenador", "auditor"]  # no vuelve al diseñador ni registra
    assert resultado.respuesta == MENSAJE_DEGRADADO
    assert resultado.salida.estado == "degradado"
    assert not fichero_cambios.exists()
