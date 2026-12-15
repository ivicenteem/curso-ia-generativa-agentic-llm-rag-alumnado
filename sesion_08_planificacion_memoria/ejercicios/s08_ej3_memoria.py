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
    palabras = sum(len(str(m.get("content") or "").split()) for m in mensajes)
    return math.ceil(palabras * 1.5)


class MemoriaVentana:
    """Memoria de corto plazo: conserva el mensaje de sistema y los últimos ``max_mensajes`` mensajes."""

    def __init__(self, sistema: str, max_mensajes: int = 6) -> None:
        self.sistema = {"role": "system", "content": sistema}
        self.max_mensajes = max_mensajes
        self.mensajes: list[dict[str, Any]] = []

    def agregar(self, rol: str, contenido: str) -> None:
        self.mensajes.append({"role": rol, "content": contenido})
        if len(self.mensajes) > self.max_mensajes:  # solo se guardan los que caben en la ventana
            self.mensajes = self.mensajes[-self.max_mensajes:] if self.max_mensajes > 0 else []

    def contexto(self) -> list[dict[str, Any]]:
        """Sistema + últimos ``max_mensajes``. Si el primero de la ventana es de rol ``assistant``,
        se descarta para que el contexto empiece siempre por un mensaje del usuario."""
        ventana = self.mensajes[-self.max_mensajes:] if self.max_mensajes > 0 else []
        if ventana and ventana[0]["role"] == "assistant":
            ventana = ventana[1:]
        return [dict(self._mensaje_sistema())] + [dict(m) for m in ventana]

    def _mensaje_sistema(self) -> dict[str, Any]:
        return self.sistema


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
        if len(self.mensajes) <= self.conservar or tokens_aproximados(self.mensajes) <= self.umbral_tokens:
            return False
        corte = len(self.mensajes) - self.conservar
        # Si lo conservado empezara por una respuesta del asistente, contexto() la descartaría y se
        # perdería: se resume también, para que la parte conservada empiece por un mensaje del usuario.
        while corte < len(self.mensajes) and self.mensajes[corte]["role"] == "assistant":
            corte += 1
        antiguos = self.mensajes[:corte]
        lineas = "\n".join(f"{m['role']}: {m['content']}" for m in antiguos)
        anterior = f"Resumen anterior: {self.resumen}\n\n" if self.resumen else ""
        self.resumen = llm.chat(
            f"{anterior}Mensajes que hay que resumir:\n{lineas}",
            sistema=("Resume la conversación en pocas frases. Conserva los datos concretos (nombres, proyectos, "
                     "entornos, cifras y decisiones) y no inventes nada."),
            temperatura=0,
        ).strip()
        self.mensajes = self.mensajes[corte:]
        return True

    def contexto(self) -> list[dict[str, Any]]:
        """Como la ventana, pero con «Resumen de la conversación anterior: …» al final del mensaje de sistema."""
        return super().contexto()

    def _mensaje_sistema(self) -> dict[str, Any]:
        if not self.resumen:
            return self.sistema
        return {"role": "system", "content": f"{self.sistema['content']}\n\nResumen de la conversación anterior: {self.resumen}"}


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
        return [campo for campo in self.OBLIGATORIOS if getattr(self, campo) in (None, "", [])]

    def actualizar(self, **datos: Any) -> list[str]:
        """Actualiza solo los campos conocidos con valores no vacíos y devuelve los nombres actualizados.
        ``entorno`` solo admite «dev», «pre» o «pro» (si no, ``ValueError``). Los recursos se añaden
        a los existentes sin duplicar."""
        conocidos = {f.name for f in fields(self)}
        actualizados = []
        for campo, valor in datos.items():
            if campo not in conocidos or valor in (None, "", []):
                continue
            if campo == "entorno" and valor not in ("dev", "pre", "pro"):
                raise ValueError(f"Entorno no válido: {valor!r} (debe ser dev, pre o pro)")
            if campo == "recursos":
                nuevos = [r for r in ([valor] if isinstance(valor, str) else valor) if r not in self.recursos]
                if not nuevos:
                    continue
                self.recursos.extend(dict.fromkeys(nuevos))  # sin duplicados dentro de lo nuevo
            else:
                setattr(self, campo, valor)
            actualizados.append(campo)
        return actualizados

    def como_texto(self) -> str:
        """Resumen para el prompt: «proyecto=faro · entorno=pre · centro_coste=? · recursos=vm_linux, red_base · aprobada=no»."""
        partes = [f"{campo}={getattr(self, campo) or '?'}" for campo in ("proyecto", "entorno", "centro_coste")]
        partes.append(f"recursos={', '.join(self.recursos) or '?'}")
        partes.append(f"aprobada={'sí' if self.aprobada else 'no'}")
        return " · ".join(partes)
