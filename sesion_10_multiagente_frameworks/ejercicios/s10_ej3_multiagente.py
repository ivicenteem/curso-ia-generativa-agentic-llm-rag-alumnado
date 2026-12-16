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
    fragmentos = buscar(estado["pregunta"])
    sistema = ("Eres el investigador. Extrae de los fragmentos SOLO los datos que sirven para responder a la pregunta, "
               "en una lista de viñetas. Cada dato termina con su fuente entre corchetes, copiada de la cabecera "
               "del fragmento del que sale (por ejemplo [08_procedimiento_gestion_cambios.md › 3. Ventanas de cambio]). "
               "No redactes la respuesta ni añadas nada que no esté en los fragmentos.")
    notas = llm.chat(f"Pregunta: {estado['pregunta']}\n\nFragmentos:\n{fragmentos}", sistema=sistema, temperatura=0)
    # Las fuentes no se dejan en manos del modelo (granite4:micro las omite): se copian de las cabeceras
    # «[n] documento › sección» que devuelve el buscador, para que redactor y revisor siempre las tengan.
    fuentes = re.findall(r"^\[\d+\] .+$", fragmentos, flags=re.MULTILINE)
    if fuentes:
        notas += "\n\nFuentes consultadas:\n" + "\n".join(fuentes)
    return {"notas": notas, "iteraciones": 0}


def nodo_redactor(estado: Estado) -> dict:
    """Redacta la respuesta a partir de las notas. Si hay una revisión anterior no aprobada, la incluye
    en el prompt como «Correcciones del revisor: …». Devuelve ``{"borrador": ...}``."""
    sistema = ("Eres el redactor. Responde a la pregunta en español, de forma breve y clara, usando SOLO las notas. "
               "Cita la fuente de cada dato. Si las notas no bastan, dilo en lugar de inventar.")
    prompt = f"Pregunta: {estado['pregunta']}\n\nNotas:\n{estado['notas']}"
    if estado.get("revision") and not estado.get("aprobado"):
        prompt += (f"\n\nBorrador anterior:\n{estado.get('borrador', '')}"
                   f"\n\nCorrecciones del revisor: {estado['revision']}\nReescribe la respuesta aplicando las correcciones.")
    return {"borrador": llm.chat(prompt, sistema=sistema, temperatura=0)}


def nodo_revisor(estado: Estado) -> dict:
    """Compara el borrador con las notas. El LLM debe responder «APROBADO» o una lista de correcciones.
    Devuelve ``{"revision": texto, "aprobado": texto empieza por APROBADO (sin distinguir mayúsculas),
    "iteraciones": iteraciones + 1}``."""
    sistema = ("Eres el revisor. Comprueba que el borrador responde a la pregunta, que cada dato está en las notas "
               "y que cita el documento de origen de cada dato. Sin el nombre del documento NO está aprobado. "
               "Si todo es correcto, responde exactamente «APROBADO». Si no, responde con una "
               "lista breve de correcciones concretas (qué falta, qué sobra o qué es incorrecto), sin reescribir el texto.")
    revision = llm.chat(f"Pregunta: {estado['pregunta']}\n\nNotas:\n{estado['notas']}\n\nBorrador:\n{estado['borrador']}",
                        sistema=sistema, temperatura=0)
    # Los modelos pequeños suelen adornar la palabra («**APROBADO**», «"APROBADO"»): se quita el adorno inicial
    aprobado = revision.strip().lstrip("*_#«\"' ").upper().startswith("APROBADO")
    return {"revision": revision, "aprobado": aprobado,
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
    grafo.add_conditional_edges("revisor", siguiente, {"redactor": "redactor", END: END})
    return grafo.compile()


def ejecutar(pregunta: str, buscar: Callable[[str], str]) -> Estado:
    return construir_grafo(buscar).invoke({"pregunta": pregunta})


if __name__ == "__main__":
    from comun.herramientas import buscar_documentacion

    final = ejecutar("¿Qué tiene que incluir una solicitud de cambio normal y cuándo se presenta?", buscar_documentacion)
    print("NOTAS:\n", final["notas"], "\n\nRESPUESTA:\n", final["borrador"])
    print(f"\nRevisiones: {final['iteraciones']} · aprobado: {final['aprobado']}")
