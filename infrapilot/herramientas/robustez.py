"""Timeout, reintentos con espera exponencial y error de servicio no disponible (sesión 9).

Para las herramientas que dependen de un servicio que puede fallar (el índice de la documentación usa los
embeddings de Ollama). Las herramientas del catálogo y de la política son funciones locales y deterministas:
no se reintentan, porque repetirlas da el mismo resultado.

    texto = reintentar(lambda: con_timeout(indice.contexto, consulta, segundos=20))
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as TimeoutFuturo
from typing import Any, Callable, TypeVar

import httpx

try:  # el cliente del modelo (comun/llm.py) usa openai; sus errores de red también son transitorios
    import openai

    ERRORES_OPENAI: tuple[type[BaseException], ...] = (openai.APIConnectionError, openai.RateLimitError,
                                                       openai.InternalServerError)
except ImportError:  # pragma: no cover
    ERRORES_OPENAI = ()

T = TypeVar("T")

# Errores que pueden desaparecer si se repite la llamada: red, tiempo agotado, servidor saturado.
TRANSITORIOS: tuple[type[BaseException], ...] = (ConnectionError, TimeoutError, httpx.TransportError, *ERRORES_OPENAI)


class ServicioNoDisponible(Exception):
    """El servicio no ha respondido después de todos los reintentos: hay que degradar, no inventar."""


def espera_exponencial(intento: int, base: float = 0.5, maximo: float = 4.0) -> float:
    """Segundos antes del reintento ``intento`` (1, 2, 3…): 0,5 s, 1 s, 2 s… sin pasar de ``maximo``."""
    return min(base * 2 ** (intento - 1), maximo)


def con_timeout(funcion: Callable[..., T], *args: Any, segundos: float, **kwargs: Any) -> T:
    """Ejecuta ``funcion`` y lanza ``TimeoutError`` si tarda más de ``segundos``.

    El hilo no se puede matar: si se pasa de tiempo, termina en segundo plano y su resultado se descarta.
    Lo importante es que el agente recupera el control y no consume su límite de 120 s esperando."""
    ejecutor = ThreadPoolExecutor(max_workers=1)
    futuro = ejecutor.submit(funcion, *args, **kwargs)
    try:
        return futuro.result(timeout=segundos)
    except TimeoutFuturo:
        raise TimeoutError(f"sin respuesta en {segundos:g} s") from None
    finally:
        ejecutor.shutdown(wait=False)


def reintentar(funcion: Callable[[], T], *, reintentos: int = 2, dormir: Callable[[float], None] | None = None,
               transitorios: tuple[type[BaseException], ...] = TRANSITORIOS) -> T:
    """Llama a ``funcion``; si falla con un error transitorio, espera y lo repite hasta ``reintentos`` veces.

    Cualquier otro error (un fallo del código, datos mal formados) sale al momento: repetirlo no lo arregla.
    Si se agotan los reintentos, lanza ``ServicioNoDisponible`` con el último error."""
    for intento in range(reintentos + 1):
        if intento:
            (dormir or time.sleep)(espera_exponencial(intento))
        try:
            return funcion()
        except transitorios as error:
            ultimo = error
    raise ServicioNoDisponible(f"{type(ultimo).__name__}: {ultimo} (tras {reintentos + 1} intentos)")
