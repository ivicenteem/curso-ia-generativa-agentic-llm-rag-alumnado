"""Calibración del juez: compara sus notas con las de las personas del equipo (sesión 12).

    python -m documental.calibracion     # desde infrapilot/, escribe las tablas del informe

Lee los ficheros calibracion/notas_<quién>.csv, uno por persona y uno del juez (notas_juez.csv), todos con
las notas 0, 1 o 2 de rubrica_juez.md. Si falta una nota, se para: no rellena ni estima nada.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path
from statistics import mean

CARPETA = Path(__file__).with_name("calibracion")
JUEZ = "juez"
PERSONAS = ("alex", "cris", "fio", "inaki")
CRITERIOS = {
    "fidelidad_datos": "Fidelidad",
    "no_inventa": "No inventa",
    "marcha_atras": "Marcha atrás",
    "claridad_cab": "Claridad",
}
Notas = dict[str, dict[str, int]]  # id del documento → criterio → nota


def leer_notas(ruta: Path) -> Notas:
    notas: Notas = {}
    with ruta.open(encoding="utf-8-sig", newline="") as fichero:
        for fila in csv.DictReader(fichero, delimiter=";"):
            for criterio in CRITERIOS:
                if (fila[criterio] or "").strip() not in ("0", "1", "2"):
                    raise ValueError(f"{ruta.name}, {fila['id']}: falta la nota de «{criterio}» o no es 0, 1 o 2")
            if fila["id"] in notas:
                raise ValueError(f"{ruta.name}: {fila['id']} está repetido")
            notas[fila["id"]] = {criterio: int(fila[criterio]) for criterio in CRITERIOS}
    return notas


def es_apta(notas: dict[str, int]) -> bool:
    """Regla de decisión de rubrica_juez.md: 6 de 8 o más, y ningún 0 salvo en claridad."""
    return sum(notas.values()) >= 6 and all(nota > 0 for criterio, nota in notas.items() if criterio != "claridad_cab")


def comparar(juez: Notas, personas: dict[str, Notas]) -> list[dict]:
    """Una fila por documento. El equipo la da por apta solo si la mayoría estricta la daría por apta."""
    for quien, notas in personas.items():
        if notas.keys() != juez.keys():
            raise ValueError(f"{quien} no ha puntuado los mismos documentos que el juez")
    filas = []
    for doc, nota_juez in juez.items():
        medias = {c: mean(notas[doc][c] for notas in personas.values()) for c in CRITERIOS}
        totales = [sum(notas[doc].values()) for notas in personas.values()]
        votos = sum(es_apta(notas[doc]) for notas in personas.values())
        filas.append({
            "id": doc,
            "juez": sum(nota_juez.values()),
            "equipo": mean(totales),
            "rango": (min(totales), max(totales)),
            "diferencias": {c: nota_juez[c] - medias[c] for c in CRITERIOS},
            "apta_juez": es_apta(nota_juez),
            "votos_apta": votos,
            "apta_equipo": votos * 2 > len(personas),
        })
    return filas


def tablas(filas: list[dict], n_personas: int) -> str:
    lineas = ["| Documento | Nota del juez | Nota del equipo (mín.–máx.) | Diferencia | Criterios con 1 punto o más de diferencia | ¿Apta? Juez / equipo |",
              "| --- | --- | --- | --- | --- | --- |"]
    for fila in filas:
        discrepan = [f"{CRITERIOS[c]} ({_signo(d)})" for c, d in fila["diferencias"].items() if abs(d) >= 1]
        lineas.append(
            f"| {fila['id']} | {fila['juez']}/8 | {_num(fila['equipo'])}/8 ({fila['rango'][0]}–{fila['rango'][1]}) | "
            f"{_signo(fila['juez'] - fila['equipo'])} | {', '.join(discrepan) or 'Ninguno'} | "
            f"{'sí' if fila['apta_juez'] else 'no'} / {'sí' if fila['apta_equipo'] else 'no'} "
            f"({fila['votos_apta']} de {n_personas}) |")
    falsos = [f["id"] for f in filas if f["apta_juez"] and not f["apta_equipo"]]
    alarmas = [f["id"] for f in filas if f["apta_equipo"] and not f["apta_juez"]]
    lineas += ["", "| Criterio | Diferencia media (juez − equipo) |", "| --- | --- |"]
    lineas += [f"| {nombre} | {_signo(mean(f['diferencias'][c] for f in filas))} |" for c, nombre in CRITERIOS.items()]
    lineas += ["", f"- Coinciden en apta o no apta: {len(filas) - len(falsos) - len(alarmas)} de {len(filas)}.",
               f"- El juez la da por apta y el equipo no (el error grave): {', '.join(falsos) or 'ninguna'}.",
               f"- El juez la rechaza y el equipo no: {', '.join(alarmas) or 'ninguna'}."]
    return "\n".join(lineas)


def _num(valor: float) -> str:
    return f"{valor:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _signo(valor: float) -> str:
    return "0" if abs(valor) < 0.005 else ("+" if valor > 0 else "−") + _num(abs(valor))


def main() -> int:
    try:
        personas = {quien: leer_notas(CARPETA / f"notas_{quien}.csv") for quien in PERSONAS}
        juez = leer_notas(CARPETA / f"notas_{JUEZ}.csv")
        print(tablas(comparar(juez, personas), len(personas)))
    except FileNotFoundError as error:
        print(f"Calibración incompleta: falta {Path(error.filename).name}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"Calibración incompleta: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
