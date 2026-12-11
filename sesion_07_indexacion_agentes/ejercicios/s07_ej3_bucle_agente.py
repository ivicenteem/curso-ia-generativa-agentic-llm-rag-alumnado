"""Sesión 7 - Ejercicio 3: tu primer bucle de agente, sin frameworks.

Un agente es un bucle: el modelo decide si llama a una herramienta; si lo hace,
el programa la ejecuta y le devuelve el resultado; el bucle sigue hasta que el
modelo responde sin pedir herramientas o se alcanza el máximo de pasos.

    python sesion_07_indexacion_agentes/ejercicios/s07_ej3_bucle_agente.py
"""

from __future__ import annotations

import ast
import json
import operator
import sys
from datetime import date
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

_OPERADORES = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
               ast.Pow: operator.pow, ast.USub: operator.neg, ast.Mod: operator.mod}


def _comprobar_potencia(base: float, exponente: float) -> None:
    """Rechaza potencias que bloquearían el programa (``9**9**9``) o que no dan un número real."""
    if abs(exponente) > 1000 or abs(base) > 1e100:
        raise ValueError("Potencia demasiado grande")
    if base < 0 and exponente != int(exponente):
        raise ValueError("La potencia no tiene resultado real")


def calcular(expresion: str) -> float:
    """Evalúa una expresión aritmética de forma SEGURA (sin ``eval``): solo números, + - * / ** %,
    signo negativo y paréntesis. Lanza ``ValueError`` con cualquier otra cosa."""
    def evaluar(nodo: ast.AST) -> float:
        if isinstance(nodo, ast.Expression):
            return evaluar(nodo.body)
        if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):  # type(): bool no es un número válido
            return nodo.value
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPERADORES:
            izquierda, derecha = evaluar(nodo.left), evaluar(nodo.right)
            if isinstance(nodo.op, ast.Pow):
                _comprobar_potencia(izquierda, derecha)
            return _OPERADORES[type(nodo.op)](izquierda, derecha)
        if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
            return -evaluar(nodo.operand)
        raise ValueError(f"Expresión no permitida: {expresion}")

    try:
        return evaluar(ast.parse(expresion.strip().replace(",", "."), mode="eval"))  # coma decimal española
    except SyntaxError as error:
        raise ValueError(f"Expresión no válida: {expresion}") from error


def esquema(nombre: str, descripcion: str, propiedades: dict[str, dict], requeridas: list[str]) -> dict:
    """Definición de herramienta en el formato de la API de OpenAI:
    ``{"type": "function", "function": {"name", "description", "parameters": {"type": "object",
    "properties", "required"}}}``."""
    return {
        "type": "function",
        "function": {
            "name": nombre,
            "description": descripcion,
            "parameters": {"type": "object", "properties": propiedades, "required": requeridas},
        },
    }


def ejecutar_herramienta(nombre: str, argumentos_json: str, registro: dict[str, Callable[..., Any]]) -> str:
    """Ejecuta la herramienta y devuelve su resultado como texto (``json.dumps`` si no es str).

    Nunca lanza excepciones: si la herramienta no existe, los argumentos no son JSON o la función
    falla, devuelve un texto que empieza por ``ERROR:`` para que el modelo pueda reaccionar.
    """
    if nombre not in registro:
        return f"ERROR: la herramienta {nombre!r} no existe. Disponibles: {', '.join(registro)}"
    try:
        resultado = registro[nombre](**json.loads(argumentos_json or "{}"))
        return resultado if isinstance(resultado, str) else json.dumps(resultado, ensure_ascii=False)
    except Exception as error:  # cualquier fallo vuelve al modelo como texto
        return f"ERROR: {type(error).__name__}: {error}"


def bucle(objetivo: str, registro: dict[str, Callable[..., Any]], herramientas: list[dict],
          sistema: str | None = None, max_pasos: int = 5) -> dict:
    """Ejecuta el bucle del agente.

    En cada paso llama a ``llm.chat_completo(mensajes, herramientas=herramientas, temperatura=0)``.
    Si el mensaje trae ``tool_calls``: añade el mensaje del asistente (``mensaje.model_dump(exclude_none=True)``),
    ejecuta cada llamada y añade ``{"role": "tool", "tool_call_id": id, "content": resultado}``, y registra
    ``{"herramienta", "argumentos", "resultado"}`` en ``pasos``. Si no trae, termina con su contenido.

    Devuelve ``{"respuesta": texto, "pasos": [...], "terminado": bool}``. Si se agotan los pasos,
    ``terminado`` es False y la respuesta es «No he podido completar la tarea en el número máximo de pasos».
    """
    mensajes = llm.como_mensajes(objetivo, sistema)
    pasos: list[dict] = []
    for _ in range(max_pasos):
        mensaje = llm.chat_completo(mensajes, herramientas=herramientas, temperatura=0).choices[0].message
        if not mensaje.tool_calls:
            return {"respuesta": (mensaje.content or "").strip(), "pasos": pasos, "terminado": True}
        mensajes.append(mensaje.model_dump(exclude_none=True))
        for llamada in mensaje.tool_calls:
            nombre, argumentos = llamada.function.name, llamada.function.arguments
            resultado = ejecutar_herramienta(nombre, argumentos, registro)
            mensajes.append({"role": "tool", "tool_call_id": llamada.id, "content": resultado})
            pasos.append({"herramienta": nombre, "argumentos": argumentos, "resultado": resultado})
    return {"respuesta": "No he podido completar la tarea en el número máximo de pasos",
            "pasos": pasos, "terminado": False}


# ------------------------------------------------------------------ herramientas de ejemplo
def buscar_documentacion(consulta: str) -> str:
    """Busca en la documentación de Atlántica y devuelve los 3 fragmentos más relevantes."""
    from comun.buscador import BuscadorSemantico, contexto_numerado

    global _BUSCADOR
    if "_BUSCADOR" not in globals():
        _BUSCADOR = BuscadorSemantico.de_documentos()
    return contexto_numerado(_BUSCADOR.buscar(consulta, 3))


REGISTRO = {"buscar_documentacion": buscar_documentacion, "calcular": calcular,
            "fecha_de_hoy": lambda: date.today().isoformat()}


def herramientas_de_ejemplo() -> list[dict]:
    """Esquemas de las tres herramientas de ejemplo (usan tu función ``esquema``)."""
    return [
        esquema("buscar_documentacion", "Busca en la documentación interna de Atlántica Logística (políticas, guías, procedimientos).",
                {"consulta": {"type": "string", "description": "Qué buscar"}}, ["consulta"]),
        esquema("calcular", "Calcula una expresión aritmética. Úsala siempre para hacer cuentas.",
                {"expresion": {"type": "string", "description": "Por ejemplo: (2 * 36 + 70) * 1.1"}}, ["expresion"]),
        esquema("fecha_de_hoy", "Devuelve la fecha de hoy en formato AAAA-MM-DD.", {}, []),
    ]


SISTEMA = ("Eres un asistente de Atlántica Logística. Usa buscar_documentacion para cualquier dato de la empresa "
           "y calcular para cualquier operación aritmética. Responde en español citando el documento.")


if __name__ == "__main__":
    for objetivo in ["¿Cuántos días de vacaciones tengo y cuántos me quedan si ya he gastado 9?",
                     "¿Cuánto cuestan al mes dos máquinas m6i.large y una base de datos db.t3.medium según el catálogo?"]:
        resultado = bucle(objetivo, REGISTRO, herramientas_de_ejemplo(), sistema=SISTEMA, max_pasos=6)
        print(f"\n### {objetivo}")
        for paso in resultado["pasos"]:
            print(f"  → {paso['herramienta']}({paso['argumentos']}) = {paso['resultado'][:80]!r}")
        print(resultado["respuesta"])
