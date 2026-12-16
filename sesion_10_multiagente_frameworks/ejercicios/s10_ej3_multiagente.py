"""Sesión 10 - Ejercicio 3: flujo multiagente con LangGraph (investigador, redactor y revisor).

    investigador ──► redactor ──► revisor ──┬─► FIN (aprobado o máximo de revisiones)
                        ▲                   │
                        └───── correcciones ┘

    python sesion_10_multiagente_frameworks/ejercicios/s10_ej3_multiagente.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Callable, TypedDict

from langgraph.graph import END, START, StateGraph

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

MAX_REVISIONES = 2

SISTEMA_INVESTIGADOR = (
    "Eres el investigador. Extrae de los fragmentos los datos que responden a la pregunta, en una lista y sin repetirlos. "
    "Tras cada dato pon entre corchetes el nombre del fichero del que sale. "
    "Ejemplo: «- El soporte atiende de 8:00 a 18:00 [manual_soporte.md]». "
    "No añadas nada que no esté en los fragmentos; si falta algo, dilo.")
SISTEMA_REDACTOR = (
    "Eres el redactor. Responde a la pregunta en castellano, claro y breve, usando solo las notas. "
    "Termina siempre con una línea «Fuente: » y los nombres de los ficheros que aparecen entre corchetes en las notas. "
    "Si recibes correcciones del revisor, devuelve el borrador corregido, sin comentarlas.")
SISTEMA_REVISOR = (
    "Eres el revisor. Compara el borrador con las notas, dato a dato: todo lo que afirma tiene que estar en ellas, no puede "
    "faltar ningún dato que pida la pregunta y debe nombrar el fichero de origen. Si es correcto, responde solo APROBADO. "
    "Si no, responde solo con la lista de correcciones concretas.")


class Estado(TypedDict, total=False):
    pregunta: str
    notas: str
    borrador: str
    revision: str
    aprobado: bool
    iteraciones: int


def nodo_investigador(estado: Estado, buscar: Callable[[str], str]) -> dict:
    """Busca con ``buscar(pregunta)`` y pide al LLM unas notas con los datos relevantes y su fuente.
    Devuelve ``{"notas": ..., "iteraciones": 0}``."""
    # «[1] fichero.md › sección» pasa a «[fichero.md] sección»: si ve el número, el modelo cita «[1]» y no el fichero.
    fragmentos = re.sub(r"^\[\d+\] (\S+\.md) › ", r"[\1] ", buscar(estado["pregunta"]), flags=re.MULTILINE)
    notas = llm.chat(f"Pregunta: {estado['pregunta']}\n\nFragmentos:\n{fragmentos}",
                     sistema=SISTEMA_INVESTIGADOR, temperatura=0)
    return {"notas": notas, "iteraciones": 0}


def nodo_redactor(estado: Estado) -> dict:
    """Redacta la respuesta a partir de las notas. Si hay una revisión anterior no aprobada, la incluye
    en el prompt como «Correcciones del revisor: …». Devuelve ``{"borrador": ...}``."""
    prompt = f"Pregunta: {estado['pregunta']}\n\nNotas:\n{estado['notas']}"
    if estado.get("revision") and not estado.get("aprobado"):
        prompt += f"\n\nBorrador anterior:\n{estado['borrador']}\n\nCorrecciones del revisor: {estado['revision']}"
    return {"borrador": llm.chat(prompt, sistema=SISTEMA_REDACTOR, temperatura=0)}


def nodo_revisor(estado: Estado) -> dict:
    """Compara el borrador con las notas. El LLM debe responder «APROBADO» o una lista de correcciones.
    Devuelve ``{"revision": texto, "aprobado": texto empieza por APROBADO (sin distinguir mayúsculas),
    "iteraciones": iteraciones + 1}``."""
    revision = llm.chat(f"Pregunta: {estado['pregunta']}\n\nNotas:\n{estado['notas']}\n\nBorrador:\n{estado['borrador']}",
                        sistema=SISTEMA_REVISOR, temperatura=0)
    return {"revision": revision, "aprobado": revision.strip().upper().startswith("APROBADO"),
            "iteraciones": estado.get("iteraciones", 0) + 1}


def siguiente(estado: Estado) -> str:
    """Arista condicional tras el revisor: ``END`` si está aprobado o si ``iteraciones >= MAX_REVISIONES``;
    si no, ``"redactor"``."""
    if estado.get("aprobado") or estado.get("iteraciones", 0) >= MAX_REVISIONES:
        return END
    return "redactor"


def construir_grafo(buscar: Callable[[str], str]):
    """Grafo: START → investigador → redactor → revisor → (siguiente). Devuelve el grafo compilado."""
    grafo = StateGraph(Estado)
    grafo.add_node("investigador", lambda estado: nodo_investigador(estado, buscar))
    grafo.add_node("redactor", nodo_redactor)
    grafo.add_node("revisor", nodo_revisor)
    grafo.add_edge(START, "investigador")
    grafo.add_edge("investigador", "redactor")
    grafo.add_edge("redactor", "revisor")
    grafo.add_conditional_edges("revisor", siguiente, ["redactor", END])
    return grafo.compile()


def ejecutar(pregunta: str, buscar: Callable[[str], str]) -> Estado:
    return construir_grafo(buscar).invoke({"pregunta": pregunta})


if __name__ == "__main__":
    from comun.herramientas import buscar_documentacion

    final = ejecutar("¿Qué tiene que incluir una solicitud de cambio normal y cuándo se presenta?", buscar_documentacion)
    print("NOTAS:\n", final["notas"], "\n\nRESPUESTA:\n", final["borrador"])
    print(f"\nRevisiones: {final['iteraciones']} · aprobado: {final['aprobado']}")
