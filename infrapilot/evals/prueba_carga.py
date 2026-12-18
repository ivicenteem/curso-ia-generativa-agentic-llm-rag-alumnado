"""Prueba de carga de InfraPilot contra un servidor de inferencia (sesión 13, laboratorio de producción).

Desde ``infrapilot/``::

    python -m evals.prueba_carga --url http://100.126.85.25:11434/v1 --usuarios 1 4 8 --peticiones 3

Cada petición es el **primer paso del agente tal como lo manda la app**: las instrucciones del agente (``SISTEMA``),
los esquemas de sus herramientas y la petición del caso E2-01 del conjunto dorado. Es la llamada que más pesa, porque
el modelo tiene que leer todo el prompt antes de decidir qué herramienta usar. Las herramientas no se ejecutan:
se mide el servidor del modelo, no el resto de la app.

Cada usuario hace sus peticiones una detrás de otra (espera la respuesta, como una persona) y los usuarios van a la
vez. Misma lógica que el ejercicio 3 de la sesión 13. Guarda el resultado en ``evals/resultados/carga_s13.json``.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

import entorno  # noqa: F401  (configura sys.path)
from agente.asistente import SISTEMA, crear_registro
from comun import llm

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "evals" / "resultados" / "carga_s13.json"
CASO = "E2-01"


def percentil(valores: list[float], p: float) -> float:
    """Percentil con interpolación lineal (como el ejercicio 1 de la sesión 13); 0.0 si no hay valores."""
    if not valores:
        return 0.0
    orden = sorted(valores)
    k = (len(orden) - 1) * p / 100
    i = int(k)
    j = min(i + 1, len(orden) - 1)
    return round(orden[i] + (orden[j] - orden[i]) * (k - i), 3)


async def una_peticion(cliente, modelo: str, mensajes: list[dict], herramientas: list[dict], max_tokens: int) -> dict:
    inicio = time.perf_counter()
    try:
        r = await cliente.chat.completions.create(model=modelo, messages=mensajes, tools=herramientas,
                                                  max_tokens=max_tokens, temperature=0)
        tokens = r.usage.completion_tokens if r.usage else 0
        prompt = r.usage.prompt_tokens if r.usage else 0
        return {"ok": True, "segundos": round(time.perf_counter() - inicio, 3), "tokens": tokens, "tokens_prompt": prompt}
    except Exception as e:  # un error (timeout, 503...) cuenta como petición fallida y no detiene la prueba
        return {"ok": False, "segundos": round(time.perf_counter() - inicio, 3), "tokens": 0, "tokens_prompt": 0,
                "error": type(e).__name__}


async def prueba(cliente, modelo, mensajes, herramientas, usuarios: int, peticiones: int, max_tokens: int) -> dict:
    async def usuario() -> list[dict]:
        return [await una_peticion(cliente, modelo, mensajes, herramientas, max_tokens) for _ in range(peticiones)]

    inicio = time.perf_counter()
    por_usuario = await asyncio.gather(*(usuario() for _ in range(usuarios)))
    duracion = time.perf_counter() - inicio
    todas = [r for lista in por_usuario for r in lista]
    bien = [r for r in todas if r["ok"]]
    lat = [r["segundos"] for r in bien]
    return {"usuarios": usuarios, "peticiones": len(todas), "errores": len(todas) - len(bien),
            "latencia_p50": percentil(lat, 50), "latencia_p95": percentil(lat, 95),
            "tokens_por_segundo": round(sum(r["tokens"] for r in bien) / duracion, 1),
            "peticiones_por_segundo": round(len(bien) / duracion, 2), "duracion": round(duracion, 1),
            "tokens_prompt": max((r["tokens_prompt"] for r in bien), default=0), "detalle": todas}


async def main() -> None:
    from openai import AsyncOpenAI

    p = argparse.ArgumentParser()
    p.add_argument("--url", default=llm.URL_BASE)
    p.add_argument("--clave", default="ollama")
    p.add_argument("--modelo", default=llm.MODELO_CHAT)
    p.add_argument("--usuarios", type=int, nargs="+", default=[1, 4, 8])
    p.add_argument("--peticiones", type=int, default=3)
    p.add_argument("--max-tokens", type=int, default=300)
    a = p.parse_args()

    casos = [json.loads(l) for l in (RAIZ / "evals" / "golden_set.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    entrada = next(c["entrada"] for c in casos if c["id"] == CASO)
    mensajes = [{"role": "system", "content": SISTEMA}, {"role": "user", "content": entrada}]
    herramientas = crear_registro().esquemas()

    cliente = AsyncOpenAI(base_url=a.url, api_key=a.clave, timeout=600, max_retries=0)
    await una_peticion(cliente, a.modelo, mensajes, herramientas, 5)  # calentamiento: carga el modelo y el prompt
    filas = []
    for u in a.usuarios:
        filas.append(await prueba(cliente, a.modelo, mensajes, herramientas, u, a.peticiones, a.max_tokens))
        f = filas[-1]
        print(f"{u} usuarios: p50 {f['latencia_p50']} s · p95 {f['latencia_p95']} s · {f['tokens_por_segundo']} tokens/s · "
              f"{f['peticiones_por_segundo']} peticiones/s · errores {f['errores']}", flush=True)
    SALIDA.write_text(json.dumps({"fecha": datetime.now().isoformat(timespec="seconds"), "servidor": a.url, "modelo": a.modelo,
                                  "caso": CASO, "peticiones_por_usuario": a.peticiones, "max_tokens": a.max_tokens,
                                  "filas": filas}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Guardado en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    asyncio.run(main())
