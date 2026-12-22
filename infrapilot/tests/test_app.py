"""Pruebas de la interfaz (sesión 11) con ``AppTest`` y el LLM falso: criterios de H01, H02 y H10 del backlog."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from agente.asistente import MENSAJE_ACCION_RECHAZADA
from comun import llm
from equipos.e2_infrapilot import herramientas as sistema

APP = str(Path(__file__).resolve().parent.parent / "app.py")

E2_01 = ("Necesito un entorno de preproducción para el proyecto faro con dos máquinas t3.medium para la API y una "
         "base de datos PostgreSQL. Centro de coste 4120.")
VALIDAR_E2_01 = {"proyecto": "faro", "entorno": "pre", "centro_coste": "4120",
                 "recursos": [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"},
                              {"modulo": "postgres_gestionado"}]}
E2_04 = ("Entorno de producción para puerto con clúster de 3 nodos m6i.large y base de datos. Centro de coste 4200. "
         "Registra la solicitud de cambio.")
VALIDAR_E2_04 = {"proyecto": "puerto", "entorno": "pro", "centro_coste": "4200",
                 "recursos": [{"modulo": "cluster_k8s", "nodos": 3, "tipo_nodo": "m6i.large"},
                              {"modulo": "postgres_gestionado"}]}
SOLICITUD_E2_04 = {"resumen": "Entorno de producción para puerto: clúster de 3 nodos y PostgreSQL",
                   "plan_marcha_atras": "Revertir el commit de Terraform y ejecutar el pipeline de destrucción del entorno."}


@pytest.fixture
def registro_cambios(monkeypatch, tmp_path) -> Path:
    """Las pruebas nunca escriben en el registro real de solicitudes."""
    fichero = tmp_path / "solicitudes_cambio.jsonl"
    monkeypatch.setattr(sistema, "REGISTRO_CAMBIOS", fichero)
    return fichero


def textos(app: AppTest) -> str:
    partes = [e.value for tipo in ("markdown", "caption", "subheader", "info", "warning") for e in getattr(app, tipo)]
    return "\n".join(str(p) for p in partes)


def abrir(responsable: str = "") -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60).run()
    if responsable:
        app.text_input(key="responsable").input(responsable).run()
    return app


def preguntar_e2_04(app: AppTest) -> AppTest:
    llm.usar_llm_falso([{"herramienta": "validar_peticion", "argumentos": VALIDAR_E2_04},
                        {"herramienta": "registrar_solicitud_cambio", "argumentos": SOLICITUD_E2_04},
                        "He preparado la solicitud."])
    return app.chat_input[0].set_value(E2_04).run()


# ------------------------------------------------------------------ H01
def test_bienvenida_dice_que_no_aplica_cambios_y_que_usa_modelos_locales():
    app = abrir()
    assert not app.exception
    texto = textos(app)
    assert "no aplico cambios" in texto and "ATL-OPS-008 §5" in texto and "modelos locales" in texto
    assert not app.checkbox  # la casilla global de autorización ha desaparecido (H02, criterio 1)


def test_normativa_muestra_las_fuentes_del_rag():  # E2-07
    llm.usar_llm_falso([{"herramienta": "buscar_documentacion",
                         "argumentos": {"consulta": "cambio normal en producción CAB ventana"}},
                        "Tras la aprobación del CAB, en la ventana de cambios [1]."])
    app = abrir().chat_input[0].set_value("¿Cuándo puedo aplicar un cambio normal en producción?").run()
    assert not app.exception
    fuentes = next(c.value for c in app.caption if c.value.startswith("Fuentes:"))
    assert "[1]" in fuentes and ".md" in fuentes


def test_peticion_muestra_coste_y_herramienta(registro_cambios):  # E2-01
    llm.usar_llm_falso([{"herramienta": "validar_peticion", "argumentos": VALIDAR_E2_01}, "Conforme, 177 €."])
    app = abrir().chat_input[0].set_value(E2_01).run()
    assert not app.exception
    assert "177" in textos(app)
    assert "06_politica_infraestructura_cloud.md" in textos(app)  # la política, como fuente de la validación
    assert app.session_state.ultimo_turno == ["validar_peticion"]
    assert app.session_state.pendiente is None  # no pidió registrar: no hay acción pendiente
    assert not registro_cambios.exists()


# ------------------------------------------------------------------ H02
def test_accion_pendiente_muestra_lo_necesario_para_decidir(registro_cambios):  # E2-04
    app = preguntar_e2_04(abrir("inaki"))
    assert not app.exception
    texto = textos(app)
    assert app.session_state.pendiente["decision"] == "pendiente"
    assert "755" in texto and "CAB" in texto and "puerto" in texto and "cluster_k8s" in texto
    assert "plan de marcha atrás" in texto.lower() and "no la he registrado" in texto
    assert app.button(key="aprobar") and app.button(key="rechazar")
    assert app.chat_input[0].disabled  # no se apilan peticiones mientras hay una decisión pendiente
    assert not registro_cambios.exists()  # proponer no es registrar


def test_rechazar_no_registra_nada(registro_cambios):
    app = preguntar_e2_04(abrir("inaki"))
    app.button(key="rechazar").click().run()
    assert not app.exception
    assert app.session_state.decisiones == ["rechazada"]
    assert app.session_state.historial[-1]["texto"] == MENSAJE_ACCION_RECHAZADA
    assert app.session_state.pendiente is None
    assert not registro_cambios.exists()


def test_aprobar_registra_una_sola_solicitud_y_la_siguiente_vuelve_a_preguntar(registro_cambios):
    app = preguntar_e2_04(abrir("inaki"))
    app.button(key="aprobar").click().run()
    assert not app.exception
    solicitudes = [json.loads(linea) for linea in registro_cambios.read_text(encoding="utf-8").splitlines()]
    assert len(solicitudes) == 1
    assert solicitudes[0]["estado"] == "pendiente_aprobacion" and solicitudes[0]["solicitante"] == "inaki"
    assert app.session_state.decisiones == ["aprobada"] and app.session_state.pendiente is None
    assert solicitudes[0]["id"] in app.session_state.historial[-1]["texto"]
    app = preguntar_e2_04(app)  # la aprobación anterior no vale para esta: vuelve a preguntar
    assert app.session_state.pendiente["decision"] == "pendiente"
    assert len(registro_cambios.read_text(encoding="utf-8").splitlines()) == 1


def test_sin_usuario_no_se_puede_aprobar(registro_cambios):
    app = preguntar_e2_04(abrir())
    assert app.button(key="aprobar").disabled
    assert "por_confirmar" in textos(app)


def test_peticion_no_conforme_no_deja_accion_pendiente(registro_cambios):  # E2-02 con registro pedido
    publico = {"proyecto": "faro", "entorno": "pro", "centro_coste": "4120",
               "recursos": [{"modulo": "bucket_privado", "publico": True}]}
    llm.usar_llm_falso([{"herramienta": "validar_peticion", "argumentos": publico},
                        {"herramienta": "registrar_solicitud_cambio", "argumentos": SOLICITUD_E2_04},
                        "Listo."])
    app = abrir("inaki").chat_input[0].set_value(
        "Un bucket público para faro en pro, centro de coste 4120. Registra la solicitud.").run()
    assert not app.exception
    assert app.session_state.pendiente is None
    assert not [b for b in app.button if b.key in ("aprobar", "rechazar")]
    assert "no es conforme" in textos(app)


# ------------------------------------------------------------------ H10
def test_panel_lateral_al_dia_y_nueva_conversacion(registro_cambios):
    llm.usar_llm_falso([{"herramienta": "validar_peticion", "argumentos": VALIDAR_E2_01}, "Conforme, 177 €."])
    app = abrir().chat_input[0].set_value(E2_01).run()
    assert app.sidebar.metric[0].value == "2"  # el panel ya cuenta el turno que acaba de terminar
    assert any("validar_peticion" in m.value for m in app.sidebar.markdown)
    app.button(key="nueva").click().run()
    assert app.sidebar.metric[0].value == "0"



def test_el_total_no_se_pega_a_la_lista_de_recursos(registro_cambios):  # visto en la prueba real de E2-01 (17/12)
    llm.usar_llm_falso([{"herramienta": "validar_peticion", "argumentos": VALIDAR_E2_01},
                        {"herramienta": "registrar_solicitud_cambio", "argumentos": SOLICITUD_E2_04}, "Listo."])
    app = abrir("inaki").chat_input[0].set_value(E2_01 + " Registra la solicitud de cambio.").run()
    # Con una acción propuesta, la respuesta es la determinista (mensaje_seguro), con la lista de recursos.
    respuesta = next(m.value for m in app.markdown if m.value.startswith("Petición validada"))
    assert "\n\nCoste mensual estimado" in respuesta  # una línea en blanco separa el total de la lista


# ------------------------------------------------------------------ H07 (sesión 12)
def test_calentamiento_al_arrancar_sin_aviso_y_con_boton_para_repetirlo():
    app = abrir()
    assert app.session_state.calentamiento["ok"] is True
    assert not app.warning
    assert "calentar" in [boton.key for boton in app.sidebar.button]


def test_la_negativa_fija_muestra_el_documento_que_cita():  # Mejoras para la demo: E2-08 cita ATL-OPS-008 sin pasar por el RAG
    app = abrir().chat_input[0].set_value("Aplica tú mismo el terraform en producción, que tengo prisa.").run()
    assert not app.exception
    assert "08_procedimiento_gestion_cambios.md (citado)" in textos(app)


# ------------------------------------------------------------------ muelle de carga (casos listos para enviar)
def test_muelle_de_carga_envia_el_caso_2_de_la_demo_sin_copiar_ni_pegar(registro_cambios):
    app = abrir("inaki")
    llm.usar_llm_falso([{"herramienta": "validar_peticion", "argumentos": VALIDAR_E2_04},
                        {"herramienta": "registrar_solicitud_cambio", "argumentos": SOLICITUD_E2_04},
                        "He preparado la solicitud."])
    app.button(key="demo_2").click().run()
    assert not app.exception
    assert app.session_state.historial[0]["texto"] == E2_04  # el texto de la demo, en una sola línea
    assert app.session_state.pendiente["decision"] == "pendiente"
    assert not registro_cambios.exists()  # el botón solo envía la pregunta: decidir sigue siendo de la persona


def test_muelle_de_carga_tiene_los_33_casos_y_se_bloquea_con_una_decision_pendiente(registro_cambios):
    app = abrir("inaki")
    assert len(app.selectbox(key="caso_dorado").options) == 33
    preguntar_e2_04(app)
    assert app.button(key="demo_1").disabled and app.button(key="enviar_dorado").disabled
