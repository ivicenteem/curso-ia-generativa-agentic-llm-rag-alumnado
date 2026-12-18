"""Sesión 13 - Ejercicio 4: caso de negocio y viabilidad de una solución de IA."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class CasoNegocio:
    nombre: str
    horas_ahorradas_mes: float      # horas de trabajo que se ahorran al mes (ya descontada la revisión humana)
    coste_hora: float               # € por hora de la persona que hace hoy el trabajo
    coste_implantacion: float       # € de una vez (desarrollo, integración, formación)
    coste_operacion_mes: float      # € al mes (infraestructura, mantenimiento, supervisión)
    riesgo: int                     # 1 (bajo) a 5 (alto): impacto de un error
    madurez_datos: int              # 1 (no hay datos) a 5 (datos listos y de calidad)


def beneficio_mensual(c: CasoNegocio) -> float:
    """Ahorro (horas × coste hora) menos coste de operación, con 2 decimales."""
    return round(c.horas_ahorradas_mes * c.coste_hora - c.coste_operacion_mes, 2)


def meses_recuperacion(c: CasoNegocio) -> float:
    """Meses para recuperar la implantación (redondeado hacia arriba a 1 decimal). ``math.inf`` si el beneficio ≤ 0."""
    beneficio = beneficio_mensual(c)
    if beneficio <= 0:
        return math.inf
    # hacia arriba a 1 decimal; el round previo evita que 8.0000001 (coma flotante) suba a 8.1
    return math.ceil(round(c.coste_implantacion / beneficio * 10, 6)) / 10


def roi_primer_anio(c: CasoNegocio) -> float:
    """(12 × beneficio mensual − implantación) / implantación × 100, con 1 decimal."""
    return round((12 * beneficio_mensual(c) - c.coste_implantacion) / c.coste_implantacion * 100, 1)


def recomendacion(c: CasoNegocio) -> str:
    """«Adelante» si recupera en ≤ 12 meses, riesgo ≤ 3 y madurez ≥ 3; «Piloto acotado» si recupera en ≤ 24 meses
    y madurez ≥ 2; «No recomendado» en otro caso."""
    meses = meses_recuperacion(c)
    if meses <= 12 and c.riesgo <= 3 and c.madurez_datos >= 3:
        return "Adelante"
    if meses <= 24 and c.madurez_datos >= 2:
        return "Piloto acotado"
    return "No recomendado"


def resumen(c: CasoNegocio) -> str:
    meses = meses_recuperacion(c)
    return (f"{c.nombre}: beneficio {beneficio_mensual(c)} €/mes · recuperación "
            f"{'nunca' if math.isinf(meses) else f'{meses} meses'} · ROI año 1 {roi_primer_anio(c)} % · {recomendacion(c)}")


if __name__ == "__main__":
    # Informe semanal de PMO Copilot: 119 min ahorrados × 4 semanas × 6 jefes de proyecto, 45 €/h.
    pmo = CasoNegocio("PMO Copilot", 119 / 60 * 4 * 6, 45, 18_000, 250, riesgo=2, madurez_datos=4)
    print(resumen(pmo))

    # InfraPilot (equipo 2). Ahorro por petición del mapa AS-IS/TO-BE de la sesión 11
    # (infrapilot/docs/proceso_as_is_to_be.md): 225 → 104 min = 121 min, ya con las tres revisiones humanas.
    # Mismas cifras que el canvas del equipo (infrapilot/docs/canvas_caso_uso.md). Atlántica no da estos datos:
    # 20 peticiones al mes, 45 €/h, y los costes del ejemplo del curso (18.000 € de implantación y 250 €/mes).
    # Riesgo 4: un error puede llegar a producción (infraestructura cara o insegura), aunque la IA no aplica
    # nada (ATL-OPS-008 §5) y el CAB revisa todo lo de producción. Madurez 4: política y catálogo escritos,
    # herramientas deterministas y conjunto dorado de evaluación.
    escenarios = [
        ("InfraPilot · base (121 min, 20 peticiones/mes)", 121, 20, 4),
        ("InfraPilot · pocas peticiones (121 min, 10/mes)", 121, 10, 4),
        ("InfraPilot · umbral del piloto (121 min, 12/mes)", 121, 12, 4),
        ("InfraPilot · revisiones al doble (56 min, 20/mes)", 56, 20, 4),
        ("InfraPilot · muchas peticiones (121 min, 40/mes)", 121, 40, 4),
        ("InfraPilot · base con riesgo 3 (121 min, 20/mes)", 121, 20, 3),
    ]
    for nombre, minutos, peticiones, riesgo in escenarios:
        print(resumen(CasoNegocio(nombre, minutos / 60 * peticiones, 45, 18_000, 250, riesgo=riesgo, madurez_datos=4)))
