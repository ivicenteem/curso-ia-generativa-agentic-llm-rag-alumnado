"""Comprobaciones deterministas y juez para solicitudes de cambio de InfraPilot."""

from __future__ import annotations

import csv
import json
import math
import os
import random
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from time import perf_counter
from typing import Any

from pydantic import BaseModel, Field

import entorno  # noqa: F401  (carga el .env y configura sys.path)
from comun import llm
from documental.modelo import CARPETA_SALIDAS, SolicitudCAB, cargar, huella
from documental.trazabilidad import NO_APLICA, normalizar, ventana_propuesta

RUBRICA = Path(__file__).with_name("rubrica_juez.md")
CARPETA_CALIBRACION = Path(__file__).with_name("calibracion")
RUTA_VALIDACION = CARPETA_SALIDAS.parent / "validacion.json"
RUTA_NOTAS_JUEZ = CARPETA_CALIBRACION / "notas_juez.csv"
CANTIDAD_SOLICITUDES = 5
PORCENTAJE_MUESTRA = 20
SEMILLA_MUESTRA = 42
CRITERIOS = ("fidelidad_datos", "no_inventa", "marcha_atras", "claridad_cab")
COLUMNAS_NOTAS = ("id", *CRITERIOS, "comentario")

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
    origen = (
        datos_origen
        if isinstance(datos_origen, str)
        else json.dumps(datos_origen, ensure_ascii=False, separators=(",", ":"))
    )
    documento = json.dumps(
        {"id_entrada": solicitud.id_entrada, "secciones": solicitud.secciones},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    entrada = (
        f"Rúbrica:\n{RUBRICA.read_text(encoding='utf-8')}\n\n"
        f"Datos de origen:\n{origen}\n\n"
        f"Solicitud CAB a evaluar:\n{documento}"
    )
    sistema = (
        "Actúa como revisor del Comité de Cambios. Usa solo los datos de origen y el documento proporcionados. "
        "Compara las afirmaciones materiales del documento con la petición y cada resultado de herramienta; "
        "comprueba especialmente prohibiciones, excepciones, negaciones y a qué recurso o condición se aplican. "
        "No supongas que una sección es correcta por estar presente. Una contradicción material puntúa 0 en "
        "fidelidad; una afirmación concreta sin respaldo puntúa 0 en no_inventa. En fidelidad, cita tanto la "
        "afirmación del documento como el dato de origen incompatible. No declares ausente un dato sin revisar "
        "todos los resultados de origen. Asigna de 0 a 2 por criterio y justifica cada nota con evidencia "
        "concreta; si no hay evidencia, indica que falta."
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


def ejecutar_evaluacion(
    solicitudes: list[SolicitudCAB],
    *,
    ruta_validacion: Path = RUTA_VALIDACION,
    ruta_notas: Path = RUTA_NOTAS_JUEZ,
) -> dict[str, Any]:
    """Ejecuta checks y juez y guarda el informe JSON y las notas CSV del juez."""
    if not solicitudes:
        raise ValueError("No hay solicitudes para validar")

    registros: list[dict[str, Any]] = []
    for solicitud in solicitudes:
        metadatos = solicitud.metadatos
        datos_origen = {"peticion": metadatos.get("peticion"), "resultados": metadatos.get("resultados")}
        resultados = datos_origen["resultados"]
        if not isinstance(datos_origen["peticion"], str) or not isinstance(resultados, dict):
            raise ValueError(f"{solicitud.id_entrada}: faltan metadatos de petición o resultados")
        validacion = resultados.get("validar_peticion")
        coste = resultados.get("estimar_coste")
        if not isinstance(validacion, dict) or not isinstance(coste, (dict, str)):
            raise ValueError(f"{solicitud.id_entrada}: resultados sin validar_peticion o estimar_coste")

        inicio = perf_counter()
        filas = comprobaciones(solicitud, validacion, coste)
        segundos_comprobaciones = perf_counter() - inicio

        inicio = perf_counter()
        juicio = juzgar(solicitud, datos_origen)
        segundos_juez = perf_counter() - inicio
        modelo_juez = llm.ultima_llamada.modelo
        if not modelo_juez:
            raise RuntimeError(f"{solicitud.id_entrada}: no se pudo determinar el modelo que respondió")

        notas = {criterio: getattr(juicio, criterio).puntuacion for criterio in CRITERIOS}
        motivos = {criterio: getattr(juicio, criterio).evidencia.strip() for criterio in CRITERIOS}
        registros.append(
            {
                "id": solicitud.id_entrada,
                "comprobaciones": filas,
                "notas": notas,
                "motivos": motivos,
                "observaciones": juicio.observaciones,
                "puntuacion_total": juicio.puntuacion_total,
                "cumple": juicio.cumple,
                "veredicto": "APTO" if all(f["ok"] for f in filas) and juicio.cumple else "REVISIÓN HUMANA",
                "modelo_juez": modelo_juez,
                "segundos_comprobaciones": round(segundos_comprobaciones, 6),
                "segundos_juez": round(segundos_juez, 3),
            }
        )

    rubrica = RUBRICA.read_text(encoding="utf-8")
    muestra = muestra_revision(
        [registro["id"] for registro in registros],
        PORCENTAJE_MUESTRA,
        semilla=SEMILLA_MUESTRA,
    )
    informe = {
        "fecha_ejecucion": datetime.now().astimezone().isoformat(timespec="seconds"),
        "huella_rubrica": huella(rubrica),
        "muestra_revision": {
            "porcentaje": PORCENTAJE_MUESTRA,
            "semilla": SEMILLA_MUESTRA,
            "ids": muestra,
        },
        "solicitudes": registros,
    }

    ruta_validacion.parent.mkdir(parents=True, exist_ok=True)
    ruta_validacion.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ruta_notas.parent.mkdir(parents=True, exist_ok=True)
    with ruta_notas.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_NOTAS, delimiter=";", lineterminator="\n")
        escritor.writeheader()
        for registro in registros:
            comentario = " | ".join(
                f"{criterio}: {registro['motivos'][criterio]}" for criterio in CRITERIOS
            )
            escritor.writerow({"id": registro["id"], **registro["notas"], "comentario": comentario})
    return informe


def main() -> int:
    archivos = sorted(CARPETA_SALIDAS.glob("*.json"))
    if len(archivos) != CANTIDAD_SOLICITUDES:
        raise ValueError(
            f"Se esperaban {CANTIDAD_SOLICITUDES} solicitudes JSON en {CARPETA_SALIDAS}, "
            f"se encontraron {len(archivos)}"
        )
    solicitudes = [cargar(archivo.stem, CARPETA_SALIDAS) for archivo in archivos]
    informe = ejecutar_evaluacion(solicitudes)
    print(
        f"Juez: {', '.join(sorted({s['modelo_juez'] for s in informe['solicitudes']}))}; "
        f"rubrica {informe['huella_rubrica']}; "
        f"muestra: {', '.join(informe['muestra_revision']['ids'])}; "
        f"-> {RUTA_VALIDACION}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
