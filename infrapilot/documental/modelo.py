"""Formato común de la solicitud de cambio que genera el pipeline documental (sesión 12).

Lo usan las tres piezas de documental/:
- generar_solicitud.py (Iñaki): construye la SolicitudCAB a partir de una petición.
- trazabilidad.py (Cris): comprueba que cada Dato aparece en su Fuente.
- validacion.py (Fiorella): comprobaciones deterministas y juez sobre la SolicitudCAB.

Reparto de la sesión 12 (apartado 12.4): la estructura y las cifras salen del código y de las
herramientas; el LLM solo redacta. Por eso cada cifra o dato es un Dato con su Fuente, y lo que
redacta el LLM va en las secciones como texto, con Fuente("llm", <modelo>) si se registra.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
RAIZ_REPO = RAIZ_PROYECTO.parent
DOCUMENTOS = RAIZ_REPO / "datos" / "atlantica" / "documentos"
CARPETA_SALIDAS = RAIZ_PROYECTO / "salidas" / "solicitudes_cab"

NORMA = "08_procedimiento_gestion_cambios.md"

# 08_procedimiento_gestion_cambios.md §2: «Toda solicitud incluye: descripción, motivo, sistemas
# afectados, plan de despliegue, plan de marcha atrás (rollback), pruebas realizadas en
# preproducción, ventana propuesta y responsable.»
SECCIONES_NORMA: tuple[str, ...] = (
    "Descripción",
    "Motivo",
    "Sistemas afectados",
    "Plan de despliegue",
    "Plan de marcha atrás",
    "Pruebas en preproducción",
    "Ventana propuesta",
    "Responsable",
)

# Lo que añade el reto R2 (PRACTICA_12, tabla del reto 1): recursos, coste, cumplimiento y Terraform.
SECCIONES_RETO: tuple[str, ...] = ("Recursos y coste", "Cumplimiento", "Terraform")

# Orden en el documento. Cada sección es un encabezado «## <nombre>».
SECCIONES: tuple[str, ...] = (
    "Descripción",
    "Motivo",
    "Sistemas afectados",
    "Recursos y coste",
    "Cumplimiento",
    "Plan de despliegue",
    "Plan de marcha atrás",
    "Pruebas en preproducción",
    "Ventana propuesta",
    "Responsable",
    "Terraform",
)

METADATOS: tuple[str, ...] = (
    "modelo", "huella_prompt", "fecha_registro", "peticion", "resultados", "entorno", "conforme", "responsable",
)

TipoFuente = Literal["documento", "herramienta", "peticion", "llm"]
TIPOS_FUENTE: tuple[str, ...] = ("documento", "herramienta", "peticion", "llm")


@dataclass(frozen=True)
class Fuente:
    """De dónde sale un dato.

    - documento: referencia = fichero de datos/atlantica/documentos, seccion = «§3».
    - herramienta: referencia = nombre de la herramienta («estimar_coste»), seccion = campo del resultado («total»).
    - peticion: referencia = id de la entrada («E2-04»), seccion = campo extraído («proyecto»).
    - llm: referencia = modelo que redactó el texto. No es una fuente que se pueda comprobar.
    """

    tipo: TipoFuente
    referencia: str
    seccion: str | None = None

    def __post_init__(self) -> None:
        if self.tipo not in TIPOS_FUENTE:
            raise ValueError(f"Tipo de fuente desconocido: {self.tipo!r}. Válidos: {TIPOS_FUENTE}")
        if not self.referencia.strip():
            raise ValueError("Una fuente necesita referencia")

    def __str__(self) -> str:
        return f"{self.referencia} {self.seccion}" if self.seccion else self.referencia


@dataclass(frozen=True)
class Dato:
    """Un dato del documento, con el valor tal como aparece escrito («755 €») y su fuente."""

    clave: str
    valor: str
    fuente: Fuente

    def __post_init__(self) -> None:
        if not self.clave.strip():
            raise ValueError("Un dato necesita clave")


@dataclass
class SolicitudCAB:
    """Solicitud de cambio para el CAB generada a partir de una petición de entorno.

    secciones: nombre de cada sección de SECCIONES → su texto en Markdown, en ese orden.
    texto: el documento completo en Markdown, tal como se guarda.
    metadatos: lo necesario para reproducir y comprobar el documento. generar_solicitud.py rellena
    siempre las claves de METADATOS:
      - modelo, huella_prompt: qué modelo redactó y con qué prompt (huella()).
      - fecha_registro: fecha y hora ISO («2026-12-17T12:40:00»), de la que sale la ventana.
      - peticion: el texto original de la petición, para comprobar los datos con fuente «peticion».
      - resultados: {herramienta: lo que devolvió}, para comprobar los datos con fuente «herramienta».
      - entorno, conforme, responsable.
    """

    id_entrada: str
    secciones: dict[str, str]
    datos: list[Dato]
    texto: str
    metadatos: dict[str, Any] = field(default_factory=dict)

    def dato(self, clave: str) -> Dato | None:
        return next((d for d in self.datos if d.clave == clave), None)

    def secciones_que_faltan(self) -> list[str]:
        """Secciones de la norma que faltan o están vacías."""
        return [s for s in SECCIONES_NORMA if not self.secciones.get(s, "").strip()]

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def desde_dict(cls, datos: dict[str, Any]) -> SolicitudCAB:
        return cls(
            id_entrada=datos["id_entrada"],
            secciones=dict(datos["secciones"]),
            datos=[Dato(d["clave"], d["valor"], Fuente(**d["fuente"])) for d in datos["datos"]],
            texto=datos["texto"],
            metadatos=dict(datos.get("metadatos", {})),
        )


def huella(texto: str) -> str:
    """Huella corta (12 caracteres de SHA-256) para registrar qué prompt o rúbrica se usó."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def guardar(solicitud: SolicitudCAB, carpeta: Path = CARPETA_SALIDAS) -> tuple[Path, Path]:
    """Guarda <id>.md (el documento) y <id>.json (secciones, datos con fuente y metadatos)."""
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_md = carpeta / f"{solicitud.id_entrada}.md"
    ruta_json = carpeta / f"{solicitud.id_entrada}.json"
    ruta_md.write_text(solicitud.texto, encoding="utf-8")
    ruta_json.write_text(json.dumps(solicitud.a_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta_md, ruta_json


def cargar(id_entrada: str, carpeta: Path = CARPETA_SALIDAS) -> SolicitudCAB:
    """Lee una solicitud guardada con guardar()."""
    ruta = carpeta / f"{id_entrada}.json"
    return SolicitudCAB.desde_dict(json.loads(ruta.read_text(encoding="utf-8")))
