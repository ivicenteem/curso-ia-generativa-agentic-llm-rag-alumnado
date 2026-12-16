"""Sesión 11: procesos AS-IS y TO-BE de ``docs/proceso_as_is_to_be.md``.

Desde la raíz del repositorio (en Windows, con ``PYTHONUTF8=1``):

    python infrapilot/docs/scripts/proceso_s11.py                # imprime las salidas que se pegan en el documento
    python infrapilot/docs/scripts/proceso_s11.py --comprobar    # comprueba que el documento las contiene tal cual

``Proceso``, ``Paso``, ``avisos``, ``comparar`` y ``a_mermaid`` son los del ejercicio 1 de la sesión 11. En la rama del
equipo ese fichero está sin resolver, así que se lee la versión resuelta del commit ``EJERCICIO`` (rama
``rama_alex_ejercicios``). Para usar otra: ``--ejercicio ruta/s11_ej1_proceso.py``.
"""

from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType

RAIZ = Path(__file__).resolve().parents[3]
DOCUMENTO = RAIZ / "infrapilot" / "docs" / "proceso_as_is_to_be.md"
EJERCICIO = "5f1c01f:sesion_11_automatizacion_asistentes/ejercicios/s11_ej1_proceso.py"

PROYECTO, PLATAFORMA, CAB = "Persona del proyecto", "Plataforma e infraestructura", "CAB"


def cargar_ejercicio(ruta: Path | None) -> ModuleType:
    """Importa el ejercicio 1 resuelto, de ``ruta`` o del commit ``EJERCICIO``."""
    if ruta is None:
        git = subprocess.run(["git", "show", EJERCICIO], cwd=RAIZ, capture_output=True)
        if git.returncode:
            sys.exit("No encuentro el ejercicio 1 resuelto. Ejecuta antes: git fetch origin rama_alex_ejercicios")
        with tempfile.TemporaryDirectory() as carpeta:
            copia = Path(carpeta) / "s11_ej1_proceso.py"
            copia.write_bytes(git.stdout)
            return cargar_ejercicio(copia)
    spec = importlib.util.spec_from_file_location("s11_ej1_proceso", ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modulo  # lo necesita @dataclass
    spec.loader.exec_module(modulo)
    return modulo


def procesos(ej1: ModuleType, revision: float = 15, plataforma: float = 50):
    """AS-IS y TO-BE. La fuente de cada tiempo está en los apartados 2, 3 y 5 del documento.

    ``revision`` y ``plataforma`` son los minutos de las dos revisiones humanas del TO-BE (para los escenarios)."""
    Paso, Proceso = ej1.Paso, ej1.Proceso
    as_is = Proceso("Petición de un entorno de producción (AS-IS)", [
        Paso("Pedir el entorno por escrito", PROYECTO, "manual", 15),
        Paso("Aclarar los datos que faltan", PLATAFORMA, "manual", 20),
        Paso("Elegir módulos y tamaños del catálogo", PLATAFORMA, "manual", 30),
        Paso("Revisar política y etiquetas", PLATAFORMA, "manual", 25, control_humano=True),
        Paso("Calcular el coste y ver quién aprueba", PLATAFORMA, "manual", 15),
        Paso("Escribir el Terraform", PLATAFORMA, "manual", 60),
        Paso("Redactar la solicitud de cambio", PLATAFORMA, "manual", 40),
        Paso("Registrar la solicitud", PLATAFORMA, "manual", 5),
        Paso("Evaluar y aprobar la solicitud", CAB, "manual", 15, control_humano=True),
    ])
    to_be = Proceso("Petición de un entorno de producción (TO-BE)", [
        Paso("Escribir la petición y dar los datos que falten", PROYECTO, "manual", 20),
        Paso("Interpretar la petición", "InfraPilot", "ia", 1),
        Paso("Validar la política y estimar el coste", "validar_peticion", "automatico", 1),
        Paso("Redactar resumen y plan de marcha atrás", "InfraPilot", "ia", 1),
        Paso("Revisar validación, coste y solicitud, y confirmar", PROYECTO, "manual", revision, control_humano=True),
        Paso("Generar el Terraform y registrar la solicitud", "registrar_solicitud_cambio", "automatico", 1),
        Paso("Revisar el Terraform y completar la solicitud", PLATAFORMA, "manual", plataforma, control_humano=True),
        Paso("Evaluar y aprobar la solicitud", CAB, "manual", 15, control_humano=True),
    ])
    return as_is, to_be


def fila_comparacion(ej1: ModuleType, as_is, to_be) -> str:
    return "| " + " | ".join(str(valor) for valor in ej1.comparar(as_is, to_be).values()) + " |"


def escenarios(ej1: ModuleType) -> list[str]:
    """Filas de la tabla de escenarios: cuánto queda del ahorro si los supuestos del TO-BE fallan."""
    as_is, to_be = procesos(ej1)
    # InfraPilot no sirve: se pierden los pasos 1 a 5 del TO-BE y se empieza de cero con el proceso actual.
    fallo = ej1.Proceso("InfraPilot falla", [*to_be.pasos[:5], *as_is.pasos])
    casos = [("Base", to_be),
             ("La persona tarda el doble en revisar (30 min)", procesos(ej1, revision=30)[1]),
             ("Las dos revisiones tardan el doble (30 y 100 min)", procesos(ej1, revision=30, plataforma=100)[1]),
             ("InfraPilot falla y hay que volver al proceso actual", fallo)]
    filas = []
    for nombre, proceso in casos:
        r = ej1.comparar(as_is, proceso)
        filas.append(f"| {nombre} | {r['despues']} | {r['ahorro_minutos']} | {r['ahorro_porcentaje']} |")
    return filas


def salidas(ej1: ModuleType) -> dict[str, str]:
    as_is, to_be = procesos(ej1)
    return {
        "a_mermaid(as_is)": ej1.a_mermaid(as_is),
        "a_mermaid(to_be)": ej1.a_mermaid(to_be),
        "avisos(to_be)": f">>> avisos(to_be)\n{ej1.avisos(to_be)}",
        "comparar(as_is, to_be)": f">>> comparar(as_is, to_be)\n{ej1.comparar(as_is, to_be)}",
        "fila del apartado 4": fila_comparacion(ej1, as_is, to_be),
        "porcentaje automatizado": (f">>> porcentaje_automatizado(as_is), porcentaje_automatizado(to_be)\n"
                                    f"{(ej1.porcentaje_automatizado(as_is), ej1.porcentaje_automatizado(to_be))}"),
        "escenarios del apartado 4": "\n".join(escenarios(ej1)),
    }


def diferencias(ej1: ModuleType, texto: str) -> list[str]:
    """Salidas que no están tal cual en el documento y pasos cuyas filas no coinciden con el modelo."""
    faltan = [nombre for nombre, salida in salidas(ej1).items() if salida not in texto]
    for proceso in procesos(ej1):
        for i, paso in enumerate(proceso.pasos, 1):
            tipo = paso.tipo + (" + control_humano" if paso.control_humano else "")
            actor = paso.actor if "_" not in paso.actor else f"`{paso.actor}`"
            if f"| {i}. {paso.nombre} | {actor} | {tipo} | {paso.minutos} |" not in texto:
                faltan.append(f"fila «{paso.nombre}» de {proceso.nombre}")
    return faltan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Procesos AS-IS y TO-BE de InfraPilot (sesión 11)")
    parser.add_argument("--comprobar", action="store_true", help="comprueba que el documento contiene las salidas")
    parser.add_argument("--ejercicio", type=Path, help="ruta de un s11_ej1_proceso.py resuelto")
    opciones = parser.parse_args()
    modulo = cargar_ejercicio(opciones.ejercicio)
    if opciones.comprobar:
        problemas = diferencias(modulo, DOCUMENTO.read_text(encoding="utf-8"))
        sys.exit("No coincide: " + "; ".join(problemas) if problemas else print("El documento coincide con el script."))
    for titulo, salida in salidas(modulo).items():
        print(f"\n=== {titulo}\n{salida}")
