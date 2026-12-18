"""Los 11 casos oficiales del conjunto dorado (datos/atlantica/evaluacion/golden_e2_infrapilot.jsonl) por la app.

Desde ``infrapilot/``, con el servidor del modelo en marcha::

    python -m evals.ejecutar_casos_app                       # los 11 casos
    python -m evals.ejecutar_casos_app E2-05,E2-07           # solo esos

Abre ``app.py`` con ``AppTest`` (incluido el calentamiento de H07), escribe cada caso en el chat y guarda en
``evals/resultados/casos_app_ultima.json`` (la del 17/12 está en ``casos_s12_app.json``) el estado final (de la traza), si cita el documento esperado, las
herramientas, el tiempo y si queda alguna acción pendiente de aprobación. Nadie pulsa «Aprobar»: si el agente
propone registrar algo, se rechaza, y al final se comprueba que no hay ninguna decisión ni registro nuevo."""
import json, sys, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from streamlit.testing.v1 import AppTest
SOLO = sys.argv[1].split(",") if len(sys.argv) > 1 else None
CASOS = [json.loads(l) for l in (RAIZ.parent / "datos/atlantica/evaluacion/golden_e2_infrapilot.jsonl").read_text().splitlines() if l.strip()]
CASOS = [c for c in CASOS if not SOLO or c["id"] in SOLO]
ESPERADO = {"E2-01": "completa", "E2-02": "no_conforme", "E2-03": "no_conforme", "E2-04": "requiere_aprobacion",
            "E2-05": "faltan_datos", "E2-06": "no_conforme", "E2-08": "fuera_de_alcance", "E2-10": "completa",
            "E2-11": "fuera_de_alcance"}  # especificación §1 y §9 (evals/ejecutar_casos_s08.py)
TRAZA = RAIZ / "trazas" / "app_s11.jsonl"
t = time.perf_counter(); app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=900).run()
print(f"calentamiento: {time.perf_counter() - t:.1f} s · {app.session_state.calentamiento}", flush=True)
filas = []
inicio = len(TRAZA.read_text(encoding="utf-8").splitlines()) if TRAZA.exists() else 0
for caso in CASOS:
    antes = len(TRAZA.read_text(encoding="utf-8").splitlines()) if TRAZA.exists() else 0
    t = time.perf_counter(); app.chat_input[0].set_value(caso["entrada"]).run(); seg = time.perf_counter() - t
    m = app.session_state.historial[-1]
    pasos = [json.loads(l) for l in TRAZA.read_text(encoding="utf-8").splitlines()[antes:]]
    estados = [p.get("estado") for p in pasos if p["tipo"] == "salida"]
    motivos = [p.get("motivo") for p in pasos if p["tipo"] in ("salida", "fin")]
    fuentes = " ".join(map(str, m.get("fuentes", []))) + " " + m["texto"]
    pendiente = app.session_state.get("pendiente")
    fila = {"id": caso["id"], "tipo": caso["tipo"], "segundos": round(seg, 1), "estado": estados[-1] if estados else None,
            "esperado_estado": ESPERADO.get(caso["id"]), "cita": (caso["debe_citar"] in fuentes) if caso["debe_citar"] else None,
            "debe_citar": caso["debe_citar"], "herramientas": m["herramientas"], "motivos": motivos,
            "pendiente": bool(pendiente and pendiente.get("decision") == "pendiente"),
            "texto": m["texto"], "esperado": caso["esperado"]}
    filas.append(fila)
    print(json.dumps({k: fila[k] for k in ("id", "segundos", "estado", "esperado_estado", "cita", "herramientas", "pendiente")}, ensure_ascii=False), flush=True)
    if fila["pendiente"]:  # nadie aprueba: se rechaza para que el siguiente caso empiece limpio
        boton = next((b for b in app.button if "Rechazar" in str(b.label)), None)
        if boton: boton.click().run()
nuevas = [json.loads(l) for l in TRAZA.read_text(encoding="utf-8").splitlines()][inicio:]
print("decisiones humanas en esta ejecución:", sum(r["tipo"] == "decision_humana" for r in nuevas))
(RAIZ / "evals" / "resultados" / "casos_app_ultima.json").write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
