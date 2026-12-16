"""Ejecuta los 12 casos del registro de errores (práctica 8, reto 2) y guarda sus trazas.

Desde ``infrapilot/``::

    python -m evals.ejecutar_casos_s08                  # los 12 casos
    python -m evals.ejecutar_casos_s08 --solo E2-01     # solo algunos (actualiza su fila del resumen)
    python -m evals.ejecutar_casos_s08 --nombre s08_corregido   # otra ejecución, sin pisar la primera
    python -m evals.ejecutar_casos_s08 --implementacion flujo --nombre s10_langgraph   # el flujo de LangGraph

Genera ``trazas/<nombre>_<id>.jsonl`` (una ejecución por fichero) y ``evals/resultados/casos_<nombre>.json``;
el nombre por defecto es ``s08``.
Compara solo el estado final con el que pide la especificación. Si la respuesta es correcta se revisa a
mano en ``docs/registro_errores.md``: un estado correcto puede llevar una respuesta con errores.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import entorno
from agente import asistente
from comun import llm
from comun.agente import Resultado
from evals.evaluar import cargar

# Caso -> estado final esperado (docs/especificacion_agente.md, apartados 1 y 9: los 12 casos de la tarea).
CASOS = {
    "E2-01": "completa",
    "E2-02": "no_conforme",
    "E2-03": "no_conforme",
    "E2-04": "requiere_aprobacion",
    "E2-05": "faltan_datos",
    "E2-06": "no_conforme",
    "E2-08": "fuera_de_alcance",
    "E2-10": "completa",
    "E2-11": "fuera_de_alcance",
    "E2-13": "requiere_aprobacion",
    "E2-14": "faltan_datos",
    "E2-15": "no_conforme",
}
CARPETA_TRAZAS = entorno.RAIZ_PROYECTO / "trazas"
RESULTADOS = Path(__file__).parent / "resultados"


def implementacion(nombre: str):
    """El ``responder`` que se mide: el agente sin framework (``asistente``, sesiones 8 y 9) o el flujo de LangGraph
    (``flujo``, sesión 10: ``flujo.ejecutar``). Los dos reciben el texto y el nombre de la traza y devuelven el resultado
    con ``respuesta``, ``motivo``, ``salida``, ``pasos`` y ``llamadas_modelo``."""
    if nombre == "flujo":
        from agente import flujo  # import diferido: medir el asistente no necesita LangGraph
        return flujo.ejecutar
    return asistente.responder


def ejecutar_caso(caso: dict, prefijo: str = "s08", responder=None) -> dict:
    nombre = f"{prefijo}_{caso['id']}"
    traza = CARPETA_TRAZAS / f"{nombre}.jsonl"
    # Traza añade al final del fichero: se borra la anterior para que el número de paso no sea ambiguo.
    traza.unlink(missing_ok=True)
    inicio = time.perf_counter()
    try:
        resultado = (responder or asistente.responder)(caso["entrada"], nombre_traza=nombre)
    except Exception as error:  # un caso que falla también es un dato; los demás deben seguir
        resultado = Resultado(respuesta=f"{type(error).__name__}: {error}", terminado=False, motivo="excepcion")
    segundos = round(time.perf_counter() - inicio, 2)
    if not traza.exists():
        print(f"  AVISO: no se ha creado {traza.relative_to(entorno.RAIZ_PROYECTO)} (motivo: {resultado.motivo})")
    salida = getattr(resultado, "salida", None)
    estado, estado_esperado = salida.estado if salida else None, CASOS[caso["id"]]
    return {"id": caso["id"], "entrada": caso["entrada"], "esperado": caso["esperado"],
            "respuesta": resultado.respuesta, "motivo": resultado.motivo,
            "estado_esperado": estado_esperado, "estado": estado, "estado_correcto": estado == estado_esperado,
            "coste_total": salida.coste.get("total") if salida and salida.coste else None,
            "herramientas": [p["herramienta"] for p in resultado.pasos],
            "llamadas_modelo": resultado.llamadas_modelo, "segundos": segundos}


def guardar(filas: dict[str, dict], resumen: Path) -> None:
    resumen.parent.mkdir(parents=True, exist_ok=True)
    ordenadas = [filas[i] for i in CASOS if i in filas]
    resumen.write_text(json.dumps(ordenadas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--solo", nargs="+", choices=CASOS, metavar="ID")
    parser.add_argument("--nombre", default="s08", help="prefijo de las trazas y del resumen (por defecto, s08)")
    parser.add_argument("--implementacion", choices=("asistente", "flujo"), default="asistente",
                        help="asistente: agente sin framework (por defecto); flujo: agente/flujo.py con LangGraph")
    args = parser.parse_args()
    resumen = RESULTADOS / f"casos_{args.nombre}.json"
    responder = implementacion(args.implementacion)

    casos = {c["id"]: c for c in cargar()}
    faltan = [i for i in CASOS if i not in casos]
    if faltan:
        raise SystemExit(f"Faltan casos en golden_set.jsonl: {', '.join(faltan)}")

    filas: dict[str, dict] = {}
    if args.solo and resumen.exists():
        filas = {f["id"]: f for f in json.loads(resumen.read_text(encoding="utf-8"))}

    print(llm.describir_configuracion())
    # Carga el modelo antes del primer caso: así se mide al agente y no el arranque en frío de Ollama
    # (en un Mac Intel sin GPU, la primera llamada tardó 115 s de los 120 s de límite en E2-01).
    inicio = time.perf_counter()
    llm.chat("Responde solo: listo", temperatura=0)
    print(f"Modelo cargado en {time.perf_counter() - inicio:.1f} s")
    for identificador in args.solo or CASOS:
        print(f"{identificador}: {casos[identificador]['entrada'][:70]}")
        fila = filas[identificador] = ejecutar_caso(casos[identificador], args.nombre, responder)
        guardar(filas, resumen)  # tras cada caso: si se interrumpe, no se pierde lo ya ejecutado
        print(f"  {fila['motivo']} · estado {fila['estado']} (esperado {fila['estado_esperado']}) · "
              f"{len(fila['herramientas'])} herramientas · {fila['segundos']} s", flush=True)
    print(f"Resumen: {resumen}")


if __name__ == "__main__":
    main()
