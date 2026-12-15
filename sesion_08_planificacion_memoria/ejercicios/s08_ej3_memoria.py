"""Sesión 8 - Ejercicio 3: memoria y estado de un agente."""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402


def tokens_aproximados(mensajes: list[dict[str, Any]]) -> int:
    """Estimación rápida: palabras de todos los contenidos × 1,5, redondeado hacia arriba (int)."""
    palabras = sum(len((m.get("content") or "").split()) for m in mensajes)
    return math.ceil(palabras * 1.5)


class MemoriaVentana:
    """Memoria de corto plazo: conserva el mensaje de sistema y los últimos ``max_mensajes`` mensajes."""

    def __init__(self, sistema: str, max_mensajes: int = 6) -> None:
        self.sistema = {"role": "system", "content": sistema}
        self.max_mensajes = max_mensajes
        self.mensajes: list[dict[str, Any]] = []

    def agregar(self, rol: str, contenido: str) -> None:
        self.mensajes.append({"role": rol, "content": contenido})

    def contexto(self) -> list[dict[str, Any]]:
        """Sistema + últimos ``max_mensajes``. Si el primero de la ventana es de rol ``assistant``,
        se descarta para que el contexto empiece siempre por un mensaje del usuario."""
        ventana = self.mensajes[-self.max_mensajes:] if self.max_mensajes > 0 else []
        while ventana and ventana[0]["role"] == "assistant":
            ventana = ventana[1:]
        return [self.sistema, *ventana]


class MemoriaResumen(MemoriaVentana):
    """Cuando el historial supera ``umbral_tokens``, resume con el LLM todo menos los ``conservar`` últimos
    mensajes y guarda el resumen, que se añade al mensaje de sistema."""

    def __init__(self, sistema: str, umbral_tokens: int = 800, conservar: int = 4) -> None:
        super().__init__(sistema, max_mensajes=10_000)
        self.umbral_tokens, self.conservar = umbral_tokens, conservar
        self.resumen = ""

    def compactar(self) -> bool:
        """Si hace falta, resume y recorta. Devuelve True si ha compactado.

        El prompt de resumen incluye el resumen anterior (si lo hay) y los mensajes antiguos
        como líneas «rol: contenido». El nuevo resumen sustituye al anterior.
        """
        corte = len(self.mensajes) - self.conservar
        if corte <= 0 or tokens_aproximados(self.mensajes) <= self.umbral_tokens:
            return False
        # contexto() descarta los mensajes del asistente que abren la ventana: se resumen para no perderlos.
        while corte < len(self.mensajes) and self.mensajes[corte]["role"] == "assistant":
            corte += 1
        partes = []
        if self.resumen:
            partes.append(f"Resumen anterior:\n{self.resumen}")
        partes.append("Mensajes:\n" + "\n".join(f"{m['role']}: {m['content']}" for m in self.mensajes[:corte]))
        resumen = llm.chat(
            "\n\n".join(partes),
            sistema=("Resume la conversación en un máximo de cinco frases. Conserva nombres, cifras, decisiones y datos "
                     "pendientes, integra el resumen anterior si lo hay y no añadas nada que no aparezca."),
            temperatura=0,
        )
        if not resumen:  # sin resumen no se recorta: se perdería la conversación
            return False
        self.resumen = resumen
        self.mensajes = self.mensajes[corte:]
        return True

    def contexto(self) -> list[dict[str, Any]]:
        """Como la ventana, pero con «Resumen de la conversación anterior: …» al final del mensaje de sistema."""
        sistema, *ventana = super().contexto()
        if self.resumen:
            sistema = {**sistema, "content": f"{sistema['content']}\n\nResumen de la conversación anterior: {self.resumen}"}
        return [sistema, *ventana]


@dataclass
class EstadoPeticion:
    """Estado estructurado de una petición de entorno (memoria de trabajo del agente InfraPilot)."""

    proyecto: str | None = None
    entorno: str | None = None
    centro_coste: str | None = None
    recursos: list[str] = field(default_factory=list)
    aprobada: bool = False

    OBLIGATORIOS = ("proyecto", "entorno", "centro_coste", "recursos")

    def faltan(self) -> list[str]:
        """Campos obligatorios vacíos (None, "" o lista vacía), en el orden de ``OBLIGATORIOS``."""
        return [campo for campo in self.OBLIGATORIOS if not getattr(self, campo)]

    def actualizar(self, **datos: Any) -> list[str]:
        """Actualiza solo los campos conocidos con valores no vacíos y devuelve los nombres actualizados.
        ``entorno`` solo admite «dev», «pre» o «pro» (si no, ``ValueError``). Los recursos se añaden
        a los existentes sin duplicar."""
        conocidos = {f.name for f in fields(self)}
        datos = {k: v.strip() if isinstance(v, str) else v for k, v in datos.items()}
        validos = {k: v for k, v in datos.items() if k in conocidos and v not in (None, "", [], ())}
        # Se valida antes de asignar nada para no dejar el estado a medias.
        if "entorno" in validos and validos["entorno"] not in ("dev", "pre", "pro"):
            raise ValueError(f"Entorno no válido: {validos['entorno']!r} (usa dev, pre o pro)")
        for campo, valor in validos.items():
            if campo == "recursos":
                nuevos = [valor] if isinstance(valor, str) else valor
                self.recursos = list(dict.fromkeys([*self.recursos, *nuevos]))
            else:
                setattr(self, campo, valor)
        return list(validos)

    def como_texto(self) -> str:
        """Resumen para el prompt: «proyecto=faro · entorno=pre · centro_coste=? · recursos=vm_linux, red_base · aprobada=no»."""
        return " · ".join([
            f"proyecto={self.proyecto or '?'}",
            f"entorno={self.entorno or '?'}",
            f"centro_coste={self.centro_coste or '?'}",
            f"recursos={', '.join(self.recursos) or '?'}",
            f"aprobada={'sí' if self.aprobada else 'no'}",
        ])
