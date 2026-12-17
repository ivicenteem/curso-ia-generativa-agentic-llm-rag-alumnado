"""Pruebas del calentamiento de los modelos al arrancar la app (H07), sin servidor."""
import json
import urllib.error

import pytest

from agente import calentamiento
from comun import llm


@pytest.fixture
def servidor_real(monkeypatch):
    """Simula que no estamos con el LLM falso, pero sin tocar ningún servidor."""
    monkeypatch.setattr(calentamiento.llm, "es_falso", lambda: False)
    monkeypatch.setattr(calentamiento, "procesar_prompt_del_agente", lambda: None)


def leer_traza(carpeta):
    return [json.loads(linea) for linea in (carpeta / "prueba.jsonl").read_text(encoding="utf-8").splitlines()]


def test_con_el_llm_falso_no_llama_a_nada_ni_escribe_traza(tmp_path):
    assert llm.es_falso()
    resultado = calentamiento.calentar("prueba", tmp_path)
    assert resultado["ok"] and resultado["via"] == "llm_falso"
    assert not (tmp_path / "prueba.jsonl").exists()


def test_con_ollama_carga_los_dos_modelos_y_deja_la_duracion_en_la_traza(servidor_real, monkeypatch, tmp_path):
    llamadas = []
    monkeypatch.setattr(calentamiento, "_post", lambda ruta, cuerpo, segundos: llamadas.append((ruta, cuerpo)))
    resultado = calentamiento.calentar("prueba", tmp_path)
    assert resultado["ok"] and resultado["via"] == "ollama"
    assert [ruta for ruta, _ in llamadas] == ["/api/generate", "/api/embed"]
    assert llamadas[0][1]["model"] == llm.MODELO_CHAT and llamadas[1][1]["model"] == llm.MODELO_EMBEDDINGS
    assert all(cuerpo["keep_alive"] == calentamiento.MANTENER_CARGADO for _, cuerpo in llamadas)
    paso = leer_traza(tmp_path)[-1]
    assert paso["tipo"] == "calentamiento" and paso["ok"] is True and isinstance(paso["segundos"], float)


def test_sin_api_nativa_usa_la_compatible_con_openai(servidor_real, monkeypatch, tmp_path):
    def sin_nativa(*_):
        raise urllib.error.HTTPError("http://x/api/generate", 404, "Not Found", {}, None)

    usados = []
    monkeypatch.setattr(calentamiento, "_post", sin_nativa)
    monkeypatch.setattr(calentamiento.llm, "chat", lambda *a, **k: usados.append("chat") or "listo")
    monkeypatch.setattr(calentamiento.llm, "embeddings", lambda *a, **k: usados.append("embeddings") or [[0.0]])
    resultado = calentamiento.calentar("prueba", tmp_path)
    assert resultado["ok"] and resultado["via"] == "openai"
    assert usados == ["chat", "embeddings"]


def test_si_el_servidor_no_responde_no_lanza_y_lo_anota(servidor_real, monkeypatch, tmp_path):
    def caido(*_):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(calentamiento, "_post", caido)
    resultado = calentamiento.calentar("prueba", tmp_path)
    assert resultado["ok"] is False and "Connection refused" in resultado["error"]
    assert leer_traza(tmp_path)[-1]["ok"] is False


def test_url_nativa_quita_v1(monkeypatch):
    monkeypatch.setattr(calentamiento.llm, "URL_BASE", "http://ia-network:11434/v1/")
    assert calentamiento.url_nativa() == "http://ia-network:11434"


def test_procesa_el_mismo_prompt_y_las_mismas_herramientas_que_el_agente(monkeypatch):
    from agente.asistente import SISTEMA, crear_registro

    recibido = {}
    monkeypatch.setattr(calentamiento.llm, "chat_completo", lambda entrada, **opciones: recibido.update(opciones))
    calentamiento.procesar_prompt_del_agente()
    assert recibido["sistema"] == SISTEMA
    assert recibido["herramientas"] == crear_registro().esquemas()
    assert recibido["max_tokens"] == 1


def test_la_traza_separa_la_carga_del_prompt(servidor_real, monkeypatch, tmp_path):
    monkeypatch.setattr(calentamiento, "_post", lambda *_: None)
    calentamiento.calentar("prueba", tmp_path)
    paso = leer_traza(tmp_path)[-1]
    assert {"segundos", "segundos_carga", "segundos_prompt"} <= set(paso)
