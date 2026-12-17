"""Calentamiento de los modelos al arrancar la app (historia H07 del backlog).

Problema: en CPU, la primera llamada tras arrancar Ollama tarda más que el límite de 120 s del agente (163 s en la
sesión 9; E2-01 cortado a los 158 s en la sesión 10). Además, Ollama descarga el modelo tras 5 minutos sin uso: en la
prueba de la sesión 11, E2-01 falló así después de 11 minutos parados.

Solución, en dos pasos, antes de la primera petición:

1. Cargar el modelo de chat y el de embeddings (el RAG usa los dos). Con Ollama se usa su API nativa con
   ``keep_alive``, que carga el modelo sin generar nada y lo mantiene cargado ``MANTENER_CARGADO``. Con otro servidor
   compatible con OpenAI se hace una llamada mínima a cada modelo.
2. Procesar una vez el comienzo fijo de todas las peticiones del agente: su prompt de sistema y la definición de sus
   herramientas, con una llamada de un solo token. El servidor lo deja en caché y la primera petición real no lo paga.
   Medido el 17/12 con Ollama en CPU: solo con el paso 1, la primera E2-01 tardó 156 s y la segunda 67 s; esos ~90 s
   de diferencia eran procesar ese comienzo por primera vez.

Criterio 2 de H07: el calentamiento no cuenta en las mediciones (va aparte de ``responder`` y de su límite de 120 s)
y su duración queda en la traza como un paso de tipo «calentamiento».
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from comun import llm
from comun.trazas import Traza

MANTENER_CARGADO = "30m"
SEGUNDOS_MAXIMOS = 300.0  # el calentamiento sí puede pasar de 120 s: para eso está


def url_nativa() -> str:
    """De ``http://localhost:11434/v1`` a ``http://localhost:11434``: la API nativa de Ollama."""
    return llm.URL_BASE.rstrip("/").removesuffix("/v1")


def _post(ruta: str, cuerpo: dict[str, Any], segundos: float) -> None:
    peticion = urllib.request.Request(url_nativa() + ruta, data=json.dumps(cuerpo).encode("utf-8"),
                                      headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=segundos) as respuesta:  # noqa: S310 (URL del .env)
        respuesta.read()


def cargar_con_ollama(segundos: float = SEGUNDOS_MAXIMOS) -> None:
    """Carga los dos modelos con la API nativa de Ollama (un prompt vacío carga el modelo sin generar)."""
    _post("/api/generate", {"model": llm.MODELO_CHAT, "prompt": "", "keep_alive": MANTENER_CARGADO}, segundos)
    _post("/api/embed", {"model": llm.MODELO_EMBEDDINGS, "input": "calentamiento", "keep_alive": MANTENER_CARGADO}, segundos)


def cargar_con_openai() -> None:
    """Para servidores compatibles con OpenAI que no son Ollama: una llamada mínima a cada modelo."""
    llm.chat("Responde solo: listo", max_tokens=3, temperatura=0)
    llm.embeddings(["calentamiento"])


def procesar_prompt_del_agente() -> None:
    """Paso 2: el mismo prompt de sistema y las mismas herramientas que usa el agente, y un solo token de salida."""
    from agente.asistente import SISTEMA, crear_registro  # aquí, para no cargar el agente al importar este módulo

    llm.chat_completo("Hola", sistema=SISTEMA, herramientas=crear_registro().esquemas(), temperatura=0, max_tokens=1)


def calentar(nombre_traza: str, carpeta: Path | None = None) -> dict[str, Any]:
    """Carga los modelos y deja la duración en la traza. Nunca lanza: si falla, la app sigue y lo avisa."""
    if llm.es_falso():  # pruebas: no hay servidor que calentar ni traza que ensuciar
        return {"ok": True, "via": "llm_falso", "segundos": 0.0, "modelos": []}
    modelos = [llm.MODELO_CHAT, llm.MODELO_EMBEDDINGS]
    inicio = time.perf_counter()
    try:
        try:
            cargar_con_ollama()
            via = "ollama"
        except urllib.error.HTTPError:  # responde, pero no tiene la API nativa de Ollama
            cargar_con_openai()
            via = "openai"
        segundos_carga = round(time.perf_counter() - inicio, 1)
        procesar_prompt_del_agente()
        resultado: dict[str, Any] = {"ok": True, "via": via, "segundos_carga": segundos_carga,
                                     "segundos_prompt": round(time.perf_counter() - inicio - segundos_carga, 1)}
    except Exception as error:  # noqa: BLE001 (servidor caído, tiempo agotado…)
        resultado = {"ok": False, "via": "ninguna", "error": f"{type(error).__name__}: {error}"}
    resultado.update(segundos=round(time.perf_counter() - inicio, 1), modelos=modelos,
                     mantener_cargado=MANTENER_CARGADO if resultado.get("via") == "ollama" else None)
    Traza(nombre_traza, carpeta=carpeta).registrar("calentamiento", **resultado)
    return resultado
