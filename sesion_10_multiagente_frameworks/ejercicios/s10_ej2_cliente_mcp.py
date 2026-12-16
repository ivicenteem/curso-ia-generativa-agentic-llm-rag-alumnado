"""Sesión 10 - Ejercicio 2: cliente MCP y agente que usa las herramientas del servidor.

    python sesion_10_multiagente_frameworks/ejercicios/s10_ej2_cliente_mcp.py
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, MCPError, StdioServerParameters
from mcp.client.stdio import stdio_client

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402

SERVIDOR = Path(__file__).with_name("s10_ej1_servidor_mcp.py")


def parametros_servidor(ruta: Path | str = SERVIDOR) -> StdioServerParameters:
    """Parámetros para lanzar el servidor con el mismo intérprete de Python."""
    return StdioServerParameters(command=sys.executable, args=[str(ruta)])


def mcp_a_openai(herramienta: Any) -> dict:
    """Convierte una herramienta MCP (``name``, ``description``, ``input_schema``) al formato de herramienta
    de la API de OpenAI. Al esquema se le quita la clave ``title`` (también la de cada propiedad)."""
    parametros = {clave: valor for clave, valor in herramienta.input_schema.items() if clave != "title"}
    if "properties" in parametros:  # se copian: no se modifica la definición que ha enviado el servidor
        parametros["properties"] = {nombre: {clave: valor for clave, valor in propiedad.items() if clave != "title"}
                                    for nombre, propiedad in parametros["properties"].items()}
    return {"type": "function", "function": {"name": herramienta.name, "description": herramienta.description or "",
                                             "parameters": parametros}}


def texto_resultado(resultado: Any) -> str:
    """Texto de un ``CallToolResult``: los ``text`` de su ``content`` unidos con saltos de línea.
    Si ``is_error`` es verdadero, el texto empieza por «ERROR: »."""
    # Un resultado también puede traer imágenes o recursos, que no tienen «text».
    texto = "\n".join(parte.text for parte in resultado.content if getattr(parte, "text", None) is not None)
    return f"ERROR: {texto}" if resultado.is_error else texto


async def listar_herramientas(ruta: Path | str = SERVIDOR) -> list[str]:
    """Nombres de las herramientas que ofrece el servidor."""
    async with stdio_client(parametros_servidor(ruta)) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            return [h.name for h in (await sesion.list_tools()).tools]


async def _llamar(sesion: ClientSession, nombre: str, argumentos_json: str) -> str:
    """Ejecuta una herramienta en el servidor. Los errores vuelven al modelo como texto, para que pueda corregirse."""
    try:
        argumentos = json.loads(argumentos_json or "{}")
    except json.JSONDecodeError as error:
        return f"ERROR: los argumentos no son JSON válido: {error}"
    if not isinstance(argumentos, dict):
        return "ERROR: los argumentos tienen que ser un objeto JSON"
    try:
        return texto_resultado(await sesion.call_tool(nombre, argumentos))
    except MCPError as error:  # error de protocolo, por ejemplo una herramienta que no existe
        return f"ERROR: {error}"


async def agente_mcp(objetivo: str, ruta: Path | str = SERVIDOR, max_pasos: int = 5, sistema: str | None = None) -> dict:
    """Bucle de agente cuyas herramientas son las del servidor MCP.

    Abre la sesión, convierte las herramientas con ``mcp_a_openai`` y ejecuta el bucle: cada ``tool_call``
    se resuelve con ``await sesion.call_tool(nombre, argumentos)`` y ``texto_resultado``.
    Devuelve ``{"respuesta", "pasos": [{"herramienta", "argumentos", "resultado"}], "terminado"}``.
    """
    async with stdio_client(parametros_servidor(ruta)) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            herramientas = [mcp_a_openai(h) for h in (await sesion.list_tools()).tools]
            mensajes = llm.como_mensajes(objetivo, sistema)
            pasos: list[dict] = []
            for _ in range(max_pasos):
                mensaje = llm.chat_completo(mensajes, herramientas=herramientas, temperatura=0).choices[0].message
                if not mensaje.tool_calls:
                    return {"respuesta": (mensaje.content or "").strip(), "pasos": pasos, "terminado": True}
                mensajes.append(mensaje.model_dump(exclude_none=True))
                for llamada in mensaje.tool_calls:
                    nombre, argumentos = llamada.function.name, llamada.function.arguments
                    resultado = await _llamar(sesion, nombre, argumentos)
                    mensajes.append({"role": "tool", "tool_call_id": llamada.id, "content": resultado})
                    pasos.append({"herramienta": nombre, "argumentos": argumentos, "resultado": resultado})
            return {"respuesta": "No he podido completar la tarea en el número máximo de pasos",
                    "pasos": pasos, "terminado": False}


if __name__ == "__main__":
    print("Herramientas del servidor:", asyncio.run(listar_herramientas()))
    resultado = asyncio.run(agente_mcp(
        "¿Qué documento regula los cambios en producción y cuál es su ventana de cambios?",
        sistema="Eres un asistente de Atlántica. Usa las herramientas para consultar la documentación y cita el documento."))
    for paso in resultado["pasos"]:
        print(f"  → {paso['herramienta']}({paso['argumentos']})")
    print(resultado["respuesta"])
