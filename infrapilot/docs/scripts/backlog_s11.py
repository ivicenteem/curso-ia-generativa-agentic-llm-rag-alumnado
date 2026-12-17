"""Sesión 11 · backlog priorizado de InfraPilot (docs/backlog_asistente.md).

Prioriza las historias y planifica los sprints con el ejercicio 4 de la sesión 11
(``priorizar``, ``a_markdown`` y ``planificar_sprints``). Imprime las salidas que se pegan
en los apartados 2 y 3 del documento.

El ejercicio 4 resuelto no está en ``inaki`` (allí está la plantilla). Se carga desde la
ruta que se pase con ``--ejercicio``; por ejemplo, desde ``infrapilot/``:

    git show origin/hristiyana-ejercicios:sesion_11_automatizacion_asistentes/ejercicios/s11_ej4_backlog.py > ej4.py
    python docs/scripts/backlog_s11.py --ejercicio ej4.py
"""

from __future__ import annotations

import argparse
import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType

RAIZ_CURSO = Path(__file__).resolve().parents[3]
EJERCICIO_4 = RAIZ_CURSO / "sesion_11_automatizacion_asistentes" / "ejercicios" / "s11_ej4_backlog.py"

# (id, título, valor 1-10, esfuerzo en puntos, MoSCoW, tipo). Los criterios de aceptación y las fuentes
# están en el apartado 1 de docs/backlog_asistente.md.
HISTORIAS = [
    ("H01", "Asistente en app.py con RAG, herramienta y fuentes", 9, 3, "M", "funcional"),
    ("H02", "Confirmación humana acción a acción en app.py", 10, 3, "M", "seguridad"),
    ("H03", "Inyecciones y datos personales bloqueados en la app", 9, 3, "M", "seguridad"),
    ("H04", "La propuesta solo lleva lo que se pidió", 8, 3, "M", "evaluación"),
    ("H05", "Conjunto dorado de 30 casos y línea base", 9, 3, "M", "evaluación"),
    ("H06", "Repetir la comparación con 12 casos y 2 ejecuciones", 7, 3, "M", "evaluación"),
    ("H07", "Calentamiento del modelo al arrancar", 8, 2, "M", "funcional"),
    ("H08", "README y arranque con una orden", 9, 2, "M", "funcional"),
    ("H09", "Comprobar que las citas [n] existen", 6, 2, "S", "funcional"),
    ("H10", "Panel lateral con memoria y herramientas usadas", 3, 1, "C", "funcional"),
    ("H11", "Aplicar el Terraform desde el asistente", 4, 8, "W", "funcional"),
    ("H12", "Migrar el agente activo a LangGraph", 3, 8, "W", "funcional"),
]
# Primer incremento: se construye en la sesión 11 (PRACTICA_11, Parte 2.2), antes de los sprints.
PRIMER_INCREMENTO = {"H01", "H02"}

# Capacidad: minutos de trabajo en equipo de cada práctica (agenda de cada README) × 4 personas,
# con 1 punto ≈ 1 hora-persona.
MINUTOS_EQUIPO = {
    12: 70 + 56,   # PRACTICA_12: reto 1 (70 min) y reto 2 (56 min)
    13: 45 + 66,   # PRACTICA_13: parte 1 (45 min) y parte 2 (66 min)
    14: 90,        # PRACTICA_14: finalización de 08:15 a 09:45 (checklist del MVP antes de las 09:45)
}
PERSONAS = 4


def cargar_ejercicio(ruta: Path) -> ModuleType:
    especificacion = importlib.util.spec_from_file_location("s11_ej4_backlog", ruta)
    if especificacion is None or especificacion.loader is None:
        raise SystemExit(f"No puedo cargar el ejercicio 4 desde {ruta}")
    modulo = importlib.util.module_from_spec(especificacion)
    sys.modules["s11_ej4_backlog"] = modulo  # lo necesita @dataclass para resolver las anotaciones
    especificacion.loader.exec_module(modulo)
    return modulo


def capacidades() -> dict[int, int]:
    return {sesion: math.floor(minutos * PERSONAS / 60) for sesion, minutos in MINUTOS_EQUIPO.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ejercicio", type=Path, default=EJERCICIO_4,
                        help="ruta al s11_ej4_backlog.py resuelto")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    ej4 = cargar_ejercicio(args.ejercicio)

    historias = [ej4.Historia(id_, titulo, valor, esfuerzo, moscow)
                 for id_, titulo, valor, esfuerzo, moscow, _tipo in HISTORIAS]

    print("## 2. a_markdown(historias)\n")
    print(ej4.a_markdown(historias))

    por_sesion = capacidades()
    capacidad = min(por_sesion.values())
    pendientes = [h for h in historias if h.id not in PRIMER_INCREMENTO]
    print("\n## 3. planificar_sprints\n")
    print(f"Capacidad por sesión (puntos): {por_sesion} -> capacidad = {capacidad}")
    print(f"Historias que se planifican: {[h.id for h in pendientes]}")
    sprints = ej4.planificar_sprints(pendientes, capacidad=capacidad, max_sprints=3)
    print(f"planificar_sprints(..., capacidad={capacidad}, max_sprints=3) = {sprints}")
    esfuerzo = {h.id: h.esfuerzo for h in historias}
    for numero, ids in enumerate(sprints, 1):
        print(f"Sprint {numero}: {ids} ({sum(esfuerzo[i] for i in ids)} de {capacidad} puntos)")
    planificadas = {i for ids in sprints for i in ids}
    fuera = [h.id for h in pendientes if h.moscow != "W" and h.id not in planificadas]
    print(f"Sin hueco: {fuera}")


if __name__ == "__main__":
    main()
