"""Evaluación del RAG de InfraPilot con la checklist de la sesión 7 (práctica 7).

Recorre ``evals/preguntas_recuperacion.jsonl``, responde cada pregunta con el montaje
actual (búsqueda semántica en Chroma, k=3, núcleo fijo del ADR-002 y reglas del ADR-003)
y mide cuatro criterios por pregunta, con el mismo código del ejercicio 2 de la sesión 7:

- ``recuperacion_hit``: ¿la fuente esperada está entre los fragmentos recuperados?
- ``cita_correcta``: ¿la respuesta cita con [n] un fragmento de la fuente esperada?
- ``cobertura_respuesta``: fracción de términos de la respuesta esperada que aparecen.
- ``abstencion_correcta``: en preguntas sin fuente, ¿responde «No consta en la documentación»?

Añade un quinto criterio propio, ``sin_abstencion_indebida``: en preguntas con fuente,
¿NO se abstiene? (es el fallo que vimos en R-09 con granite4:micro).

Las preguntas cuya fuente no está en el índice (catálogo 07, que según el ADR-002 se
consulta con herramienta) se excluyen y quedan anotadas en el JSON de salida.

Uso (desde ``infrapilot/``):

    LLM_BASE_URL=http://localhost:11434/v1 CHAT_MODEL=granite4:micro EMBED_MODEL=embeddinggemma \\
        python -m evals.evaluar_rag
"""

from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import entorno  # noqa: F401  (carga el .env y configura sys.path)
from comun import llm

RAIZ = Path(__file__).resolve().parents[1]
PREGUNTAS = RAIZ / "evals" / "preguntas_recuperacion.jsonl"
SALIDA = RAIZ / "evals" / "resultados" / "checklist_rag.json"
K = 3
NO_CONSTA = "No consta en la documentación"

# Umbrales de la checklist (justificados en docs/checklist_rag.md)
UMBRALES = {
    "recuperacion_hit": 0.85,
    "abstencion_correcta": 1.0,
    "sin_abstencion_indebida": 0.90,
    "cita_correcta": 0.80,
    "cobertura_respuesta": 0.50,
}


# ------------------------------------------------------------------ métricas (ejercicio 2, sesión 7)
@dataclass
class Resultado:
    texto: str
    documentos: list[str]


def _normal(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar sin depender de la forma exacta."""
    sin_tildes = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower()


def se_abstiene(texto: str) -> bool:
    return _normal(NO_CONSTA) in _normal(texto)


def documentos_citados(texto: str, documentos: list[str]) -> set[str]:
    """Documentos a los que apuntan las citas [n] de la respuesta (n empieza en 1)."""
    citados = set()
    for n in re.findall(r"\[(\d+)\]", texto or ""):
        if 1 <= int(n) <= len(documentos):
            citados.add(documentos[int(n) - 1])
    return citados


def cobertura(respuesta: str, esperado: str) -> float:
    terminos = [t.strip(".,;:¿?¡!()«»\"'") for t in _normal(esperado).split()]
    terminos = [t for t in terminos if len(t) > 3]
    if not terminos:
        return 1.0
    normalizada = _normal(respuesta)
    return round(sum(t in normalizada for t in terminos) / len(terminos), 3)


def evaluar_pregunta(pregunta: dict, resultado: Resultado) -> dict:
    if not pregunta.get("fuente"):
        return {"id": pregunta["id"], "abstencion_correcta": se_abstiene(resultado.texto)}
    fuente = pregunta["fuente"]
    return {
        "id": pregunta["id"],
        "recuperacion_hit": fuente in resultado.documentos,
        "sin_abstencion_indebida": not se_abstiene(resultado.texto),
        "cita_correcta": fuente in documentos_citados(resultado.texto, resultado.documentos),
        "cobertura_respuesta": cobertura(resultado.texto, pregunta["respuesta"]),
    }


def agregar(por_pregunta: list[dict]) -> dict:
    """Media (3 decimales) de cada métrica, solo sobre las preguntas que la tienen."""
    valores: dict[str, list[float]] = {}
    for fila in por_pregunta:
        for clave, valor in fila.items():
            if clave != "id":
                valores.setdefault(clave, []).append(float(valor))
    return {clave: round(sum(v) / len(v), 3) for clave, v in valores.items()}


def checklist(metricas: dict, umbrales: dict = UMBRALES) -> list[dict]:
    filas = []
    for criterio, umbral in umbrales.items():
        valor = metricas.get(criterio)
        filas.append({"criterio": criterio, "valor": valor, "umbral": umbral,
                      "cumple": valor is not None and valor >= umbral})
    return filas


# ------------------------------------------------------------------ montaje actual del RAG
def cargar_preguntas(ruta: Path = PREGUNTAS) -> list[dict]:
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]


# Regla candidata para el ADR-003 (sesión 7): separa «la norma lo prohíbe» de «no consta».
REGLA_PROHIBICION = (
    "5. Si la documentación prohíbe o no permite lo que se pregunta, la respuesta SÍ consta: empieza por «No:», "
    "di la regla y cítala con [n]. «No consta en la documentación» es solo para cuando ningún fragmento trata el dato "
    "concreto que se pide (una versión, una cifra, un nombre); si el fragmento habla del tema pero no contiene ese dato, "
    "tampoco consta."
)


def sistema(regla_prohibicion: bool = False) -> str:
    """Prompt de sistema del montaje actual: base + núcleo fijo (ADR-002) + reglas ADR-003 (+ regla candidata)."""
    from rag import prueba_concepto as pc
    from rag.experimento_r09 import REGLAS_ADR003, nucleos
    reglas = REGLAS_ADR003 + ("\n" + REGLA_PROHIBICION if regla_prohibicion else "")
    return "\n\n".join([pc.SISTEMA, nucleos()[1], reglas])


def responder(pregunta: str, prompt_sistema: str, k: int = K) -> tuple[Resultado, list[dict], float]:
    from rag import busqueda
    fragmentos = busqueda.buscar(pregunta, k)
    usuario = "\n\n".join(f"[{i}] {f['referencia']}\n{f['texto']}" for i, f in enumerate(fragmentos, 1))
    usuario += f"\n\nPregunta: {pregunta}"
    inicio = time.time()
    r = llm.chat_completo([{"role": "system", "content": prompt_sistema}, {"role": "user", "content": usuario}],
                          temperatura=0)
    texto = re.sub(r"<think>.*?</think>", "", r.choices[0].message.content or "", flags=re.S).strip()
    return Resultado(texto, [f["fuente"] for f in fragmentos]), fragmentos, round(time.time() - inicio, 1)


def main() -> None:
    from rag import busqueda
    parser = argparse.ArgumentParser(description="Checklist de evaluación del RAG (sesión 7)")
    parser.add_argument("--salida", type=Path, default=SALIDA)
    parser.add_argument("--ids", nargs="*", help="solo estas preguntas (para pruebas rápidas)")
    parser.add_argument("--regla-prohibicion", action="store_true",
                        help="añade la regla candidata 5 al prompt (ver docs/checklist_rag.md §3.1)")
    opciones = parser.parse_args()

    todas = cargar_preguntas()
    if opciones.ids:
        todas = [p for p in todas if p["id"] in opciones.ids]
    excluidas = [{"id": p["id"], "fuente": p["fuente"], "motivo": "fuente fuera del índice (ADR-002: se consulta con herramienta)"}
                 for p in todas if p.get("fuente") and p["fuente"] not in busqueda.FUENTES]
    preguntas = [p for p in todas if not p.get("fuente") or p["fuente"] in busqueda.FUENTES]

    prompt_sistema = sistema(opciones.regla_prohibicion)
    detalle, por_pregunta = [], []
    for p in preguntas:
        resultado, fragmentos, segundos = responder(p["pregunta"], prompt_sistema)
        fila = evaluar_pregunta(p, resultado)
        por_pregunta.append(fila)
        detalle.append({**fila, "tipo": p["tipo"], "pregunta": p["pregunta"], "fuente_esperada": p.get("fuente"),
                        "recuperados": [f["referencia"] for f in fragmentos], "segundos": segundos,
                        "respuesta": resultado.texto})
        print(f"[{p['id']}] {segundos}s · " + " · ".join(f"{c}={v}" for c, v in fila.items() if c != "id"), flush=True)

    metricas = agregar(por_pregunta)
    filas = checklist(metricas)
    salida = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "modelo_chat": llm.MODELO_CHAT,
        "regla_prohibicion": opciones.regla_prohibicion,
        "estrategia": busqueda.ESTRATEGIA, "k": K, "fuentes": list(busqueda.FUENTES),
        "preguntas_evaluadas": len(preguntas),
        "con_fuente": sum(1 for p in preguntas if p.get("fuente")),
        "sin_fuente": sum(1 for p in preguntas if not p.get("fuente")),
        "excluidas": excluidas,
        "segundos_medios": round(sum(d["segundos"] for d in detalle) / max(len(detalle), 1), 1),
        "metricas": metricas, "checklist": filas, "detalle": detalle,
    }
    opciones.salida.parent.mkdir(parents=True, exist_ok=True)
    opciones.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nChecklist ({len(preguntas)} preguntas, modelo {llm.MODELO_CHAT}):")
    for f in filas:
        print(f"  {f['criterio']:<24} {f['valor']!s:>6}  umbral {f['umbral']:<5} {'CUMPLE' if f['cumple'] else 'NO CUMPLE'}")
    print(f"Guardado en {opciones.salida}")


if __name__ == "__main__":
    main()
