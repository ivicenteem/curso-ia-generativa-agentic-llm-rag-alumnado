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
    with ruta.open("r", encoding="utf-8") as fichero:
        return json.load(fichero)


def clasificacion_manual() -> dict[str, dict]:
    """Tu clasificación de los 8 casos de ``casos_uso.json``.

    Devuelve un diccionario ``{id_caso: {"paradigma", "tipo_modelo", "justificacion"}}``.
    ``paradigma`` debe ser uno de ``PARADIGMAS``.
    """
    return {
        "C1": {
            "paradigma": "ml_supervisado",
            "tipo_modelo": "Regresión",
            "justificacion": "Se estima una cantidad a partir de pedidos históricos con valores conocidos.",
        },
        "C2": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "Modelo de lenguaje generativo",
            "justificacion": "Debe generar una respuesta textual personalizada a partir de la reclamación.",
        },
        "C3": {
            "paradigma": "deep_learning_vision",
            "tipo_modelo": "OCR con visión profunda",
            "justificacion": "Las cámaras proporcionan imágenes de las matrículas que deben interpretarse.",
        },
        "C4": {
            "paradigma": "reglas_optimizacion",
            "tipo_modelo": "Optimización con restricciones",
            "justificacion": "Busca la mejor ruta respetando cuarenta paradas y ventanas horarias.",
        },
        "C5": {
            "paradigma": "ia_generativa",
            "tipo_modelo": "RAG con modelo de lenguaje",
            "justificacion": "Responde con información recuperada de una política interna y cita sus fuentes.",
        },
        "C6": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Detección de anomalías",
            "justificacion": "Identifica patrones de combustible poco habituales sin etiquetas de fraude conocidas.",
        },
        "C7": {
            "paradigma": "ml_no_supervisado",
            "tipo_modelo": "Clustering",
            "justificacion": "Agrupa clientes según patrones de envíos sin categorías previas.",
        },
        "C8": {
            "paradigma": "agente",
            "tipo_modelo": "Agente con herramientas",
            "justificacion": "Recibe una petición y ejecuta generación, validación y apertura de una solicitud.",
        },
    }


def validar_ficha(ficha: dict[str, dict], casos: list[dict] | None = None) -> list[str]:
    """Devuelve la lista de problemas de la ficha (vacía si es correcta).

    Comprueba que están todos los casos, que el paradigma es válido, que hay tipo
    de modelo y que la justificación tiene al menos 20 caracteres.
    """
    if casos is None:
        casos = cargar_casos()

    problemas: list[str] = []
    ids = [caso["id"] for caso in casos]

    for id_caso in ids:
        if id_caso not in ficha:
            problemas.append(f"{id_caso}: falta la clasificación.")
            continue

        datos = ficha[id_caso]
        if datos.get("paradigma") not in PARADIGMAS:
            problemas.append(f"{id_caso}: paradigma no válido.")
        if not datos.get("tipo_modelo"):
            problemas.append(f"{id_caso}: falta el tipo de modelo.")
        justificacion = datos.get("justificacion", "")
        if len(justificacion) < 20:
            problemas.append(f"{id_caso}: justificación demasiado corta.")

    return problemas


def resumen_por_paradigma(ficha: dict[str, dict]) -> dict[str, int]:
    """Cuenta cuántos casos hay de cada paradigma, en el orden de ``PARADIGMAS``."""
    conteo = Counter(datos["paradigma"] for datos in ficha.values())
    return {paradigma: conteo[paradigma] for paradigma in PARADIGMAS}


def a_markdown(ficha: dict[str, dict], casos: list[dict]) -> str:
    """Devuelve la ficha como tabla Markdown: | Caso | Descripción | Paradigma | Tipo de modelo | Justificación |"""
    filas = [
        "| Caso | Descripción | Paradigma | Tipo de modelo | Justificación |",
        "| --- | --- | --- | --- | --- |",
    ]
    for caso in casos:
        id_caso = caso["id"]
        datos = ficha[id_caso]
        filas.append(
            f"| {id_caso} | {caso['caso']} | {datos['paradigma']} | "
            f"{datos['tipo_modelo']} | {datos['justificacion']} |"
        )
    return "\n".join(filas)


if __name__ == "__main__":
    casos = cargar_casos()
    ficha = clasificacion_manual()
    problemas = validar_ficha(ficha, casos)
    print("\n".join(problemas) if problemas else "Ficha completa y válida.\n")
    print(a_markdown(ficha, casos))
    print("\nResumen:", resumen_por_paradigma(ficha))
