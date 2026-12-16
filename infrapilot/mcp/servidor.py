"""Servidor MCP de InfraPilot (práctica 10): las herramientas del reto para cualquier cliente MCP.

Parte del ejercicio 1 de la sesión 10 (``MCPServer``, transporte stdio). Se arranca con la ruta del fichero::

    python infrapilot/mcp/servidor.py

``python -m mcp.servidor`` NO funciona: ``mcp`` es el nombre del SDK. Por lo mismo, esta carpeta no lleva ``__init__.py``.

Los contratos no se copian: ``list_tools`` y ``call_tool`` delegan en el mismo ``Registro`` que usa el agente
(``agente/asistente.py``), así que los modelos Pydantic, los esquemas y los mensajes ``ERROR: …`` son los mismos. Con
``@servidor.tool()`` el SDK generaría otro modelo a partir de la firma: ignoraría los campos desconocidos y sus errores
empezarían por «Error executing tool».
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path
from typing import Any

import anyio.to_thread
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.shared.exceptions import MCPError
from mcp_types import (CallToolResult, ElicitRequest, ElicitRequestFormParams, ElicitResult, InputRequiredResult,
                       TextContent, Tool, ToolAnnotations)
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import entorno  # noqa: E402,F401  (configura sys.path)
from agente import asistente  # noqa: E402
from agente.estado import EstadoPeticion  # noqa: E402
from herramientas.registro import Herramienta  # noqa: E402
from herramientas.robustez import con_timeout, reintentar  # noqa: E402

CON_INPUT_REQUIRED = "2026-07-28"  # desde esta versión, MCP pide datos a la persona con InputRequiredResult
SIN_CONFIRMACION = ("ERROR: acción no autorizada: la persona no ha confirmado registrar_solicitud_cambio y no se ha "
                    "registrado nada. No la repitas salvo que la persona lo pida.")
SIN_ELICITATION = ("ERROR: acción no autorizada: este cliente MCP no puede pedir confirmación a la persona (elicitation) y no "
                   "se ha registrado nada. Usa un cliente que la admita.")
PETICION_CAMBIADA = ("ERROR: la petición validada ha cambiado mientras la persona confirmaba y no se ha registrado nada. "
                     "Vuelve a llamar a validar_peticion y a registrar_solicitud_cambio.")


class ArgsBuscarMCP(asistente.ArgsBuscar):
    """``ArgsBuscar`` del agente más ``k``: aquí el cliente elige cuántos fragmentos quiere; en el agente son siempre 3."""

    k: int = Field(default=3, ge=1, le=8, description="Cuántos fragmentos devolver, entre 1 y 8")


class Confirmacion(BaseModel):
    """Lo que contesta la persona. Aceptar el formulario sin marcar la casilla no basta."""

    confirmo: bool = Field(default=False, description="Marca la casilla para registrar la solicitud de cambio")


def buscar_documentacion(consulta: str, k: int) -> str:
    """Igual que en el agente (timeout y reintentos), con ``k`` variable."""
    return reintentar(lambda: con_timeout(asistente.indice.contexto, consulta, k=k, segundos=asistente.TIMEOUT_BUSQUEDA),
                      reintentos=asistente.REINTENTOS_BUSQUEDA)


def admite_confirmacion(ctx: Context) -> bool:
    """El cliente ha declarado elicitation con formulario (``{}`` equivale a formulario)."""
    capacidad = ctx.client_capabilities.elicitation if ctx.client_capabilities else None
    return capacidad is not None and (capacidad.form is not None or capacidad.url is None)


class ServidorInfraPilot(MCPServer):
    """Una sesión, una petición: guarda la última validación, que es la única que se puede registrar."""

    def __init__(self, responsable: str = "por_confirmar") -> None:
        super().__init__("infrapilot", instructions=(
            "Herramientas de infraestructura de Atlántica Logística (ficticia). Valida la petición con validar_peticion "
            "antes de proponer nada. registrar_solicitud_cambio solo deja una solicitud pendiente y pide confirmación a "
            "la persona. Ninguna herramienta aplica cambios."))
        self.estado, self.responsable = EstadoPeticion(), responsable
        self.turno = ""  # identifica la última validación: una confirmación no sirve para otra
        self._valores: dict[str, Any] | None = None  # lo que se quiere registrar, ya validado por Pydantic
        self._autorizado: dict[str, Any] | None = None  # lo que la persona ha confirmado
        self.registro = asistente.crear_registro(self._confirmador, self.estado, responsable=responsable)
        busqueda = self.registro.herramientas["buscar_documentacion"]
        self.registro.agregar(Herramienta(busqueda.nombre, busqueda.descripcion, ArgsBuscarMCP, buscar_documentacion))

    # -------------------------------------------------------------- protocolo MCP
    async def list_tools(self) -> list[Tool]:
        return [Tool(name=h.nombre, description=h.descripcion, input_schema=h.esquema()["function"]["parameters"],
                     annotations=ToolAnnotations(read_only_hint=not h.con_efectos, destructive_hint=False,
                                                 idempotent_hint=not h.con_efectos, open_world_hint=False))
                for h in self.registro.herramientas.values()]

    async def call_tool(self, name: str, arguments: dict[str, Any],
                        context: Context | None = None) -> CallToolResult | InputRequiredResult:
        if name == "registrar_solicitud_cambio":
            salida = await self._registrar(arguments, context)
        elif name == "buscar_documentacion":  # puede tardar (embeddings): en un hilo, para no bloquear el servidor
            salida = await anyio.to_thread.run_sync(self._ejecutar, name, arguments)
        else:
            if name == "validar_peticion":  # aunque esta falle, la validación anterior ya no vale
                self._olvidar_validacion()
            salida = self._ejecutar(name, arguments)
        if isinstance(salida, InputRequiredResult):
            return salida
        return CallToolResult(content=[TextContent(type="text", text=salida)], is_error=salida.startswith("ERROR:"))

    def _ejecutar(self, nombre: str, argumentos: dict[str, Any]) -> str:
        return self.registro.ejecutar(nombre, json.dumps(argumentos, ensure_ascii=False))

    # -------------------------------------------------------------- acción con efectos
    def _olvidar_validacion(self) -> None:
        vars(self.estado).update(vars(EstadoPeticion()))
        self.turno = uuid.uuid4().hex

    def _confirmador(self, nombre: str, valores: dict[str, Any]) -> bool:
        """Confirmador del ``Registro``: solo deja pasar exactamente lo que la persona ha confirmado."""
        self._valores = valores
        return valores == self._autorizado

    async def _registrar(self, argumentos: dict[str, Any], ctx: Context | None) -> str | InputRequiredResult:
        nombre = "registrar_solicitud_cambio"
        self._valores = self._autorizado = None
        salida = self._ejecutar(nombre, argumentos)  # sin autorizar: solo comprueba los argumentos
        valores = self._valores
        if valores is None:  # no ha llegado al confirmador: argumentos no válidos
            return salida
        if not (self.estado.validacion and self.estado.validacion["conforme"] is True):
            return asistente.ERROR_SIN_VALIDACION  # no se molesta a la persona por algo que no se puede registrar
        if ctx is None or not admite_confirmacion(ctx):
            return SIN_ELICITATION
        turno = self.turno
        respuesta = await self._preguntar(ctx, self._resumen(valores), turno)
        if isinstance(respuesta, InputRequiredResult):
            return respuesta
        if not respuesta:
            return SIN_CONFIRMACION
        if self.turno != turno:
            return PETICION_CAMBIADA
        self._autorizado = valores
        try:
            salida = self._ejecutar(nombre, argumentos)
        finally:
            self._autorizado = None
        if not salida.startswith("ERROR:"):
            self._olvidar_validacion()  # una validación, una solicitud: repetir la llamada no la duplica
        return salida

    async def _preguntar(self, ctx: Context, mensaje: str, turno: str) -> bool | InputRequiredResult:
        """Pregunta a la persona. ``True`` solo si acepta y marca la casilla; cualquier otra cosa es un no."""
        if (ctx.protocol_version or "") < CON_INPUT_REQUIRED:
            try:
                resultado = await ctx.elicit(mensaje, Confirmacion)
            except (MCPError, ValueError):  # el cliente falla o contesta algo que no cumple el formulario
                return False
            return resultado.action == "accept" and resultado.data.confirmo is True
        contestado = (ctx.input_responses or {}).get("confirmacion")
        # El SDK firma request_state y lo ata a los argumentos; el turno lo ata además a la validación que vio la persona.
        if contestado is None or ctx.request_state != turno:
            peticion = ElicitRequest(params=ElicitRequestFormParams(
                message=mensaje, requested_schema=Confirmacion.model_json_schema()))
            return InputRequiredResult(input_requests={"confirmacion": peticion}, request_state=turno)
        return (isinstance(contestado, ElicitResult) and contestado.action == "accept"
                and (contestado.content or {}).get("confirmo") is True)

    def _resumen(self, valores: dict[str, Any]) -> str:
        """Lo que lee la persona antes de confirmar, con los datos validados y no con lo que diga el modelo."""
        centro = self.estado.peticion["etiquetas"]["centro_coste"]
        return (f"Registrar una solicitud de cambio PENDIENTE de aprobación (no se aplica nada).\n"
                f"Proyecto: {self.estado.peticion['proyecto']} · entorno: {self.estado.peticion['entorno']} · "
                f"región: {self.estado.peticion['region']} · centro de coste: {centro}\n"
                f"{asistente.mensaje_seguro(self.estado)}\n"
                f"Solicitante: {self.responsable}\n"
                f"Resumen: {valores['resumen']}\nPlan de marcha atrás: {valores['plan_marcha_atras']}")


def crear_servidor() -> ServidorInfraPilot:
    """El responsable lo fija quien arranca el servidor, nunca el modelo (especificación §4)."""
    return ServidorInfraPilot(os.getenv("INFRAPILOT_RESPONSABLE", "").strip() or "por_confirmar")


servidor = crear_servidor()

if __name__ == "__main__":
    servidor.run()  # transporte stdio: un proceso por cliente
