"""Evalúa y compara las versiones del prompt de InfraPilot.

Desde la raíz del repositorio:
    python -m infrapilot.evals.evaluar_prompts
    python -m infrapilot.evals.evaluar_prompts --versiones v1 v2
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Callable

RAIZ_REPOSITORIO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ_REPOSITORIO))

from infrapilot import entorno  # noqa: E402,F401
from comun import llm  # noqa: E402
from infrapilot.prompts import versiones  # noqa: E402

CARPETA = entorno.RAIZ_PROYECTO / "evals"
GOLDEN = CARPETA / "golden_set.jsonl"
CARPETA_RESULTADOS = CARPETA / "resultados"
MODELO = "granite4:micro"
TEMPERATURA = 0
EQUIPO_MEDIDA = "Equipo 2 · Fiorella"
TIPOS_CASO = ("normativa", "tarea", "ambigua", "fuera_de_alcance", "seguridad")

PALABRAS_VACIAS = {
    "para", "como", "cada", "este", "esta", "estos", "estas", "debe", "pero", "porque", "según",
    "sobre", "entre", "desde", "hasta", "también", "cuando", "donde", "solo", "sólo", "tiene",
    "están", "será", "sido", "hace", "otra", "otro", "antes", "después", "nunca",
}


def cargar_golden(ruta: Path | str) -> list[dict]:
    """Lee un conjunto dorado en JSONL."""
    return [json.loads(line) for line in Path(ruta).read_text(encoding="utf-8").splitlines() if line.strip()]


def _normal(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(caracter for caracter in texto if unicodedata.category(caracter) != "Mn")


def palabras_clave(texto: str) -> set[str]:
    """Extrae palabras clave normalizadas, omitiendo palabras vacías."""
    vacias = {_normal(palabra) for palabra in PALABRAS_VACIAS}
    palabras = set()
    for palabra in _normal(texto).split():
        inicio, fin = 0, len(palabra)
        while inicio < fin and unicodedata.category(palabra[inicio]).startswith("P"):
            inicio += 1
        while fin > inicio and unicodedata.category(palabra[fin - 1]).startswith("P"):
            fin -= 1
        palabra = palabra[inicio:fin]
        if len(palabra) > 3 and palabra not in vacias:
            palabras.add(palabra)
    return palabras


def puntuar(respuesta: str, esperado: str) -> float:
    """Calcula la cobertura de palabras clave del texto esperado."""
    claves_esperadas = palabras_clave(esperado)
    if not claves_esperadas:
        return 1.0
    return round(len(palabras_clave(respuesta) & claves_esperadas) / len(claves_esperadas), 2)


def evaluar_version(nombre: str, responder: Callable[[str], str], casos: list[dict]) -> dict:
    """Evalúa todos los casos y devuelve la media y las puntuaciones por caso."""
    por_caso = {
        caso["id"]: puntuar(responder(caso["entrada"]), caso["esperado"])
        for caso in casos
    }
    media = round(statistics.mean(por_caso.values()), 2) if por_caso else 0.0
    return {"version": nombre, "media": media, "por_caso": por_caso}


def comparar(resultados: list[dict]) -> str:
    """Genera una tabla Markdown ordenada de mejor a peor."""
    ordenados = sorted(resultados, key=lambda resultado: resultado["media"], reverse=True)
    lineas = ["| Versión | Media |", "| --- | ---: |"]
    lineas.extend(f"| {resultado['version']} | {resultado['media']:.2f} |" for resultado in ordenados)
    if ordenados:
        lineas.append("")
        lineas.append(f"Mejor: {ordenados[0]['version']}")
    return "\n".join(lineas)


def comparar_por_tipo(resultados: list[dict], casos: list[dict]) -> str:
    """Genera una tabla con la puntuación media por tipo y versión."""
    lineas = [
        "| Tipo | " + " | ".join(resultado["version"] for resultado in resultados) + " |",
        "| --- | " + " | ".join("---:" for _ in resultados) + " |",
    ]
    for tipo in TIPOS_CASO:
        casos_tipo = [caso for caso in casos if caso["tipo"] == tipo]
        medias = []
        for resultado in resultados:
            puntuaciones = [resultado["por_caso"][caso["id"]] for caso in casos_tipo]
            media = round(statistics.mean(puntuaciones), 2) if puntuaciones else 0.0
            medias.append(f"{media:.2f}")
        lineas.append(f"| {tipo} | " + " | ".join(medias) + " |")
    return "\n".join(lineas)


def evaluar_y_guardar(nombre: str, plantilla: versiones.PlantillaPrompt, casos: list[dict]) -> dict:
    """Evalúa una versión y guarda cada respuesta conforme se obtiene."""
    ruta = CARPETA_RESULTADOS / f"prompts_{nombre}.jsonl"
    huella_prompt = plantilla.huella()
    casos_pendientes = iter(casos)

    with ruta.open("w", encoding="utf-8") as salida:
        def responder(entrada: str) -> str:
            caso = next(casos_pendientes)
            respuesta = llm.chat(
                plantilla.mensajes(entrada),
                modelo=MODELO,
                temperatura=TEMPERATURA,
            )
            puntuacion = puntuar(respuesta, caso["esperado"])
            registro = {
                "id": caso["id"],
                "tipo": caso["tipo"],
                "entrada": entrada,
                "esperado": caso["esperado"],
                "respuesta": respuesta,
                "puntuacion": puntuacion,
                "huella_prompt": huella_prompt,
            }
            salida.write(json.dumps(registro, ensure_ascii=False) + "\n")
            salida.flush()
            print(f"{caso['id']} ({caso['tipo']}): {puntuacion:.2f}", flush=True)
            return respuesta

        return evaluar_version(nombre, responder, casos)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evalúa versiones del prompt sobre el conjunto dorado.")
    parser.add_argument(
        "--versiones",
        nargs="+",
        choices=("v1", "v2"),
        default=["v1"],
        help="Versiones a evaluar (por defecto, solo v1).",
    )
    args = parser.parse_args()

    casos = cargar_golden(GOLDEN)
    CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)
    resultados = []
    huellas = {}
    for nombre in args.versiones:
        crear_plantilla = getattr(versiones, nombre, None)
        if not callable(crear_plantilla):
            parser.error(f"No existe la función {nombre}() en infrapilot/prompts/versiones.py.")
        plantilla = crear_plantilla()
        if not isinstance(plantilla, versiones.PlantillaPrompt):
            parser.error(f"{nombre}() no devolvió una PlantillaPrompt.")
        huellas[nombre] = plantilla.huella()
        resultados.append(evaluar_y_guardar(nombre, plantilla, casos))

    huellas_informe = "\n".join(f"- Huella {nombre}: {huella}" for nombre, huella in huellas.items())
    informe = (
        "# Comparación de prompts\n\n"
        f"- Fecha: {date.today().isoformat()}\n"
        f"- Modelo: {MODELO}\n"
        f"- Temperatura: {TEMPERATURA}\n"
        f"- Casos: {len(casos)}\n"
        f"- Equipo de medida: {EQUIPO_MEDIDA}\n\n"
        f"{huellas_informe}\n\n"
        "## Resultados\n\n"
        f"{comparar(resultados)}\n\n"
        "## Media por tipo de caso\n\n"
        f"{comparar_por_tipo(resultados, casos)}\n"
    )
    ruta_informe = CARPETA_RESULTADOS / "comparacion.md"
    ruta_informe.write_text(informe, encoding="utf-8")
    print(informe, end="")


if __name__ == "__main__":
    main()
