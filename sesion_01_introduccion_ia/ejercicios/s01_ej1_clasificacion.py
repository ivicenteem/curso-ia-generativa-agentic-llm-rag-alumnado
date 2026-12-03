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
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "regresión / series temporales",
            "justificacion": "Hay tres años de histórico con el valor a predecir (camiones por día): es un problema de regresión con datos etiquetados.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con RAG sobre el historial del envío",
            "justificacion": "Hay que redactar texto nuevo y adaptado a cada reclamación; un LLM lo hace bien si se le da el historial real del envío como contexto.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "red convolucional con OCR de matrículas (ANPR)",
            "justificacion": "La entrada son imágenes de cámara; detectar y leer la matrícula es visión por computador, resuelta con redes profundas.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "optimización de rutas (VRP con ventanas horarias)",
            "justificacion": "Es un problema combinatorio con solución óptima calculable y restricciones exactas; no hace falta aprender de datos.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "LLM con RAG sobre la política interna",
            "justificacion": "Responde preguntas en lenguaje natural citando la fuente; RAG evita inventar y permite citar el documento de la política.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "detección de anomalías (isolation forest)",
            "justificacion": "Casi no hay fraudes etiquetados; se modela el uso normal de cada tarjeta y se marcan las transacciones que se salen del patrón.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "clustering (k-means)",
            "justificacion": "No hay grupos definidos de antemano: se buscan segmentos de clientes a partir de su patrón de envíos.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "agente LLM con herramientas y aprobación humana",
            "justificacion": "Encadena varios pasos (entender, generar, validar, registrar) llamando a herramientas, y deja la aprobación final a una persona.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    if casos is None:
        casos = cargar_casos()
    problemas = []
    for caso in casos:
        id_caso = caso["id"]
        clasif = ficha.get(id_caso)
        if clasif is None:
            problemas.append(f"{id_caso}: falta la clasificación")
            continue
        paradigma = clasif.get("paradigma")
        if paradigma not in PARADIGMAS:
            problemas.append(f"{id_caso}: paradigma no válido ({paradigma})")
        if not clasif.get("tipo_modelo", "").strip():
            problemas.append(f"{id_caso}: falta el tipo de modelo")
        if len(clasif.get("justificacion", "").strip()) < 20:
            problemas.append(f"{id_caso}: la justificación es demasiado corta")
    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    cuenta = Counter(clasif["paradigma"] for clasif in ficha.values())
    return {p: cuenta[p] for p in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    lineas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]
    for caso in casos:
        clasif = ficha.get(caso["id"], {})
        lineas.append(
            f"| {caso['id']} | {caso['caso']} | {clasif.get('paradigma', '')} "
            f"| {clasif.get('tipo_modelo', '')} | {clasif.get('justificacion', '')} |"
        )
    return "\n".join(lineas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))
