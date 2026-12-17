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
from s12_ej2_generacion import SECCIONES  # noqa: E402


class Juicio(BaseModel):
    puntuacion: int = Field(ge=1, le=5, description="1 = inaceptable, 5 = excelente")
    cumple: bool
    motivos: list[str]


def comprobaciones(informe: str, completados: int, comprometidos: int) -> list[dict]:
    """Comprobaciones deterministas. Una fila ``{"comprobacion", "ok", "detalle"}`` por cada una:

    1. «secciones»: las seis ``SECCIONES`` aparecen como títulos ``## `` y en orden.
    2. «semaforo»: los colores de la tabla de semáforo son todos Verde, Ámbar o Rojo.
    3. «cifras»: aparece «<completados> de <comprometidos> puntos».
    4. «resumen_tres_lineas»: la sección 1 tiene exactamente tres líneas no vacías.
    """
    titulos = re.findall(r"^## (.+?)\s*$", informe, flags=re.MULTILINE)
    faltan = [seccion for seccion in SECCIONES if seccion not in titulos]
    en_orden = [titulo for titulo in titulos if titulo in SECCIONES] == SECCIONES

    filas = [[celda.strip() for celda in linea.strip().strip("|").split("|")]
             for linea in _seccion(informe, SECCIONES[1]).splitlines() if linea.strip().startswith("|")]
    colores = [celda for fila in filas[2:] for celda in fila]  # sin la cabecera ni el separador
    no_validos = [color for color in colores if color not in ("Verde", "Ámbar", "Rojo")]

    cifra = f"{completados} de {comprometidos} puntos"
    hay_cifra = re.search(rf"(?<!\d){re.escape(cifra)}", informe) is not None  # «130 de 34» no vale por «30 de 34»
    lineas = [linea for linea in _seccion(informe, SECCIONES[0]).splitlines() if linea.strip()]
    return [
        {"comprobacion": "secciones", "ok": en_orden,
         "detalle": f"Faltan: {', '.join(faltan)}" if faltan else "Las seis, en orden" if en_orden else "Orden incorrecto o repetidas"},
        {"comprobacion": "semaforo", "ok": bool(colores) and not no_validos,
         "detalle": f"No válidos: {', '.join(no_validos)}" if no_validos else ", ".join(colores) or "No hay tabla de semáforo"},
        {"comprobacion": "cifras", "ok": hay_cifra, "detalle": f"{'Aparece' if hay_cifra else 'No aparece'} «{cifra}»"},
        {"comprobacion": "resumen_tres_lineas", "ok": len(lineas) == 3, "detalle": f"{len(lineas)} líneas"},
    ]


def _seccion(informe: str, titulo: str) -> str:
    """Texto entre ``## titulo`` y el siguiente ``## ``; vacío si la sección no está."""
    hallada = re.search(rf"^## {re.escape(titulo)}\s*$(.*?)(?=^## |\Z)", informe, flags=re.MULTILINE | re.DOTALL)
    return hallada[1] if hallada else ""


RUBRICA = ("Evalúa el informe de estado frente a los datos de origen: (1) todas las cifras coinciden con los datos; "
           "(2) no afirma nada que no esté en los datos; (3) el resumen es claro para un director; "
           "(4) los riesgos que hay que escalar están señalados.")


def juzgar(informe: str, datos_origen: str, rubrica: str = RUBRICA) -> Juicio:
    """LLM como juez con salida estructurada ``Juicio`` (temperatura 0)."""
    return llm.estructurado(f"DATOS DE ORIGEN:\n{datos_origen}\n\nINFORME:\n{informe}", Juicio, temperatura=0,
                            sistema=f"Eres un revisor exigente. {rubrica} Explica cada problema en «motivos» citando el dato "
                                    "concreto. «cumple» es true solo si se cumplen todos los criterios.")


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible para revisión humana: ``max(minimo, ceil(n × porcentaje / 100))`` elementos
    (sin superar n), conservando el orden original."""
    n = min(len(elementos), max(minimo, math.ceil(len(elementos) * porcentaje / 100)))
    elegidos = random.Random(semilla).sample(range(len(elementos)), n)  # Random propio: no altera el azar del resto del programa
    return [elementos[i] for i in sorted(elegidos)]


def informe_validacion(nombre: str, filas: list[dict], juicio: Juicio | None) -> str:
    """Markdown: «## Validación de <nombre>», tabla | Comprobación | Resultado | Detalle | (✅ / ❌) y, si hay juicio,
    «Juez: <puntuación>/5 · cumple: sí|no» seguido de los motivos en viñetas. Termina con «Veredicto: APTO» si todas
    las comprobaciones pasan y el juez (si lo hay) dice que cumple; si no, «Veredicto: REVISIÓN HUMANA»."""
    lineas = [f"## Validación de {nombre}", "", "| Comprobación | Resultado | Detalle |", "| --- | --- | --- |"]
    lineas += [f"| {fila['comprobacion']} | {'✅' if fila['ok'] else '❌'} | {fila['detalle']} |" for fila in filas]
    if juicio is not None:
        lineas += ["", f"Juez: {juicio.puntuacion}/5 · cumple: {'sí' if juicio.cumple else 'no'}"]
        lineas += [f"- {motivo}" for motivo in juicio.motivos]
    apto = all(fila["ok"] for fila in filas) and (juicio is None or juicio.cumple)
    return "\n".join([*lineas, "", f"Veredicto: {'APTO' if apto else 'REVISIÓN HUMANA'}"])


if __name__ == "__main__":
    from s12_ej2_generacion import DATOS_EJEMPLO, generar_informe, resumen_con_llm

    informe = generar_informe(DATOS_EJEMPLO, resumen_con_llm(DATOS_EJEMPLO))
    filas = comprobaciones(informe, DATOS_EJEMPLO.completados, DATOS_EJEMPLO.comprometidos)
    juicio = juzgar(informe, repr(DATOS_EJEMPLO))
    print(informe_validacion("informe semanal Faro 2.0", filas, juicio))
    print("\nMuestra para revisión humana (20 % de 12 actas):", muestra_revision([f"acta_{i}" for i in range(12)], 20))
