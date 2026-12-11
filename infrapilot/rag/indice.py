"""Índice RAG del equipo (versión de partida).

Parte del buscador semántico de referencia del curso. En las sesiones 6 y 7
lo sustituiréis por vuestra versión: búsqueda híbrida, ingesta incremental en
Chroma y la estrategia de troceado que mejor puntúe con
``evals/preguntas_recuperacion.jsonl``.
"""

from __future__ import annotations

import os
from pathlib import Path

import entorno  # noqa: F401  (configura sys.path)
from comun import llm
from comun.buscador import BuscadorSemantico
from comun.documentos import CARPETA_DOCUMENTOS, cargar_trozos
from rag import busqueda

CARPETA_FUENTES = Path(os.getenv("CARPETA_FUENTES", CARPETA_DOCUMENTOS))
_BUSCADORES_FALSOS: dict[Path, BuscadorSemantico] = {}


def _buscador_falso() -> BuscadorSemantico:
    if CARPETA_FUENTES not in _BUSCADORES_FALSOS:
        trozos = [
            trozo
            for trozo in cargar_trozos(CARPETA_FUENTES)
            if trozo.documento in busqueda.FUENTES
        ]
        _BUSCADORES_FALSOS[CARPETA_FUENTES] = BuscadorSemantico(trozos)
    return _BUSCADORES_FALSOS[CARPETA_FUENTES]


def buscar(consulta: str, k: int = 3) -> list[dict]:
    """Resultados como diccionarios (para la interfaz y la evaluación)."""
    if not llm.es_falso():
        return busqueda.buscar(consulta, k=k)

    return [
        {
            "fuente": trozo.documento,
            "seccion": trozo.seccion,
            "referencia": trozo.referencia,
            "puntuacion": puntuacion,
            "texto": trozo.texto,
        }
        for trozo, puntuacion in _buscador_falso().buscar(consulta, k=k)
    ]


def contexto(consulta: str, k: int = 3) -> str:
    """Bloques numerados ``[n] documento › sección`` para el prompt."""
    resultados = buscar(consulta, k=k)
    return "\n\n".join(
        f"[{i}] {resultado['referencia']}\n{resultado['texto']}"
        for i, resultado in enumerate(resultados, 1)
    )
