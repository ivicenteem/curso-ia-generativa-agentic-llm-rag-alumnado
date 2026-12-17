"""Comprobaciones deterministas y juez para solicitudes de cambio de InfraPilot."""

from __future__ import annotations

import json
import math
import os
import random
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from comun import llm
from documental.modelo import SolicitudCAB
from documental.trazabilidad import NO_APLICA, normalizar, ventana_propuesta

RUBRICA = Path(__file__).with_name("rubrica_juez.md")

_IMPORTE = re.compile(
    r"(?<!\w)(?:€\s*)?"
    r"(?:\d{1,3}(?:[ .]\d{3})+(?:[,.]\d{1,2})?|\d+(?:[,.]\d{1,2})?)"
    r"\s*(?:€|EUR)(?:\s*/\s*mes)?",
    re.IGNORECASE,
)
_ETIQUETA_TOTAL = re.compile(
    r"\b(?:total(?:\s+mensual)?(?:\s+estimado)?|coste\s+total|"
    r"coste\s+mensual(?:\s+estimado)?|importe\s+mensual)\b",
    re.IGNORECASE,
)
_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_ACCION_REVERSA = re.compile(
    r"\b(?:revertir|revertimos|revertirá|revertido|deshacer|deshacemos|deshace)\b"
    r".{0,80}\b(?:cambio|despliegue|versión|configuración|terraform|infraestructura)\b"
    r"|\b(?:restaurar|restauramos|restaurará|recuperar|recuperamos)\b"
    r".{0,80}\b(?:estado|configuración|versión|snapshot|copia|backup|datos|base de datos)\b"
    r"|\bvolver(?:emos|á|ía)?\s+a\b.{0,80}\b(?:estado|configuración|versión)\b"
    r".{0,30}\b(?:anterior|previa)\b"
    r"|\b(?:eliminar|retirar|destruir|borrar|desinstalar)\b"
    r".{0,80}\b(?:recursos|módulos|instancias|nodos|infraestructura)\b"
    r".{0,40}\b(?:creados|nuevos|añadidos|desplegados)?\b"
    r"|\bterraform\s+destroy\b"
    r"|\b(?:aplicar|desplegar)\b.{0,80}\b(?:configuración|versión|estado)\b"
    r".{0,30}\b(?:anterior|previa)\b",
    re.IGNORECASE | re.DOTALL,
)
_REVERSA_NEGADA = re.compile(
    r"\bno\s+(?:es\s+)?(?:posible|viable|factible)\b.{0,80}"
    r"\b(?:revertir|deshacer|restaurar|recuperar|volver|rollback|marcha atrás)\b"
    r"|\bno\s+(?:se\s+)?(?:puede|pudo|podemos|podrá|podríamos|permite|permitirá)\b.{0,80}"
    r"\b(?:revertir|deshacer|restaurar|recuperar|volver|rollback|marcha atrás)\b"
    r"|\bno\s+(?:hay|existe)\b.{0,80}"
    r"\b(?:revertir|deshacer|restaurar|recuperar|volver|rollback|marcha atrás)\b",
    re.IGNORECASE | re.DOTALL,
)
_INCUMPLIMIENTO = re.compile(
    r"\bno\s+(?:es\s+)?conforme\b|\bno\s+cumple\b|\bincumpl(?:e|imiento|imientos)\b",
    re.IGNORECASE,
)


class CriterioJuicio(BaseModel):
    puntuacion: int = Field(ge=0, le=2, description="Puntuación del criterio según la rúbrica")
    evidencia: str = Field(description="Evidencia concreta del documento y/o los datos de origen")


class JuicioSolicitud(BaseModel):
    fidelidad_datos: CriterioJuicio
    no_inventa: CriterioJuicio
    marcha_atras: CriterioJuicio
    claridad_cab: CriterioJuicio
    observaciones: list[str] = Field(description="Hallazgos que requieren atención")

    @property
    def puntuacion_total(self) -> int:
        return sum(
            criterio.puntuacion
            for criterio in (
                self.fidelidad_datos,
                self.no_inventa,
                self.marcha_atras,
                self.claridad_cab,
            )
        )

    @property
    def cumple(self) -> bool:
        return (
            self.puntuacion_total >= 6
            and self.fidelidad_datos.puntuacion > 0
            and self.no_inventa.puntuacion > 0
            and self.marcha_atras.puntuacion > 0
        )


def _decimal(valor: Any) -> Decimal | None:
    if valor is None or isinstance(valor, bool):
        return None
    try:
        texto = str(valor).strip()
        texto = re.sub(r"\s*(?:€|EUR)\s*(?:/\s*mes)?", "", texto, flags=re.IGNORECASE)
        texto = re.sub(r"\s*/\s*mes\b", "", texto, flags=re.IGNORECASE).replace(" ", "")
        if "," in texto and "." in texto:
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", ".")
        return Decimal(texto)
    except (InvalidOperation, ValueError):
        return None


def _importe_documentado(solicitud: SolicitudCAB) -> Decimal | None:
    seccion = solicitud.secciones.get("Recursos y coste", "")
    importes: list[Decimal] = []
    for linea in seccion.splitlines():
        if _ETIQUETA_TOTAL.search(linea):
            coincidencia = _IMPORTE.search(linea)
            if coincidencia:
                valor = _decimal(coincidencia.group())
                if valor is not None:
                    importes.append(valor)
    valores = set(importes)
    if len(valores) == 1:
        return importes[0]
    return None


def _hay_total_documentado(solicitud: SolicitudCAB) -> bool:
    seccion = solicitud.secciones.get("Recursos y coste", "")
    return any(
        _ETIQUETA_TOTAL.search(linea) and _IMPORTE.search(linea)
        for linea in seccion.splitlines()
    )


def _comprobar_ventana(solicitud: SolicitudCAB) -> tuple[bool, str]:
    fecha = solicitud.metadatos.get("fecha_registro")
    entorno = solicitud.metadatos.get("entorno")
    if not isinstance(fecha, (str, datetime)) or not isinstance(entorno, str):
        return False, "Faltan fecha_registro o entorno para calcular la ventana."
    try:
        esperada = ventana_propuesta(fecha, entorno)
    except ValueError as error:
        return False, f"No se pudo calcular la ventana: {error}"
    if normalizar(esperada.valor) not in normalizar(solicitud.secciones.get("Ventana propuesta", "")):
        return False, f"La ventana no coincide con la calculada: {esperada.valor}."
    if esperada.valor == NO_APLICA:
        return True, "No aplica fuera de producción."
    return True, f"Coincide con la ventana calculada: {esperada.valor}."


def _check(nombre: str, ok: bool, detalle: str) -> dict[str, Any]:
    return {"comprobacion": nombre, "ok": ok, "detalle": detalle}


def comprobaciones(
    solicitud: SolicitudCAB,
    validacion: dict[str, Any],
    coste: dict[str, Any] | str,
) -> list[dict[str, Any]]:
    """Evalúa estructura, coste, reversibilidad, ventana, responsable y conformidad."""
    faltan = solicitud.secciones_que_faltan()

    total_documento = _importe_documentado(solicitud)
    total_estimado = _decimal(coste.get("total")) if isinstance(coste, dict) else None
    if total_estimado is None:
        coste_ok = not _hay_total_documentado(solicitud)
        detalle_coste = (
            "estimar_coste no devolvió total y el documento no declara un importe total."
            if coste_ok
            else "estimar_coste no devolvió total, pero el documento declara un importe total."
        )
    else:
        coste_ok = total_documento is not None and total_documento == total_estimado
        detalle_coste = (
            f"Documento: {total_documento if total_documento is not None else 'no identificado'}; "
            f"estimar_coste: {total_estimado}."
        )

    marcha_atras = solicitud.secciones.get("Plan de marcha atrás", "")
    reversa_ok = (
        bool(_ACCION_REVERSA.search(marcha_atras))
        and not bool(_REVERSA_NEGADA.search(marcha_atras))
    )

    ventana_ok, detalle_ventana = _comprobar_ventana(solicitud)

    responsable = solicitud.secciones.get("Responsable", "")
    responsable_ok = bool(_EMAIL.search(responsable))

    cumplimiento = solicitud.secciones.get("Cumplimiento", "")
    estado_conforme = validacion.get("conforme")
    if estado_conforme is False:
        cumplimiento_ok = bool(_INCUMPLIMIENTO.search(cumplimiento))
    elif estado_conforme is True:
        cumplimiento_ok = not bool(_INCUMPLIMIENTO.search(cumplimiento))
    else:
        cumplimiento_ok = False

    return [
        _check(
            "secciones_norma",
            not faltan,
            "Faltan o están vacías: " + ", ".join(faltan) if faltan else "Las ocho secciones normativas están completas.",
        ),
        _check(
            "coste_total",
            coste_ok,
            detalle_coste,
        ),
        _check(
            "marcha_atras",
            reversa_ok,
            "Describe una acción inversa reconocible."
            if reversa_ok
            else "No se identifica una acción que revierta el cambio; un plan de despliegue no es un rollback.",
        ),
        _check(
            "ventana",
            ventana_ok,
            detalle_ventana,
        ),
        _check(
            "responsable_email",
            responsable_ok,
            "Se encontró un correo en la sección Responsable."
            if responsable_ok
            else "ATL-INF-006 §4 exige el correo de la persona responsable.",
        ),
        _check(
            "conformidad",
            cumplimiento_ok,
            "El estado de conformidad es coherente con validar_peticion."
            if cumplimiento_ok
            else "La sección Cumplimiento no refleja de forma explícita el estado de validar_peticion.",
        ),
    ]


def _modelo_juez(solicitud: SolicitudCAB) -> str:
    configurado = os.getenv("JUDGE_MODEL", "").strip()
    if configurado:
        return configurado

    redactor = solicitud.metadatos.get("modelo")
    modelo = llm.MODELO_CHAT
    if not redactor or modelo != redactor or llm.es_falso():
        return modelo

    candidatos = [
        nombre
        for nombre in llm.modelos_disponibles()
        if nombre != redactor
        and nombre != llm.MODELO_EMBEDDINGS
        and "embed" not in nombre.casefold()
    ]
    return candidatos[0] if candidatos else modelo


def juzgar(solicitud: SolicitudCAB, datos_origen: str | dict[str, Any] | list[Any]) -> JuicioSolicitud:
    """Pide al juez una evaluación estructurada basada también en los datos de origen."""
    origen = datos_origen if isinstance(datos_origen, str) else json.dumps(datos_origen, ensure_ascii=False, indent=2)
    documento = json.dumps(solicitud.a_dict(), ensure_ascii=False, indent=2, default=str)
    entrada = (
        f"Rúbrica:\n{RUBRICA.read_text(encoding='utf-8')}\n\n"
        f"Datos de origen:\n{origen}\n\n"
        f"Solicitud CAB a evaluar:\n{documento}"
    )
    sistema = (
        "Actúa como revisor del Comité de Cambios. Usa solo los datos de origen y el documento proporcionados. "
        "No supongas que una sección es correcta por estar presente. Asigna una nota de 0 a 2 por criterio y "
        "justifica cada nota con evidencia concreta; si no hay evidencia, indica que falta."
    )
    return llm.estructurado(
        entrada,
        JuicioSolicitud,
        sistema=sistema,
        modelo=_modelo_juez(solicitud),
        temperatura=0,
    )


def muestra_revision(
    elementos: list[str],
    porcentaje: float,
    semilla: int = 42,
    minimo: int = 1,
) -> list[str]:
    """Selecciona una muestra aleatoria reproducible, conserva su orden y no supera el total."""
    cantidad = min(len(elementos), max(minimo, math.ceil(len(elementos) * porcentaje / 100)))
    indices = sorted(random.Random(semilla).sample(range(len(elementos)), cantidad))
    return [elementos[i] for i in indices]
