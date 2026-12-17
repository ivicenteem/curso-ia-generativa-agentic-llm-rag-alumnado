"""Sesión 12 - Ejercicio 3: validación del documento generado (reglas + LLM como juez + muestreo humano).

    python sesion_12_documentacion/ejercicios/s12_ej3_validacion.py
"""

from __future__ import annotations

import math
import random
import re
import sys
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402
from s12_ej2_generacion import COLORES, SECCIONES  # noqa: E402


class Juicio(BaseModel):
    puntuacion: int = Field(ge=1, le=5, description="1 = inaceptable, 5 = excelente")
    cumple: bool
    motivos: list[str]


def _seccion(informe: str, titulo: str) -> list[str]:
    """Líneas no vacías entre «## <titulo>» y el siguiente título «## » (vacía si no está la sección)."""
    dentro, lineas = False, []
    for linea in informe.splitlines():
        if linea.startswith("## "):
            dentro = linea[3:].strip() == titulo
        elif dentro and linea.strip():
            lineas.append(linea.strip())
    return lineas


def comprobaciones(informe: str, completados: int, comprometidos: int) -> list[dict]:
    """Comprobaciones deterministas. Una fila ``{"comprobacion", "ok", "detalle"}`` por cada una:

    1. «secciones»: las seis ``SECCIONES`` aparecen como títulos ``## `` y en orden.
    2. «semaforo»: los colores de la tabla de semáforo son todos Verde, Ámbar o Rojo.
    3. «cifras»: aparece «<completados> de <comprometidos> puntos».
    4. «resumen_tres_lineas»: la sección 1 tiene exactamente tres líneas no vacías.
    """
    titulos = [linea[3:].strip() for linea in informe.splitlines() if linea.startswith("## ")]
    faltan = [s for s in SECCIONES if s not in titulos]
    secciones_ok = [t for t in titulos if t in SECCIONES] == SECCIONES
    detalle_secciones = "seis secciones en orden" if secciones_ok else (
        f"faltan: {', '.join(faltan)}" if faltan else "desordenadas o repetidas")

    filas_tabla = [linea for linea in _seccion(informe, SECCIONES[1]) if linea.startswith("|")][2:]  # sin cabecera
    colores = [c.strip() for fila in filas_tabla for c in fila.strip("|").split("|")]
    cifra = f"{completados} de {comprometidos} puntos"
    cifra_ok = re.search(rf"(?<!\d){cifra}", informe) is not None
    resumen = _seccion(informe, SECCIONES[0])
    return [
        {"comprobacion": "secciones", "ok": secciones_ok, "detalle": detalle_secciones},
        {"comprobacion": "semaforo", "ok": bool(colores) and all(c in COLORES for c in colores),
         "detalle": ", ".join(colores) or "sin tabla de semáforo"},
        {"comprobacion": "cifras", "ok": cifra_ok, "detalle": f"«{cifra}» {'aparece' if cifra_ok else 'no aparece'}"},
        {"comprobacion": "resumen_tres_lineas", "ok": len(resumen) == 3, "detalle": f"{len(resumen)} líneas"},
    ]


RUBRICA = ("Evalúa el informe de estado frente a los datos de origen: (1) todas las cifras coinciden con los datos; "
           "(2) no afirma nada que no esté en los datos; (3) el resumen es claro para un director; "
           "(4) los riesgos que hay que escalar están señalados.")


def juzgar(informe: str, datos_origen: str, rubrica: str = RUBRICA) -> Juicio:
    """LLM como juez con salida estructurada ``Juicio`` (temperatura 0)."""
    return llm.estructurado(f"DATOS DE ORIGEN:\n{datos_origen}\n\nINFORME:\n{informe}", Juicio,
                            sistema=f"Eres un revisor exigente de documentos. {rubrica}", temperatura=0)


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible para revisión humana: ``max(minimo, ceil(n × porcentaje / 100))`` elementos
    (sin superar n), conservando el orden original."""
    n = min(len(elementos), max(minimo, math.ceil(len(elementos) * porcentaje / 100)))
    posiciones = random.Random(semilla).sample(range(len(elementos)), n)
    return [elementos[i] for i in sorted(posiciones)]


def informe_validacion(nombre: str, filas: list[dict], juicio: Juicio | None) -> str:
    """Markdown: «## Validación de <nombre>», tabla | Comprobación | Resultado | Detalle | (✅ / ❌) y, si hay juicio,
    «Juez: <puntuación>/5 · cumple: sí|no» seguido de los motivos en viñetas. Termina con «Veredicto: APTO» si todas
    las comprobaciones pasan y el juez (si lo hay) dice que cumple; si no, «Veredicto: REVISIÓN HUMANA»."""
    lineas = [f"## Validación de {nombre}", "", "| Comprobación | Resultado | Detalle |", "| --- | :---: | --- |"]
    lineas += [f"| {f['comprobacion']} | {'✅' if f['ok'] else '❌'} | {f['detalle']} |" for f in filas]
    if juicio is not None:
        lineas += ["", f"Juez: {juicio.puntuacion}/5 · cumple: {'sí' if juicio.cumple else 'no'}", ""]
        lineas += [f"- {motivo}" for motivo in juicio.motivos]
    apto = all(f["ok"] for f in filas) and (juicio is None or juicio.cumple)
    lineas += ["", f"Veredicto: {'APTO' if apto else 'REVISIÓN HUMANA'}"]
    return "\n".join(lineas)


if __name__ == "__main__":
    from s12_ej2_generacion import DATOS_EJEMPLO, generar_informe, resumen_con_llm

    informe = generar_informe(DATOS_EJEMPLO, resumen_con_llm(DATOS_EJEMPLO))
    filas = comprobaciones(informe, DATOS_EJEMPLO.completados, DATOS_EJEMPLO.comprometidos)
    juicio = juzgar(informe, repr(DATOS_EJEMPLO))
    print(informe_validacion("informe semanal Faro 2.0", filas, juicio))
    print("\nMuestra para revisión humana (20 % de 12 actas):", muestra_revision([f"acta_{i}" for i in range(12)], 20))
