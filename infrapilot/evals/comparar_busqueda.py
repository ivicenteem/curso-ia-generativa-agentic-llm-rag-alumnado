"""Comparativa de estrategias de búsqueda para InfraPilot (Práctica 6, paso 2).

Mide cinco configuraciones sobre los 12 documentos de Atlántica con las preguntas de
``evals/preguntas_recuperacion.jsonl``:

1. BM25 (``rank_bm25``) con trozos por secciones de 1500 caracteres.
2. Semántica (``embeddinggemma``) con los mismos trozos.
3. Híbrida: fusión RRF (k = 60) de 1 y 2.
4. Semántica con trozos de 500 caracteres.
5. Variante del equipo: híbrida con trozos «enriquecidos», que anteponen al texto el código del
   documento (``ATL-INF-006``…). El código está en la cabecera y no entra en el texto del trozo.

Métricas por documento (la fuente de cada pregunta): Hit@1, Hit@3, MRR@3, fallos @3 y latencia
media por consulta. Se añade el Hit@3 por sección, más exigente: el documento correcto con la
sección equivocada cuenta como fallo. Para las preguntas sin fuente se imprime la puntuación del primer resultado
(para discutir un umbral de abstención).

Ejecución (desde ``infrapilot/``, con Ollama local y sin tocar el ``.env``)::

    LLM_BASE_URL=http://localhost:11434/v1 EMBED_MODEL=embeddinggemma python -m evals.comparar_busqueda

Guarda el detalle en ``evals/resultados/comparativa_busqueda.json``.

Con ``--documentos 02 03 06 08 10`` mide solo sobre esos documentos (las fuentes del RAG según el
ADR-002) y las preguntas cuya fuente está entre ellos; guarda en ``comparativa_busqueda_02_03_06_08_10.json``.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import time
import unicodedata
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import numpy as np
from rank_bm25 import BM25Okapi

import entorno  # noqa: F401  (carga el .env y configura sys.path)
from comun import llm
from comun.documentos import Trozo, cargar_trozos

CARPETA = Path(__file__).parent
PREGUNTAS = CARPETA / "preguntas_recuperacion.jsonl"
SALIDA = CARPETA / "resultados" / "comparativa_busqueda.json"
K = 3                 # profundidad evaluada (Hit@3, MRR@3)
K_RRF = 60            # constante de Reciprocal Rank Fusion
CANDIDATOS_RRF = 20   # candidatos de cada buscador que entran en la fusión


# ------------------------------------------------------------ Sesión 2: medir
def medir(funcion: Callable[..., Any], *args: Any, **kwargs: Any) -> tuple[Any, float]:
    """Ejecuta ``funcion`` y devuelve ``(resultado, segundos)`` medidos con ``time.perf_counter``."""
    inicio = time.perf_counter()
    resultado = funcion(*args, **kwargs)
    return resultado, time.perf_counter() - inicio


# ------------------------------------------------------------ Sesión 6, ejercicio 2: búsqueda
PALABRAS_VACIAS = set("""a al algo como con de del el en es esta este la las lo los mas me mi muy no o para pero por
que se si sin sobre su sus te tu un una uno y ya cual cuales cuando cuanto cuantos cuantas donde hay puedo tengo""".split())


def tokenizar(texto: str) -> list[str]:
    """Minúsculas, sin tildes (conservando la ñ); separa por todo lo que no sea letra, dígito, punto o
    guion; quita puntos y guiones de los extremos; descarta términos de menos de 2 caracteres y vacíos."""
    texto = texto.lower().replace("ñ", "\0")
    texto = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    texto = texto.replace("\0", "ñ")
    terminos = (t.strip(".-") for t in re.split(r"[^\wñ.\-]+|_", texto))
    return [t for t in terminos if len(t) >= 2 and t not in PALABRAS_VACIAS]


class BuscadorBM25:
    puntuacion = "bm25"

    def __init__(self, trozos: list[Trozo]) -> None:
        self.trozos = trozos
        self.indice = BM25Okapi([tokenizar(t.texto) for t in trozos])

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        puntuaciones = self.indice.get_scores(tokenizar(consulta))
        orden = np.argsort(-puntuaciones, kind="stable")[:k]
        return [(self.trozos[i], float(puntuaciones[i])) for i in orden]


class BuscadorSemantico:
    puntuacion = "coseno"

    def __init__(self, trozos: list[Trozo]) -> None:
        self.trozos = trozos
        matriz = np.array(llm.embeddings([t.texto for t in trozos]), dtype=float)  # una sola llamada
        self.matriz = matriz / np.linalg.norm(matriz, axis=1, keepdims=True)

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        vector = np.array(llm.embeddings(consulta)[0], dtype=float)
        vector /= np.linalg.norm(vector) or 1.0
        similitudes = self.matriz @ vector
        orden = np.argsort(-similitudes, kind="stable")[:k]
        return [(self.trozos[i], float(similitudes[i])) for i in orden]


def fusion_rrf(rankings: list[list[str]], k: int = K_RRF) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion: suma 1 / (k + posición). Empates por orden de primera aparición."""
    puntuaciones: dict[str, float] = {}
    for ranking in rankings:
        for posicion, ident in enumerate(ranking, 1):
            puntuaciones[ident] = puntuaciones.get(ident, 0.0) + 1 / (k + posicion)
    return sorted(puntuaciones.items(), key=lambda par: par[1], reverse=True)  # sorted es estable


class BuscadorHibrido:
    puntuacion = "rrf"

    def __init__(self, lexico: BuscadorBM25, semantico: BuscadorSemantico, candidatos: int = CANDIDATOS_RRF,
                 k_rrf: int = K_RRF) -> None:
        self.lexico, self.semantico, self.candidatos, self.k_rrf = lexico, semantico, candidatos, k_rrf
        self.por_id = {t.id: t for t in lexico.trozos}

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        rankings = [[t.id for t, _ in b.buscar(consulta, self.candidatos)] for b in (self.lexico, self.semantico)]
        return [(self.por_id[i], p) for i, p in fusion_rrf(rankings, self.k_rrf)[:k]]


# ------------------------------------------------------------ Sesión 6, ejercicio 3: métricas
def acierto_en_k(documentos: list[str], relevante: str, k: int) -> bool:
    return relevante in documentos[:k]


def rango_reciproco(documentos: list[str], relevante: str) -> float:
    return 1 / (documentos.index(relevante) + 1) if relevante in documentos else 0.0


def cargar_preguntas(ruta: Path = PREGUNTAS) -> tuple[list[dict], list[dict]]:
    """``(con_fuente, sin_fuente)``."""
    preguntas = [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [p for p in preguntas if p.get("fuente")], [p for p in preguntas if not p.get("fuente")]


# ------------------------------------------------------------ Variante: trozos enriquecidos
def enriquecer(trozos: list[Trozo]) -> list[Trozo]:
    """Antepone el código del documento (``ATL-INF-006``…) al texto de cada trozo."""
    return [replace(t, texto=f"{t.metadatos['codigo']}\n{t.texto}") if t.metadatos.get("codigo") else t
            for t in trozos]


# ------------------------------------------------------------ Evaluación
def _seccion(trozo: Trozo) -> str:
    """Sección sin el sufijo « (1/2)» que añade el troceado cuando la parte por tamaño."""
    return re.sub(r" \(\d+/\d+\)$", "", trozo.seccion)


def _ref(trozo: Trozo) -> str:
    return f"{trozo.documento} › {trozo.seccion}"


def evaluar(nombre: str, buscador: Any, n_trozos: int, segundos_indexado: float,
            con_fuente: list[dict], sin_fuente: list[dict]) -> dict:
    buscador.buscar("consulta de calentamiento", K)  # carga el modelo en Ollama; no se cronometra
    aciertos_1, aciertos_3, rr, latencias, fallos, primeros = [], [], [], [], [], []
    sin_seccion = []  # preguntas cuya sección esperada no está entre los K primeros
    for p in con_fuente:
        resultados, segundos = medir(buscador.buscar, p["pregunta"], K)
        latencias.append(segundos)
        documentos = [t.documento for t, _ in resultados]
        aciertos_1.append(acierto_en_k(documentos, p["fuente"], 1))
        aciertos_3.append(acierto_en_k(documentos, p["fuente"], K))
        rr.append(rango_reciproco(documentos, p["fuente"]))
        if (p["fuente"], p["seccion"]) not in [(t.documento, _seccion(t)) for t, _ in resultados]:
            sin_seccion.append(p["id"])
        primeros.append({"id": p["id"], "acierto@1": aciertos_1[-1], "puntuacion": round(resultados[0][1], 4)})
        if not aciertos_3[-1]:
            fallos.append({
                "id": p["id"],
                "tipo": p.get("tipo"),
                "pregunta": p["pregunta"],
                "esperado": f"{p['fuente']} › {p.get('seccion')}",
                "recuperados": [{"referencia": _ref(t), "puntuacion": round(s, 4)} for t, s in resultados],
            })
    sin = []
    for p in sin_fuente:
        resultados, segundos = medir(buscador.buscar, p["pregunta"], K)
        latencias.append(segundos)
        sin.append({"id": p["id"], "pregunta": p["pregunta"], "primer_resultado": _ref(resultados[0][0]),
                    "puntuacion": round(resultados[0][1], 4)})
    puntuaciones_acierto = [x["puntuacion"] for x in primeros if x["acierto@1"]]
    return {
        "configuracion": nombre,
        "trozos": n_trozos,
        "indexado_s": round(segundos_indexado, 2),
        "hit@1": round(statistics.mean(aciertos_1), 3),
        "hit@3": round(statistics.mean(aciertos_3), 3),
        "mrr@3": round(statistics.mean(rr), 3),
        "hit@3_seccion": round(1 - len(sin_seccion) / len(con_fuente), 3),
        "fallos@3_seccion": sin_seccion,
        "fallos@3": fallos,
        "latencia_media_ms": round(1000 * statistics.mean(latencias), 1),
        "tipo_puntuacion": buscador.puntuacion,
        "primer_resultado_con_fuente": primeros,
        "min_puntuacion_top1_en_aciertos": min(puntuaciones_acierto) if puntuaciones_acierto else None,
        "sin_fuente": sin,
    }


def tabla(resultados: list[dict]) -> str:
    filas = ["| Configuración | Trozos | Hit@1 | Hit@3 | MRR@3 | Fallos @3 | Hit@3 sección | Fallos @3 sección "
             "| Latencia media (ms) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in resultados:
        fallos = ", ".join(f["id"] for f in r["fallos@3"]) or "—"
        filas.append(f"| {r['configuracion']} | {r['trozos']} | {r['hit@1']:.3f} | {r['hit@3']:.3f} | "
                     f"{r['mrr@3']:.3f} | {fallos} | {r['hit@3_seccion']:.3f} | "
                     f"{', '.join(r['fallos@3_seccion']) or '—'} | {r['latencia_media_ms']:.1f} |")
    return "\n".join(filas)


def main() -> None:
    parser = argparse.ArgumentParser(description="Comparativa de estrategias de búsqueda")
    parser.add_argument("--documentos", nargs="+", metavar="NN", default=[],
                        help="prefijos de los documentos que se indexan (por defecto, todos)")
    prefijos = tuple(f"{d}_" for d in parser.parse_args().documentos)

    def del_corpus(documento: str) -> bool:
        return not prefijos or documento.startswith(prefijos)

    con_fuente, sin_fuente = cargar_preguntas()
    excluidas = [p["id"] for p in con_fuente if not del_corpus(p["fuente"])]
    con_fuente = [p for p in con_fuente if del_corpus(p["fuente"])]
    salida = SALIDA.with_stem("_".join([SALIDA.stem, *(p.rstrip("_") for p in prefijos)]))
    print(f"Embeddings: {llm.MODELO_EMBEDDINGS} en {llm.URL_BASE}")
    print(f"{len(con_fuente)} preguntas con fuente · {len(sin_fuente)} sin fuente · k = {K}")
    print(f"Documentos: {', '.join(p.rstrip('_') for p in prefijos) or 'todos'}"
          f" · preguntas excluidas: {', '.join(excluidas) or 'ninguna'}\n")

    trozos_1500, trozos_500 = ([t for t in cargar_trozos(max_caracteres=n) if del_corpus(t.documento)]
                               for n in (1500, 500))
    trozos_enriquecidos = enriquecer(trozos_1500)

    bm25, t_bm25 = medir(BuscadorBM25, trozos_1500)
    semantico, t_sem = medir(BuscadorSemantico, trozos_1500)
    semantico_500, t_sem500 = medir(BuscadorSemantico, trozos_500)
    bm25_enr, t_bm25_enr = medir(BuscadorBM25, trozos_enriquecidos)
    semantico_enr, t_sem_enr = medir(BuscadorSemantico, trozos_enriquecidos)

    configuraciones = [
        ("1. BM25 (secciones de 1500)", bm25, len(trozos_1500), t_bm25),
        ("2. Semántica embeddinggemma (1500)", semantico, len(trozos_1500), t_sem),
        (f"3. Híbrida RRF k={K_RRF} (1500)", BuscadorHibrido(bm25, semantico), len(trozos_1500), t_bm25 + t_sem),
        ("4. Semántica embeddinggemma (500)", semantico_500, len(trozos_500), t_sem500),
        (f"5. Híbrida RRF k={K_RRF} con código del documento", BuscadorHibrido(bm25_enr, semantico_enr),
         len(trozos_enriquecidos), t_bm25_enr + t_sem_enr),
    ]
    resultados = [evaluar(n, b, nt, ti, con_fuente, sin_fuente) for n, b, nt, ti in configuraciones]

    print(tabla(resultados))

    print(f"\n### Fallos @{K}: qué salió en su lugar")
    for r in resultados:
        for f in r["fallos@3"]:
            print(f"- {r['configuracion']} · {f['id']} ({f['tipo']}): esperado {f['esperado']}")
            for x in f["recuperados"]:
                print(f"    {x['puntuacion']:>8}  {x['referencia']}")

    print("\n### Preguntas sin fuente: puntuación del primer resultado")
    print("| Configuración | Tipo de puntuación | " + " | ".join(p["id"] for p in sin_fuente)
          + " | Mínimo top-1 en aciertos con fuente |")
    print("| --- | --- | " + " | ".join("---" for _ in sin_fuente) + " | --- |")
    for r in resultados:
        celdas = " | ".join(f"{s['puntuacion']} ({s['primer_resultado'].split(' › ')[0][:2]})" for s in r["sin_fuente"])
        print(f"| {r['configuracion']} | {r['tipo_puntuacion']} | {celdas} | {r['min_puntuacion_top1_en_aciertos']} |")

    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps({
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "modelo_embeddings": llm.MODELO_EMBEDDINGS,
        "servidor": llm.URL_BASE,
        "documentos": sorted({t.documento for t in trozos_1500}),
        "preguntas_excluidas": excluidas,
        "k": K,
        "k_rrf": K_RRF,
        "candidatos_rrf": CANDIDATOS_RRF,
        "preguntas_con_fuente": len(con_fuente),
        "preguntas_sin_fuente": len(sin_fuente),
        "nota_latencia": "Media por consulta medida con medir() (time.perf_counter), tras una consulta de "
                         "calentamiento no cronometrada; incluye el embedding de la consulta.",
        "resultados": resultados,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nDetalle guardado en {salida.relative_to(CARPETA.parent)}")


if __name__ == "__main__":
    main()
