"""Sesión 10 - Ejercicio 1: tu propio servidor MCP con la documentación de Atlántica.

Cualquier cliente MCP (tu agente, un IDE, un asistente de escritorio) podrá usar
estas herramientas sin saber nada de cómo están programadas.

Se arranca lo lanza el cliente (transporte stdio). Para probarlo a mano:
    python sesion_10_multiagente_frameworks/ejercicios/s10_ej2_cliente_mcp.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun.documentos import CARPETA_DOCUMENTOS, leer_front_matter  # noqa: E402
from comun.herramientas import buscar_documentacion as buscar  # noqa: E402

servidor = MCPServer("atlantica-documentacion", instructions="Documentación interna de Atlántica Logística (ficticia).")


# El SDK solo enseña al modelo el mensaje de los ``ToolError``; de otra excepción solo ve «Error executing tool …».
# Al heredar de los dos tipos, el modelo lee qué ha hecho mal y quien llame a la función recibe la excepción de Python.
class RutaNoPermitida(ToolError, PermissionError):
    """El nombre pedido intenta salir de la carpeta de documentos."""


class DocumentoInexistente(ToolError, FileNotFoundError):
    """No hay ningún documento con ese nombre."""


def listar_documentos() -> list[dict]:
    """Lista los documentos internos de Atlántica con su nombre de fichero, título y código."""
    documentos = []
    for ruta in sorted(CARPETA_DOCUMENTOS.glob("*.md")):
        metadatos, _ = leer_front_matter(ruta.read_text(encoding="utf-8"))
        documentos.append({"nombre": ruta.name, "titulo": metadatos.get("titulo", ruta.stem),
                           "codigo": metadatos.get("codigo", "")})
    return documentos


def leer_documento(nombre: str) -> str:
    """Devuelve el texto completo de un documento por su nombre de fichero (por ejemplo, 06_politica_infraestructura_cloud.md).

    Solo permite leer ficheros de la carpeta de documentos: un nombre con rutas («../», «/») lanza ``PermissionError``;
    un documento inexistente, ``FileNotFoundError``.
    """
    # Se rechazan en cualquier sistema operativo: «..\\x» solo es una ruta en Windows, pero nunca es un nombre válido.
    if any(caracter in nombre for caracter in "/\\:") or ".." in nombre:
        raise RutaNoPermitida(f"Solo se admite el nombre de un fichero de la carpeta de documentos, sin rutas: {nombre!r}")
    # Solo se abre lo que está en la lista de documentos; nunca se construye una ruta con el texto recibido.
    permitidos = {ruta.name: ruta for ruta in CARPETA_DOCUMENTOS.glob("*.md")}
    if nombre not in permitidos:
        raise DocumentoInexistente(f"No existe el documento {nombre!r}. Usa listar_documentos para ver los nombres.")
    ruta = permitidos[nombre].resolve()
    if ruta.parent != CARPETA_DOCUMENTOS.resolve():  # enlace simbólico que sale de la carpeta
        raise RutaNoPermitida(f"El documento {nombre!r} está fuera de la carpeta de documentos")
    return ruta.read_text(encoding="utf-8")


def buscar_documentacion(consulta: str, k: int = 3) -> str:
    """Busca en la documentación interna de Atlántica y devuelve los k fragmentos más relevantes, numerados y con su origen."""
    return buscar(consulta, max(1, min(k, 8)))


def indice() -> str:
    """Índice de documentos en Markdown (una línea por documento: «- código · título (nombre)»)."""
    return "\n".join(f"- {d['codigo']} · {d['titulo']} ({d['nombre']})" for d in listar_documentos())


# Registro en el servidor: las funciones siguen siendo funciones normales (los tests las llaman directamente).
servidor.tool()(listar_documentos)
servidor.tool()(leer_documento)
servidor.tool()(buscar_documentacion)
servidor.resource("atlantica://indice", mime_type="text/markdown")(indice)


if __name__ == "__main__":
    servidor.run()  # transporte stdio
