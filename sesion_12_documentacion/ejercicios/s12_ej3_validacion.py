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
    titulos = [linea[3:].strip() for linea in informe.splitlines() if linea.startswith("## ")]
    filas_semaforo = [linea for linea in _seccion(informe, SECCIONES[1]).splitlines() if linea.startswith("|")][2:]
    colores = [c.strip() for fila in filas_semaforo for c in fila.strip("|").split("|")]
    cifras = f"{completados} de {comprometidos} puntos"
    lineas_resumen = [linea for linea in _seccion(informe, SECCIONES[0]).splitlines() if linea.strip()]
    return [
        {"comprobacion": "secciones", "ok": titulos == SECCIONES,
         "detalle": "Las seis secciones, en orden" if titulos == SECCIONES else f"Títulos encontrados: {titulos}"},
        {"comprobacion": "semaforo", "ok": bool(colores) and all(c in COLORES for c in colores),
         "detalle": f"Colores: {', '.join(colores) or 'ninguno'}"},
        {"comprobacion": "cifras", "ok": cifras in informe,
         "detalle": f"«{cifras}» {'aparece' if cifras in informe else 'no aparece'}"},
        {"comprobacion": "resumen_tres_lineas", "ok": len(lineas_resumen) == 3,
         "detalle": f"El resumen tiene {len(lineas_resumen)} líneas"},
    ]


COLORES = {"Verde", "Ámbar", "Rojo"}


def _seccion(informe: str, titulo: str) -> str:
    """Texto entre «## <titulo>» y el siguiente «## » (vacío si no está)."""
    encontrada = re.search(rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)", informe, re.M | re.S)
    return encontrada.group(1) if encontrada else ""


RUBRICA = ("Evalúa el informe de estado frente a los datos de origen: (1) todas las cifras coinciden con los datos; "
           "(2) no afirma nada que no esté en los datos; (3) el resumen es claro para un director; "
           "(4) los riesgos que hay que escalar están señalados.")


def juzgar(informe: str, datos_origen: str, rubrica: str = RUBRICA) -> Juicio:
    """LLM como juez con salida estructurada ``Juicio`` (temperatura 0)."""
    entrada = f"Rúbrica:\n{rubrica}\n\nDatos de origen:\n{datos_origen}\n\nInforme que evalúas:\n{informe}"
    sistema = ("Eres un revisor exigente de informes de estado. Puntúa de 1 a 5 según la rúbrica, comparando el informe "
               "con los datos de origen. «cumple» es true solo si no hay cifras erróneas ni afirmaciones sin respaldo. "
               "En «motivos» explica cada fallo concreto que encuentres.")
    return llm.estructurado(entrada, Juicio, sistema=sistema, temperatura=0)


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible para revisión humana: ``max(minimo, ceil(n × porcentaje / 100))`` elementos
    (sin superar n), conservando el orden original."""
    cantidad = min(len(elementos), max(minimo, math.ceil(len(elementos) * porcentaje / 100)))
    indices = sorted(random.Random(semilla).sample(range(len(elementos)), cantidad))
    return [elementos[i] for i in indices]


def informe_validacion(nombre: str, filas: list[dict], juicio: Juicio | None) -> str:
    """Markdown: «## Validación de <nombre>», tabla | Comprobación | Resultado | Detalle | (✅ / ❌) y, si hay juicio,
    «Juez: <puntuación>/5 · cumple: sí|no» seguido de los motivos en viñetas. Termina con «Veredicto: APTO» si todas
    las comprobaciones pasan y el juez (si lo hay) dice que cumple; si no, «Veredicto: REVISIÓN HUMANA»."""
    lineas = [f"## Validación de {nombre}", "", "| Comprobación | Resultado | Detalle |", "| --- | --- | --- |"]
    lineas += [f"| {f['comprobacion']} | {'✅' if f['ok'] else '❌'} | {f['detalle']} |" for f in filas]
    if juicio is not None:
        lineas += ["", f"Juez: {juicio.puntuacion}/5 · cumple: {'sí' if juicio.cumple else 'no'}"]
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
