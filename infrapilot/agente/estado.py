"""Estado de trabajo de una petición de entorno (sesión 8, ejercicio 3).

Es la memoria de trabajo del agente: qué datos de la petición tiene ya y cuáles
faltan. Se actualiza con los argumentos que el agente pasa a ``validar_peticion``
y se guarda en la traza al terminar, así se ve qué entendió el agente.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ENTORNOS = ("dev", "pre", "pro")


@dataclass
class EstadoPeticion:
    proyecto: str | None = None
    entorno: str | None = None
    centro_coste: str | None = None
    recursos: list[str] = field(default_factory=list)
    conforme: bool | None = None
    coste_total: float | None = None
    validacion: dict[str, Any] | None = None  # última salida de validar_peticion
    peticion: dict[str, Any] | None = None  # última petición validada (para listar los recursos con su coste)
    errores_validacion: list[str] = field(default_factory=list)  # validaciones rechazadas por el código

    OBLIGATORIOS = ("proyecto", "entorno", "centro_coste", "recursos")

    def faltan(self) -> list[str]:
        """Campos obligatorios vacíos, en el orden de ``OBLIGATORIOS``."""
        return [campo for campo in self.OBLIGATORIOS if getattr(self, campo) in (None, "", [])]

    def actualizar(self, **datos: Any) -> list[str]:
        """Actualiza los campos conocidos con valores no vacíos. Valida el entorno antes de tocar nada."""
        if datos.get("entorno") not in (None, "") and datos["entorno"] not in ENTORNOS:
            raise ValueError(f"Entorno no válido: {datos['entorno']} (solo dev, pre o pro)")
        actualizados: list[str] = []
        for campo, valor in datos.items():
            if campo not in self.__dataclass_fields__ or valor in (None, "", []):
                continue
            if campo == "recursos":
                self.recursos = self.recursos + [r for r in valor if r not in self.recursos]
            else:
                setattr(self, campo, valor)
            actualizados.append(campo)
        return actualizados

    def como_texto(self) -> str:
        conforme = "?" if self.conforme is None else ("sí" if self.conforme else "no")
        coste = "?" if self.coste_total is None else f"{self.coste_total:g} €"
        return (f"proyecto={self.proyecto or '?'} · entorno={self.entorno or '?'} · "
                f"centro_coste={self.centro_coste or '?'} · recursos={', '.join(self.recursos) or '?'} · "
                f"conforme={conforme} · coste={coste}")
