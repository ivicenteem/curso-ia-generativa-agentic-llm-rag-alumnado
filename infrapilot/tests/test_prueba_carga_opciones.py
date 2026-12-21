"""Opciones de la prueba de carga para vLLM (sesión 14), sin servidor."""
from evals.prueba_carga import opciones


def test_por_defecto_manda_las_herramientas_y_deja_razonar():
    assert opciones([{"type": "function"}], False) == {"tools": [{"type": "function"}]}


def test_sin_herramientas_y_sin_razonar_en_vllm():
    assert opciones([], True) == {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}
