"""Repite el experimento de la revisión del equipo 1 con qwen3:8b en el servidor compartido del curso.

Mismos fragmentos (embeddings locales con embeddinggemma) y mismos dos prompts que
``experimento_revision_e1.py``; solo cambia el modelo de chat, que se ejecuta en el servidor
(``SERVIDOR_CURSO_URL`` en el ``.env``; solo hay acceso en las franjas del equipo).

    LLM_BASE_URL=http://localhost:11434/v1 EMBED_MODEL=embeddinggemma \\
    python -m rag.experimento_servidor > evals/resultados/revision_e1_abstencion_servidor.jsonl
"""

import json
import os
import re
import time
from pathlib import Path

from openai import OpenAI

from rag import prueba_concepto as pc

RAIZ = Path(__file__).resolve().parents[1]

adr002 = (RAIZ / "docs/adr/ADR-002.md").read_text(encoding="utf-8")
NUCLEO = re.search(r"```text\n(.*?)```", adr002, re.S).group(1).strip()
src = (RAIZ / "rag/experimento_revision_e1.py").read_text(encoding="utf-8")
REGLAS_ADR003 = eval(re.search(r"REGLAS_ADR003 = (\(.*?\n\))", src, re.S).group(1))
BASE = pc.SISTEMA
ARQ = BASE + "\n\n" + NUCLEO + "\n\n" + REGLAS_ADR003

indice = pc.IndiceMemoria()   # embeddings locales (embeddinggemma), igual que en el experimento anterior
indice.agregar([t for d in pc.cargar_fuentes() for t in pc.trocear_por_secciones(d)])
casos = {c["id"]: c for c in map(json.loads, (RAIZ / "evals/golden_set.jsonl").read_text().splitlines()) if c}
servidor = OpenAI(base_url=os.environ["SERVIDOR_CURSO_URL"], api_key=os.getenv("SERVIDOR_CURSO_CLAVE", "ollama"), timeout=300)
for variante in ("base", "arquitectura"):
    for cid in ("E2-02", "E2-15", "E2-11", "E2-05"):
        caso = casos[cid]
        mensajes = pc.construir_mensajes(caso["entrada"], indice.buscar(caso["entrada"], pc.K))
        mensajes[0] = {"role": "system", "content": BASE if variante == "base" else ARQ}
        t0 = time.time()
        r = servidor.chat.completions.create(model="qwen3:8b", messages=mensajes, temperature=0)
        texto = re.sub(r"<think>.*?</think>", "", r.choices[0].message.content or "", flags=re.S).strip()
        print(json.dumps({"modelo": "qwen3:8b (servidor)", "variante": variante, "id": cid,
                          "tokens_prompt": r.usage.prompt_tokens if r.usage else None,
                          "segundos": round(time.time() - t0, 1),
                          "abstiene": pc.NO_CONSTA.lower() in texto.lower(),
                          "cita": bool(re.search(r"\[\d+\]", texto)), "respuesta": texto}, ensure_ascii=False), flush=True)
