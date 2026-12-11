"""Índice RAG del equipo (versión de partida).

Parte del buscador semántico de referencia del curso. En las sesiones 6 y 7
lo sustituiréis por vuestra versión: búsqueda híbrida, ingesta incremental en
Chroma y la estrategia de troceado que mejor puntúe con
``evals/preguntas_recuperacion.jsonl``.
"""

from __future__ import annotations

import entorno  # noqa: F401  (configura sys.path)
from rag import busqueda


def buscar(consulta: str, k: int = 3) -> list[dict]:
    """Resultados como diccionarios (para la interfaz y la evaluación)."""
    return busqueda.buscar(consulta, k=k)


def contexto(consulta: str, k: int = 3) -> str:
    """Bloques numerados ``[n] documento › sección`` para el prompt."""
    resultados = busqueda.buscar(consulta, k=k)
    return "\n\n".join(
        f"[{i}] {resultado['referencia']}\n{resultado['texto']}"
        for i, resultado in enumerate(resultados, 1)
    )
