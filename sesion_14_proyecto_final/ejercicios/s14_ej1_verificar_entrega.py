"""Sesión 14 - Ejercicio 1: verificador automático de la entrega del proyecto final.

    python sesion_14_proyecto_final/ejercicios/s14_ej1_verificar_entrega.py <carpeta del repositorio del equipo>
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

DOCUMENTOS = ["README.md", "docs/ficha_agente.md", "docs/canvas_caso_uso.md", "docs/propuesta_tecnica.md",
              "docs/plan_validacion.md", "docs/informe_evaluacion.md"]
TIPOS_GOLDEN = {"normativa", "tarea", "ambigua", "fuera_de_alcance", "seguridad"}
PATRONES_SECRETOS = [r"sk-[A-Za-z0-9]{20,}", r"(?i)(password|contraseña|api_key|secret)\s*=\s*['\"][^'\"]{6,}['\"]",
                     r"-----BEGIN (RSA |EC )?PRIVATE KEY-----"]
# Huecos de las plantillas sin rellenar: «<...>», «<reto>», «<n>» o un texto entre «< >» con espacios
# («<Qué duele hoy, a quién...>»). No cuentan las etiquetas HTML («<br>», «<a href=...>»).
PATRON_RELLENO = re.compile(r"<(?!/?(?:a|br|img|div|span|p|sub|sup|details|summary|table|tr|td|th)\b)"
                            r"(?:\.\.\.|reto|n|[^<>\n]*\s[^<>\n]*)>")
CODIGO = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)


def fila(comprobacion: str, ok: bool, detalle: str = "") -> dict:
    return {"comprobacion": comprobacion, "ok": ok, "detalle": detalle}


def comprobar_documentos(raiz: Path) -> list[dict]:
    """Una fila por documento de ``DOCUMENTOS``: existe, tiene al menos 300 caracteres y no le quedan huecos de la
    plantilla (``PATRON_RELLENO``, sin contar los bloques e intervalos de código, ``CODIGO``). El detalle es
    «no existe», «N caracteres» o, si quedan huecos, «N caracteres; M huecos de plantilla sin rellenar»."""
    resultados: list[dict] = []
    for relativo in DOCUMENTOS:
        ruta = raiz / relativo
        nombre = f"documento {relativo}"
        if not ruta.is_file():
            resultados.append(fila(nombre, False, "no existe"))
            continue
        texto = ruta.read_text(encoding="utf-8", errors="replace")
        caracteres = len(texto)
        sin_codigo = CODIGO.sub("", texto)
        huecos = len(PATRON_RELLENO.findall(sin_codigo))
        detalle = f"{caracteres} caracteres"
        if huecos:
            detalle += f"; {huecos} huecos de plantilla sin rellenar"
        resultados.append(fila(nombre, caracteres >= 300 and huecos == 0, detalle))
    return resultados


def comprobar_golden(raiz: Path, minimo: int = 30) -> dict:
    """``evals/golden_set.jsonl``: al menos ``minimo`` líneas JSON válidas con ``id``, ``entrada`` y ``esperado``,
    y presencia de los cinco tipos de ``TIPOS_GOLDEN`` (campo ``tipo``). El detalle indica los casos válidos y los tipos que faltan."""
    ruta = raiz / "evals" / "golden_set.jsonl"
    casos_validos: list[dict] = []
    if ruta.is_file():
        for linea in ruta.read_text(encoding="utf-8", errors="replace").splitlines():
            if not linea.strip():
                continue
            try:
                caso = json.loads(linea)
            except json.JSONDecodeError:
                continue
            if (isinstance(caso, dict) and all(campo in caso for campo in ("id", "entrada", "esperado"))
                    and isinstance(caso.get("tipo"), str)):
                casos_validos.append(caso)
    presentes = {caso["tipo"] for caso in casos_validos}
    faltan = sorted(TIPOS_GOLDEN - presentes)
    ok = len(casos_validos) >= minimo and not faltan
    detalle = f"{len(casos_validos)} casos válidos"
    if faltan:
        detalle += "; faltan tipos: " + ", ".join(faltan)
    return fila("conjunto dorado", ok, detalle)


def contar_pruebas(raiz: Path) -> dict:
    """Número de funciones ``test_*`` en los ``test_*.py`` de ``tests/`` (con ``ast``). Correcto si hay 10 o más."""
    total = 0
    carpeta = raiz / "tests"
    if carpeta.is_dir():
        for ruta in sorted(carpeta.rglob("test_*.py")):
            try:
                arbol = ast.parse(ruta.read_text(encoding="utf-8", errors="replace"))
            except (OSError, SyntaxError, UnicodeError):
                continue
            total += sum(
                isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and nodo.name.startswith("test_")
                for nodo in ast.walk(arbol)
            )
    return fila("pruebas automáticas", total >= 10, f"{total} pruebas")


def buscar_secretos(raiz: Path) -> dict:
    """Correcto si no hay fichero ``.env`` y ningún ``.py``, ``.md``, ``.json``, ``.yml`` o ``.toml`` (fuera de ``.venv``)
    contiene un patrón de ``PATRONES_SECRETOS``. El detalle lista los ficheros problemáticos (rutas relativas con «/»)."""
    extensiones = {".py", ".md", ".json", ".yml", ".toml"}
    problemas: set[str] = set()
    env = raiz / ".env"
    if env.is_file():
        problemas.add(".env")
    patrones = [re.compile(patron) for patron in PATRONES_SECRETOS]
    if raiz.is_dir():
        for ruta in raiz.rglob("*"):
            if not ruta.is_file() or ".venv" in ruta.parts or ruta.suffix.lower() not in extensiones:
                continue
            try:
                texto = ruta.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if any(patron.search(texto) for patron in patrones):
                problemas.add(ruta.relative_to(raiz).as_posix())
    lista = sorted(problemas, key=lambda nombre: (nombre != ".env", nombre))
    return fila("sin secretos", not lista, ", ".join(lista))


def verificar(raiz: Path | str) -> list[dict]:
    """Todas las comprobaciones: documentos, conjunto dorado, pruebas, secretos, y existencia de ``app.py``,
    ``requirements.txt`` y una carpeta ``rag/``."""
    raiz = Path(raiz)
    filas = comprobar_documentos(raiz)
    filas.extend([
        comprobar_golden(raiz),
        contar_pruebas(raiz),
        buscar_secretos(raiz),
        fila("existe app.py", (raiz / "app.py").is_file(), "existe" if (raiz / "app.py").is_file() else "no existe"),
        fila("existe requirements.txt", (raiz / "requirements.txt").is_file(),
             "existe" if (raiz / "requirements.txt").is_file() else "no existe"),
        fila("existe carpeta rag/", (raiz / "rag").is_dir(), "existe" if (raiz / "rag").is_dir() else "no existe"),
    ])
    return filas


def informe(filas: list[dict]) -> str:
    """Tabla | Comprobación | Resultado | Detalle | (✅/❌) y la línea «Entrega completa: sí» o «Entrega completa: no (N pendientes)»."""
    lineas = ["| Comprobación | Resultado | Detalle |", "| --- | --- | --- |"]
    for resultado in filas:
        icono = "✅" if resultado["ok"] else "❌"
        lineas.append(f"| {resultado['comprobacion']} | {icono} | {resultado['detalle']} |")
    pendientes = sum(not resultado["ok"] for resultado in filas)
    lineas.append("")
    lineas.append("Entrega completa: sí" if pendientes == 0 else f"Entrega completa: no ({pendientes} pendientes)")
    return "\n".join(lineas)


if __name__ == "__main__":
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(informe(verificar(carpeta)))
