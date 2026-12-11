"""Búsqueda semántica y léxica configurable sobre Chroma para InfraPilot."""

from __future__ import annotations

import re
import unicodedata

import chromadb
from rank_bm25 import BM25Okapi

import entorno  # configura sys.path y proporciona la raíz del proyecto
from comun import llm
from comun.documentos import CARPETA_DOCUMENTOS, Trozo, cargar_trozos

CHROMA_PATH = entorno.RAIZ_PROYECTO / "indices" / "chroma"
NOMBRE_COLECCION = "infrapilot"
ESTRATEGIA = "semantica"
RRF_K = 60
CANDIDATOS = 20
TAMANO_LOTE = 64

FUENTES = (
    "02_politica_seguridad_informacion.md",
    "03_politica_uso_ia.md",
    "06_politica_infraestructura_cloud.md",
    "08_procedimiento_gestion_cambios.md",
    "10_procedimiento_incidencias.md",
)
FILTRO_SEGURIDAD_E_IA = (
    "02_politica_seguridad_informacion.md",
    "03_politica_uso_ia.md",
)
FILTRO_OPERACIONES = (
    "08_procedimiento_gestion_cambios.md",
    "10_procedimiento_incidencias.md",
)
FILTRO_NORMATIVA = (
    "02_politica_seguridad_informacion.md",
    "03_politica_uso_ia.md",
    "06_politica_infraestructura_cloud.md",
    "08_procedimiento_gestion_cambios.md",
    "10_procedimiento_incidencias.md",
)

_MARCADOR_ENYE = "\ue000"
_PALABRAS_VACIAS = set(
    """a al algo como con de del el en es esta este la las lo los mas me mi muy no o para pero por
    que se si sin sobre su sus te tu un una uno y ya cual cuales cuando cuanto cuantos cuantas donde
    hay puedo tengo""".split()
)


def _tokenizar(texto: str) -> list[str]:
    texto = texto.lower().replace("ñ", _MARCADOR_ENYE)
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(caracter for caracter in texto if unicodedata.category(caracter) != "Mn")
    texto = texto.replace(_MARCADOR_ENYE, "ñ")
    tokens = re.findall(r"[\w]+(?:[.-][\w]+)*", texto)
    return [
        token
        for token in (token.strip(".-") for token in tokens)
        if len(token) > 1 and token not in _PALABRAS_VACIAS
    ]


def _crear_coleccion():
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_PATH)).get_or_create_collection(
        name=NOMBRE_COLECCION,
        embedding_function=None,
        metadata={"hnsw:space": "cosine"},
    )


def _cargar_trozos_infrapilot() -> list[Trozo]:
    faltantes = [nombre for nombre in FUENTES if not (CARPETA_DOCUMENTOS / nombre).is_file()]
    if faltantes:
        raise FileNotFoundError(f"No se encuentran fuentes de InfraPilot: {', '.join(faltantes)}")
    return [trozo for trozo in cargar_trozos(CARPETA_DOCUMENTOS) if trozo.documento in FUENTES]


def _indexar(coleccion, trozos: list[Trozo]) -> None:
    if not trozos:
        return

    ids = [trozo.id for trozo in trozos]
    existentes = set(coleccion.get(ids=ids, include=["metadatas"])["ids"])
    pendientes = [trozo for trozo in trozos if trozo.id not in existentes]

    for inicio in range(0, len(pendientes), TAMANO_LOTE):
        lote = pendientes[inicio : inicio + TAMANO_LOTE]
        coleccion.upsert(
            ids=[trozo.id for trozo in lote],
            documents=[trozo.texto for trozo in lote],
            embeddings=llm.embeddings([trozo.texto for trozo in lote]),
            metadatas=[
                {
                    "documento": trozo.documento,
                    "seccion": trozo.seccion,
                    "codigo": trozo.metadatos.get("codigo", ""),
                    "clasificacion": trozo.metadatos.get("clasificacion", ""),
                }
                for trozo in lote
            ],
        )


def _obtener_registros(coleccion, documentos: list[str] | None) -> list[dict]:
    opciones = {"include": ["documents", "metadatas"]}
    if documentos is not None:
        opciones["where"] = {"documento": {"$in": documentos}}
    resultado = coleccion.get(**opciones)
    registros = []
    for indice, identificador in enumerate(resultado["ids"]):
        texto = resultado["documents"][indice]
        metadatos = resultado["metadatas"][indice]
        if texto is None or metadatos is None:
            raise RuntimeError(f"El fragmento {identificador} no tiene texto o metadatos")
        registros.append({"id": identificador, "texto": texto, "metadatos": metadatos})
    return registros


def _ranking_bm25(registros: list[dict], pregunta: str, limite: int) -> tuple[list[str], dict[str, float]]:
    if not registros:
        return [], {}
    tokens_pregunta = _tokenizar(pregunta)
    if not tokens_pregunta:
        return [], {}

    modelo = BM25Okapi([_tokenizar(registro["texto"]) for registro in registros])
    puntuaciones = modelo.get_scores(tokens_pregunta)
    ordenados = sorted(
        (
            (registro["id"], float(puntuacion))
            for registro, puntuacion in zip(registros, puntuaciones)
            if puntuacion > 0
        ),
        key=lambda par: -par[1],
    )[:limite]
    return [identificador for identificador, _ in ordenados], dict(ordenados)


def _fusionar_rrf(rankings: list[list[str]]) -> tuple[list[str], dict[str, float]]:
    puntuaciones: dict[str, float] = {}
    orden_primera_aparicion: dict[str, int] = {}
    for ranking in rankings:
        for posicion, identificador in enumerate(ranking, start=1):
            orden_primera_aparicion.setdefault(identificador, len(orden_primera_aparicion))
            puntuaciones[identificador] = puntuaciones.get(identificador, 0.0) + 1 / (RRF_K + posicion)

    ordenados = sorted(
        puntuaciones,
        key=lambda identificador: (-puntuaciones[identificador], orden_primera_aparicion[identificador]),
    )
    return ordenados, puntuaciones


def buscar(
    pregunta: str,
    k: int = 3,
    documentos: list[str] | None = None,
) -> list[dict]:
    """Recupera fragmentos mediante BM25, semántica o fusión RRF."""
    if k <= 0 or documentos == []:
        return []
    if ESTRATEGIA not in {"bm25", "semantica", "hibrida"}:
        raise ValueError(f"Estrategia de búsqueda no reconocida: {ESTRATEGIA}")
    documentos_activos = [fuente for fuente in FUENTES if documentos is None or fuente in documentos]
    if not documentos_activos:
        return []

    trozos = _cargar_trozos_infrapilot()
    coleccion = _crear_coleccion()
    _indexar(coleccion, trozos)
    registros = _obtener_registros(coleccion, documentos_activos)
    if not registros:
        return []

    limite = min(max(CANDIDATOS, k), len(registros))
    ranking_bm25, puntuaciones_bm25 = _ranking_bm25(registros, pregunta, limite)

    ranking_semantico: list[str] = []
    puntuaciones_semanticas: dict[str, float] = {}
    if ESTRATEGIA in {"semantica", "hibrida"}:
        opciones = {
            "query_embeddings": [llm.embeddings(pregunta)[0]],
            "n_results": limite,
            "include": ["distances"],
        }
        opciones["where"] = {"documento": {"$in": documentos_activos}}
        resultado = coleccion.query(**opciones)
        ranking_semantico = resultado["ids"][0]
        puntuaciones_semanticas = {
            identificador: 1.0 - float(distancia)
            for identificador, distancia in zip(ranking_semantico, resultado["distances"][0])
        }

    if ESTRATEGIA == "bm25":
        ids_ordenados, puntuaciones = ranking_bm25, puntuaciones_bm25
    elif ESTRATEGIA == "semantica":
        ids_ordenados, puntuaciones = ranking_semantico, puntuaciones_semanticas
    else:
        ids_ordenados, puntuaciones = _fusionar_rrf([ranking_bm25, ranking_semantico])

    por_id = {registro["id"]: registro for registro in registros}
    resultados = []
    for identificador in ids_ordenados[:k]:
        registro = por_id[identificador]
        metadatos = registro["metadatos"]
        fuente = metadatos["documento"]
        seccion = metadatos["seccion"]
        resultados.append(
            {
                "fuente": fuente,
                "seccion": seccion,
                "referencia": f"{fuente} › {seccion}",
                "puntuacion": round(puntuaciones[identificador], 6),
                "texto": registro["texto"],
            }
        )
    return resultados
