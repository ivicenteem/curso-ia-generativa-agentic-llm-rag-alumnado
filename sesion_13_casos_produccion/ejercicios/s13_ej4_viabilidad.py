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
    meses = c.coste_implantacion / beneficio
    return math.ceil(round(meses * 10, 9)) / 10  # round(…, 9): que 8.0000000001 por la coma flotante no dé 8.1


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

    # InfraPilot (reto R2). Lo único que sale de nuestro trabajo es el ahorro por petición: 121 min (225 → 104), del
    # mapa AS-IS/TO-BE de la sesión 11, con las revisiones humanas ya descontadas. También es una estimación.
    # Atlántica no da ni cuántas peticiones hay al mes ni cuánto cuesta la hora de Plataforma, así que se prueban
    # varios volúmenes, y el coste por hora, la implantación y la operación se toman del ejemplo de PMO Copilot.
    print("\nInfraPilot (supuestos: 45 €/h, 18.000 € de implantación, 250 €/mes de operación):")
    for peticiones in (5, 10, 20, 40):
        for riesgo in (3, 4):
            ip = CasoNegocio(f"  {peticiones:>2} peticiones/mes, riesgo {riesgo}", 121 / 60 * peticiones, 45, 18_000,
                             250, riesgo=riesgo, madurez_datos=4)
            print(resumen(ip))
    # Volumen a partir del cual se recupera la implantación en 12 meses: 18.000 / 12 + 250 = 1.750 €/mes de ahorro.
    print(f"  Recupera en 12 meses a partir de {math.ceil((18_000 / 12 + 250) / (121 / 60 * 45))} peticiones al mes.")
