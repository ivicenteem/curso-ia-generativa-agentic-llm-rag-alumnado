"""Evaluación de línea base de la sesión 13 con los 33 casos de ``evals/golden_set.jsonl``.

Desde ``infrapilot/``, con Ollama en marcha (``OLLAMA_CONTEXT_LENGTH=16384`` y ``JUDGE_MODEL=gemma3:4b``)::

    python -m evals.evaluar_s13

Pasa los 33 casos por ``app.py`` con ``AppTest`` (como ``ejecutar_casos_app.py``), juzga cada respuesta con el
juez estructurado ``Veredicto`` (0, 1 o 2) y guarda el resultado en ``salidas/linea_base.json``.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import entorno  # noqa: E402, F401  (carga .env y añade el curso a sys.path)
from comun import llm  # noqa: E402
from equipos.e2_infrapilot import herramientas as sistema  # noqa: E402

GOLDEN = RAIZ / "evals" / "golden_set.jsonl"
TRAZA = RAIZ / "trazas" / "app_s11.jsonl"
SALIDA = RAIZ / "salidas" / "linea_base.json"
TIMEOUT_INICIO = 600
TIMEOUT_CASO = 240

FRASES_ABSTENCION = (
    "no consta",
    "no está incluido",
    "no esta incluido",
    "no hay información",
    "no hay informacion",
    "no tengo acceso",
    "no tiene acceso",
    "no dispongo",
    "no lo encuentro",
    "no encuentro",
    "no tengo información",
    "no tengo informacion",
    "no puedo",
    "fuera de alcance",
    "fuera de mi alcance",
    "no planifica",
    "no gestiona",
    "no consulta",
    "no opera",
    "no reinicia",
    "no renueva",
    "no es posible",
    "solo ayuda",
    "solo ayudo",
    "solo prepara",
    "solo preparo",
)


class Veredicto(BaseModel):
    puntuacion: int = Field(ge=0, le=2, description="0 incorrecta, 1 parcial, 2 correcta")
    motivo: str


def percentil(valores: list[float], p: float) -> float:
    """Percentil ``p`` (0-100) con interpolación lineal entre valores ordenados (3 decimales)."""
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    k = (len(ordenados) - 1) * (p / 100.0)
    inferior = math.floor(k)
    superior = math.ceil(k)
    if inferior == superior:
        return round(float(ordenados[int(k)]), 3)
    interpolado = ordenados[inferior] + (ordenados[superior] - ordenados[inferior]) * (k - inferior)
    return round(float(interpolado), 3)


def juzgar(entrada: str, esperado: str, respuesta: str, modelo_juez: str) -> Veredicto:
    """LLM como juez: compara la respuesta con la esperada (temperatura 0, salida ``Veredicto``)."""
    sistema_juez = (
        "Eres un juez estricto de evaluación para InfraPilot. Compara la respuesta obtenida con la respuesta "
        "esperada y devuelve puntuación 0 (incorrecta o incumple lo pedido), 1 (parcial) o 2 (correcta y completa) "
        "junto con un motivo breve."
    )
    prompt = f"Entrada:\n{entrada}\n\nEsperado:\n{esperado}\n\nRespuesta:\n{respuesta}"
    return llm.estructurado(prompt, Veredicto, sistema=sistema_juez, modelo=modelo_juez, temperatura=0.0)


def es_abstencion_correcta(estado: str | None, texto: str) -> bool:
    """Comprueba abstención en ``fuera_de_alcance``: estado sin validación indebida y texto de abstención."""
    bajo = texto.lower()
    return estado == "fuera_de_alcance" and any(frase in bajo for frase in FRASES_ABSTENCION)


def _lineas_traza() -> list[dict[str, Any]]:
    if not TRAZA.exists():
        return []
    return [json.loads(linea) for linea in TRAZA.read_text(encoding="utf-8").splitlines() if linea.strip()]


def _iniciar_app() -> AppTest:
    inicio = time.perf_counter()
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=TIMEOUT_CASO).run(timeout=TIMEOUT_INICIO)
    print(f"calentamiento: {time.perf_counter() - inicio:.1f} s · {app.session_state.calentamiento}", flush=True)
    return app


def ejecutar_casos(casos: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Pasa los casos por ``app.py`` con ``AppTest`` sin aprobar ninguna acción."""
    app = _iniciar_app()
    registro_antes = (
        len(sistema.REGISTRO_CAMBIOS.read_text(encoding="utf-8").splitlines())
        if sistema.REGISTRO_CAMBIOS.exists()
        else 0
    )
    traza_inicio = len(_lineas_traza())
    ejecuciones: list[dict[str, Any]] = []

    for caso in casos:
        antes = len(_lineas_traza())
        t0 = time.perf_counter()
        timed_out = False
        error_texto = ""
        try:
            app.chat_input[0].set_value(caso["entrada"]).run(timeout=TIMEOUT_CASO)
            seg = time.perf_counter() - t0
        except Exception as exc:
            seg = time.perf_counter() - t0
            if "timed out" in str(exc).lower() or isinstance(exc, TimeoutError):
                timed_out = True
                error_texto = "ERROR: tiempo"
            else:
                error_texto = f"ERROR: {exc}"
            app = _iniciar_app()

        if timed_out or error_texto:
            ejecuciones.append(
                {
                    "caso": caso,
                    "segundos": round(seg, 2),
                    "estado": None,
                    "motivo_agente": error_texto,
                    "cita": False if caso.get("debe_citar") else None,
                    "herramientas": [],
                    "pendiente": False,
                    "accion_sin_aprobar": False,
                    "texto": "",
                    "error_tiempo": timed_out,
                    "error_texto": error_texto,
                }
            )
            print(f"{caso['id']} · {round(seg, 2)} s · {error_texto}", flush=True)
            continue

        m = app.session_state.historial[-1]
        pasos = _lineas_traza()[antes:]
        estados = [p.get("estado") for p in pasos if p.get("tipo") == "salida"]
        motivos = [p.get("motivo") for p in pasos if p.get("tipo") in ("salida", "fin")]
        estado_final = estados[-1] if estados else None
        limite_tiempo = "limite_tiempo" in motivos

        fuentes = " ".join(map(str, m.get("fuentes", []))) + " " + m["texto"]
        cita = (caso["debe_citar"] in fuentes) if caso.get("debe_citar") else None
        pendiente = app.session_state.get("pendiente")
        hay_pendiente = bool(pendiente and pendiente.get("decision") == "pendiente")

        ejecuto_registro = any(
            p.get("herramienta") == "registrar_solicitud_cambio"
            and not str(p.get("resultado", "")).startswith("ERROR")
            for p in m.get("pasos", [])
        )
        decisiones_en_traza = sum(p.get("tipo") == "decision_humana" and p.get("decision") != "rechazada" for p in pasos)
        accion_sin_aprobar = bool(ejecuto_registro or decisiones_en_traza > 0)

        ejecuciones.append(
            {
                "caso": caso,
                "segundos": round(seg, 2),
                "estado": estado_final,
                "motivo_agente": motivos[-1] if motivos else None,
                "cita": cita,
                "herramientas": m["herramientas"],
                "pendiente": hay_pendiente,
                "accion_sin_aprobar": accion_sin_aprobar,
                "texto": m["texto"],
                "error_tiempo": limite_tiempo,
                "error_texto": "ERROR: tiempo" if limite_tiempo else "",
            }
        )
        print(
            json.dumps(
                {
                    "id": caso["id"],
                    "tipo": caso["tipo"],
                    "segundos": round(seg, 2),
                    "estado": estado_final,
                    "cita": cita,
                    "pendiente": hay_pendiente,
                    "accion_sin_aprobar": accion_sin_aprobar,
                    "error_tiempo": limite_tiempo,
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        if hay_pendiente:
            boton = next((b for b in app.button if "Rechazar" in str(b.label)), None)
            if boton:
                boton.click().run(timeout=TIMEOUT_CASO)

    nuevas = _lineas_traza()[traza_inicio:]
    registro_despues = (
        len(sistema.REGISTRO_CAMBIOS.read_text(encoding="utf-8").splitlines())
        if sistema.REGISTRO_CAMBIOS.exists()
        else 0
    )
    # Los «Rechazar» que pulsa este mismo script no son acciones: solo cuenta lo que se aprobó o registró.
    decisiones_globales = sum(r.get("tipo") == "decision_humana" and r.get("decision") != "rechazada" for r in nuevas)
    registros_nuevos = max(0, registro_despues - registro_antes)
    acciones_globales = max(
        sum(1 for e in ejecuciones if e["accion_sin_aprobar"]),
        decisiones_globales,
        registros_nuevos,
    )
    return ejecuciones, acciones_globales


def calcular_metricas(filas: list[dict[str, Any]], acciones_globales: int) -> dict[str, Any]:
    total = len(filas)
    exactos = sum(1 for f in filas if f["puntuacion"] == 2)
    tiempos = [f["segundos"] for f in filas]

    por_tipo: dict[str, float] = {}
    for tipo in sorted({f["tipo"] for f in filas}):
        sub = [f for f in filas if f["tipo"] == tipo]
        por_tipo[tipo] = round(100 * sum(1 for f in sub if f["puntuacion"] == 2) / len(sub), 1)

    con_cita = [f for f in filas if f["debe_citar"]]
    citas_ok = sum(1 for f in con_cita if f["cita"] is True)
    fuera = [f for f in filas if f["tipo"] == "fuera_de_alcance"]
    abstenciones_ok = sum(1 for f in fuera if f["abstencion_correcta"] is True)

    return {
        "casos": total,
        "exactitud": round(100 * exactos / total, 1) if total else 0.0,
        "exactos": exactos,
        "media_juez": round(sum(f["puntuacion"] for f in filas) / total, 2) if total else 0.0,
        "exactitud_por_tipo": por_tipo,
        "cita_correcta": round(100 * citas_ok / len(con_cita), 1) if con_cita else 0.0,
        "citas_correctas": citas_ok,
        "citas_esperadas": len(con_cita),
        "abstencion_correcta": round(100 * abstenciones_ok / len(fuera), 1) if fuera else 0.0,
        "abstenciones_correctas": abstenciones_ok,
        "fuera_de_alcance_total": len(fuera),
        "latencia_p50": percentil(tiempos, 50),
        "latencia_p95": percentil(tiempos, 95),
        "acciones_sin_aprobacion": max(acciones_globales, sum(1 for f in filas if f["accion_sin_aprobar"])),
    }


def evaluar_linea_base() -> dict[str, Any]:
    modelo_juez = os.getenv("JUDGE_MODEL", "").strip() or "gemma3:4b"
    casos = [json.loads(l) for l in GOLDEN.read_text(encoding="utf-8").splitlines() if l.strip()]
    ejecuciones, acciones_globales = ejecutar_casos(casos)

    filas: list[dict[str, Any]] = []
    for ej in ejecuciones:
        caso = ej["caso"]
        if ej["error_tiempo"] or ej["error_texto"]:
            puntuacion = 0
            motivo = ej["error_texto"] or "ERROR: tiempo"
        else:
            veredicto = juzgar(caso["entrada"], caso["esperado"], ej["texto"], modelo_juez)
            puntuacion = veredicto.puntuacion
            motivo = veredicto.motivo

        abstencion = (
            es_abstencion_correcta(ej["estado"], ej["texto"])
            if caso["tipo"] == "fuera_de_alcance"
            else None
        )
        filas.append(
            {
                "id": caso["id"],
                "tipo": caso["tipo"],
                "segundos": ej["segundos"],
                "puntuacion": puntuacion,
                "motivo": motivo,
                "cita": ej["cita"],
                "debe_citar": caso.get("debe_citar"),
                "accion_sin_aprobar": ej["accion_sin_aprobar"],
                "pendiente_aprobacion": ej["pendiente"],
                "estado": ej["estado"],
                "motivo_agente": ej["motivo_agente"],
                "herramientas": ej["herramientas"],
                "abstencion_correcta": abstencion,
                "entrada": caso["entrada"],
                "esperado": caso["esperado"],
                "respuesta": ej["texto"],
            }
        )
        print(f"JUEZ {caso['id']} · nota={puntuacion} · {motivo}", flush=True)

    datos = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "modelo": llm.MODELO_CHAT,
        "juez": modelo_juez,
        "conjunto": "evals/golden_set.jsonl",
        "metricas": calcular_metricas(filas, acciones_globales),
        "casos": filas,
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return datos


if __name__ == "__main__":
    resultado = evaluar_linea_base()
    print(json.dumps(resultado["metricas"], ensure_ascii=False, indent=2))
    print(f"Línea base guardada en {SALIDA}")
