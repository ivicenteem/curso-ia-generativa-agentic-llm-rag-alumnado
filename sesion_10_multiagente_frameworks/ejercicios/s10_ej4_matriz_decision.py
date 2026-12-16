"""Sesión 10 - Ejercicio 4: matriz de decisión tecnológica ponderada."""

from __future__ import annotations

from dataclasses import dataclass

CRITERIOS = {
    "simplicidad": "Menos piezas y dependencias",
    "control": "Control fino del flujo y del prompt",
    "depuracion": "Facilidad para trazar y depurar",
    "rag": "Soporte para ingesta y recuperación",
    "multiagente": "Soporte para flujos con estado y varios agentes",
    "ecosistema": "Integraciones, documentación y comunidad",
    "estabilidad": "Estabilidad de la API entre versiones",
}


@dataclass
class Opcion:
    nombre: str
    puntuaciones: dict[str, int]  # criterio → 1 a 5


def normalizar_pesos(pesos: dict[str, float]) -> dict[str, float]:
    """Pesos divididos por su suma (redondeados a 4 decimales). ``ValueError`` si algún peso es negativo o la suma es 0."""
    if any(peso < 0 for peso in pesos.values()):
        raise ValueError("Los pesos no pueden ser negativos")
    suma = sum(pesos.values())
    if suma == 0:
        raise ValueError("La suma de los pesos no puede ser 0")
    return {criterio: round(peso / suma, 4) for criterio, peso in pesos.items()}


def _con_peso(pesos: dict[str, float]) -> dict[str, float]:
    """Pesos normalizados sin los criterios de peso 0, que no cuentan para la decisión."""
    return {criterio: peso for criterio, peso in normalizar_pesos(pesos).items() if pesos[criterio] > 0}


def puntuar(opcion: Opcion, pesos: dict[str, float]) -> float:
    """Suma ponderada (pesos normalizados) de las puntuaciones, con 2 decimales.
    ``ValueError`` si falta la puntuación de algún criterio con peso o alguna está fuera de 1-5."""
    normalizados = _con_peso(pesos)
    faltan = [criterio for criterio in normalizados if criterio not in opcion.puntuaciones]
    if faltan:
        raise ValueError(f"A {opcion.nombre!r} le falta la puntuación de: {', '.join(faltan)}")
    fuera = [criterio for criterio, puntos in opcion.puntuaciones.items() if not 1 <= puntos <= 5]
    if fuera:
        raise ValueError(f"{opcion.nombre!r} tiene puntuaciones fuera de 1-5 en: {', '.join(fuera)}")
    return round(sum(peso * opcion.puntuaciones[criterio] for criterio, peso in normalizados.items()), 2)


def ranking(opciones: list[Opcion], pesos: dict[str, float]) -> list[tuple[str, float]]:
    """``(nombre, puntuación)`` de mayor a menor; a igual puntuación, por nombre."""
    return sorted(((opcion.nombre, puntuar(opcion, pesos)) for opcion in opciones), key=lambda par: (-par[1], par[0]))


def tabla(opciones: list[Opcion], pesos: dict[str, float]) -> str:
    """Tabla Markdown: cabecera «| Criterio | Peso | <opción 1> | ... |», una fila por criterio con peso
    (peso normalizado con 2 decimales) y una última fila «| **Total** | 1.00 | <puntuaciones> |»."""
    totales = [f"{puntuar(opcion, pesos):.2f}" for opcion in opciones]  # primero: valida las puntuaciones
    filas = [["Criterio", "Peso", *(opcion.nombre for opcion in opciones)], ["---"] * (len(opciones) + 2)]
    for criterio, peso in _con_peso(pesos).items():
        filas.append([criterio, f"{peso:.2f}", *(str(opcion.puntuaciones[criterio]) for opcion in opciones)])
    filas.append(["**Total**", "1.00", *totales])
    return "\n".join(f"| {' | '.join(fila)} |" for fila in filas)


OPCIONES_EJEMPLO = [
    Opcion("Sin framework", {"simplicidad": 5, "control": 5, "depuracion": 4, "rag": 2, "multiagente": 2, "ecosistema": 2, "estabilidad": 5}),
    Opcion("LangGraph", {"simplicidad": 3, "control": 4, "depuracion": 4, "rag": 3, "multiagente": 5, "ecosistema": 5, "estabilidad": 3}),
    Opcion("LlamaIndex", {"simplicidad": 3, "control": 3, "depuracion": 3, "rag": 5, "multiagente": 3, "ecosistema": 4, "estabilidad": 3}),
]

if __name__ == "__main__":
    pesos = {"simplicidad": 2, "control": 2, "depuracion": 2, "rag": 3, "multiagente": 1, "ecosistema": 1, "estabilidad": 1}
    print(tabla(OPCIONES_EJEMPLO, pesos))
    print("\nRanking:", ranking(OPCIONES_EJEMPLO, pesos))
