"""Sesión 1 - Ejercicio 1: clasificar casos de uso por paradigma."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

RUTA_CASOS = Path(__file__).resolve().parents[2] / "datos" / "atlantica" / "casos_uso.json"

PARADIGMAS = (
    "reglas_optimizacion",
    "ml_supervisado",
    "ml_no_supervisado",
    "deep_learning_vision",
    "ia_generativa",
    "agente",
)


def cargar_casos(ruta: Path = RUTA_CASOS) -> list[dict]:
    """Devuelve la lista de casos de uso del fichero JSON."""
    with Path(ruta).open(encoding="utf-8") as archivo:
        return json.load(archivo)


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "regresión",
            "justificacion": "El histórico de pedidos aporta ejemplos para estimar la demanda diaria.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con RAG",
            "justificacion": "Un LLM puede redactar la respuesta usando la reclamación y el historial del envío.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "visión artificial con OCR",
            "justificacion": "Las cámaras proporcionan imágenes y el sistema debe localizar y leer matrículas.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "optimización de rutas (VRP)",
            "justificacion": "Es un problema de optimización combinatoria con restricciones de paradas y horarios.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con RAG",
            "justificacion": "Un LLM con RAG puede buscar la política interna y citar la fuente relevante.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "detección de anomalías",
            "justificacion": "El análisis de patrones atípicos permite señalar transacciones sin etiquetas previas.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "clustering",
            "justificacion": "El clustering descubre grupos de clientes según sus patrones de envío no etiquetados.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "agente con herramientas y aprobación humana",
            "justificacion": "El agente coordina la generación y validación de Terraform y espera aprobación humana.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    casos = cargar_casos() if casos is None else casos
    problemas = []

    for caso in casos:
        id_caso = caso.get("id", "")
        clasificacion = ficha.get(id_caso)
        if not isinstance(clasificacion, dict):
            problemas.append(f"{id_caso}: falta la clasificación")
            continue

        paradigma = clasificacion.get("paradigma")
        if paradigma not in PARADIGMAS:
            problemas.append(f"{id_caso}: paradigma no válido ({paradigma})")

        tipo_modelo = clasificacion.get("tipo_modelo")
        if not isinstance(tipo_modelo, str) or not tipo_modelo.strip():
            problemas.append(f"{id_caso}: falta el tipo de modelo")

        justificacion = clasificacion.get("justificacion")
        if not isinstance(justificacion, str) or len(justificacion.strip()) < 20:
            problemas.append(f"{id_caso}: la justificación es demasiado corta")

    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    conteo = Counter(
        clasificacion.get("paradigma")
        for clasificacion in ficha.values()
        if isinstance(clasificacion, dict)
    )
    return {paradigma: conteo[paradigma] for paradigma in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    def celda(valor: object) -> str:
        texto = "" if valor is None else str(valor)
        return texto.replace("|", r"\|").replace("\r", " ").replace("\n", " ").strip()

    filas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]
    for caso in casos:
        id_caso = caso.get("id", "")
        clasificacion = ficha.get(id_caso, {})
        if not isinstance(clasificacion, dict):
            clasificacion = {}
        filas.append(
            "| "
            + " | ".join(
                celda(valor)
                for valor in (
                    id_caso,
                    caso.get("caso", ""),
                    clasificacion.get("paradigma", ""),
                    clasificacion.get("tipo_modelo", ""),
                    clasificacion.get("justificacion", ""),
                )
            )
            + " |"
        )
    return "\n".join(filas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))
