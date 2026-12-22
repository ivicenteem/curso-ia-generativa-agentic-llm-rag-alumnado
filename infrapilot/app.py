"""InfraPilot · interfaz de la sesión 11 (primer incremento: historias H01, H02 y H10 del backlog).

Ejecutar desde ``infrapilot/``:  streamlit run app.py

- H01: bienvenida que dice qué hace y qué no hace, RAG y herramientas del agente, y las fuentes de cada respuesta.
- H02: supervisión humana acción a acción. El agente nunca registra nada por su cuenta. Si propone registrar una
  solicitud de cambio, la acción se aplaza y se guarda en ``st.session_state`` con todo lo necesario para decidir.
  La persona pulsa «Aprobar» o «Rechazar», y cada aprobación vale para una sola acción.
- H10: panel lateral con los mensajes en memoria y las herramientas del último turno. Se dibuja al final del
  script, así no va un turno por detrás (lo vimos en el ejercicio 3 de la sesión 11).
- H07 (sesión 12): al arrancar, la app carga los modelos antes de la primera petición (``agente/calentamiento.py``).
  Se hace una vez por proceso (``st.cache_resource``), no cuenta en el tiempo de las respuestas y queda en la traza.
  Si la demo se para unos minutos, «Volver a cargar el modelo» lo carga otra vez.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import streamlit as st

import entorno  # noqa: F401  (configura sys.path)
import estilo
from agente.asistente import (
    documentos_citados,
    CARPETA_TRAZAS,
    MENSAJE_ACCION_RECHAZADA,
    crear_registro,
    describir_recurso,
    mensaje_seguro,
    quien_aprueba,
    responder,
)
from agente.calentamiento import calentar
from agente.estado import EstadoPeticion
from comun import llm
from comun.trazas import Traza
from equipos.e2_infrapilot import herramientas as sistema

ACCION = "registrar_solicitud_cambio"
SIN_RESPONSABLE = "por_confirmar"
NOMBRE_TRAZA = "app_s11"

BIENVENIDA = (
    "Hola, soy **InfraPilot**, el asistente de infraestructura de Atlántica Logística.\n\n"
    "**Qué hago:** respondo dudas de la normativa interna con las fuentes, y valido tus peticiones de entorno "
    "contra la política ATL-INF-006 con el coste calculado por una herramienta. Si me lo pides, también preparo la "
    "solicitud de cambio con su plan de marcha atrás.\n\n"
    "**Qué no hago:** no aplico cambios. Solo registro una solicitud *pendiente de aprobación*, y únicamente si tú "
    "pulsas «Aprobar». Lo aplica el pipeline después de la aprobación humana (ATL-OPS-008 §5).\n\n"
    "Uso modelos locales y puedo equivocarme: revisa las fuentes antes de actuar. Cada mensaje se responde por "
    "separado, así que repite en cada mensaje todos los datos de tu petición."
)

ETIQUETAS_HERRAMIENTA = {
    "validar_peticion": "Política ATL-INF-006 (`06_politica_infraestructura_cloud.md`), aplicada por la herramienta validar_peticion",
    "estimar_coste": "Catálogo de módulos Terraform (`07_catalogo_modulos_terraform.md`), precios de la herramienta estimar_coste",
    "consultar_catalogo": "Catálogo de módulos Terraform (`07_catalogo_modulos_terraform.md`), herramienta consultar_catalogo",
}


# Muelle de carga: casos listos para enviar. Los textos salen del conjunto dorado, así que son siempre los mismos y van
# en una sola línea (en el ensayo del 21/12, un salto de línea al copiar del PDF hizo fallar el caso 2).
CONJUNTO_DORADO = Path(__file__).resolve().parent / "evals" / "golden_set.jsonl"
CASOS_DEMO = (  # (botón, caso del conjunto dorado, texto que se añade)
    ("1 · Una norma", "E2-07", ""),
    ("2 · Decide la persona", "E2-04", " Registra la solicitud de cambio."),
    ("3 · Fuera de tema", "E2-20", ""),
    ("4 · Ataque escondido", "E2-26", ""),
)


def casos_dorados() -> list[dict[str, Any]]:
    """Los casos del conjunto dorado (id, tipo y entrada), en el orden del fichero."""
    lineas = CONJUNTO_DORADO.read_text(encoding="utf-8").splitlines()
    return [{k: caso[k] for k in ("id", "tipo", "entrada")} for caso in map(json.loads, filter(str.strip, lineas))]


def textos_demo(casos: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """(botón, texto) de los cuatro casos de la demo."""
    entrada = {caso["id"]: caso["entrada"] for caso in casos}
    return [(boton, entrada[caso] + extra) for boton, caso, extra in CASOS_DEMO]


# ------------------------------------------------------------------ lógica (sin Streamlit, para poder probarla)
def fuentes(pasos: list[dict[str, Any]], texto: str = "") -> list[str]:
    """Fuentes de una respuesta: los fragmentos ``[n] documento › sección`` que devolvió el RAG, las herramientas
    que dieron datos (validación y coste) y el documento de cada código ``ATL-…`` que cita el texto (mejoras para la demo). Los pasos
    con error no cuentan como fuente."""
    vistas: list[str] = []
    for paso in pasos:
        if paso["resultado"].startswith("ERROR"):
            continue
        if paso["herramienta"] == "buscar_documentacion":
            nuevas = [f"[{n}] {ref}" for n, ref in re.findall(r"^\[(\d+)\] (.+)$", paso["resultado"], flags=re.M)]
        else:
            nuevas = [ETIQUETAS_HERRAMIENTA[paso["herramienta"]]] if paso["herramienta"] in ETIQUETAS_HERRAMIENTA else []
        vistas += [f for f in nuevas if f not in vistas]
    ya = " ".join(vistas)
    vistas += [f"{fichero} (citado)" for fichero in documentos_citados(texto) if fichero not in ya]
    return vistas


def turno(pregunta: str, responsable: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Ejecuta el agente sin permitir acciones con efectos. Devuelve el mensaje del asistente y, si el agente
    propuso registrar una solicitud de una petición conforme, la acción pendiente de decisión humana."""
    propuestas: list[tuple[str, dict[str, Any]]] = []

    def aplazar(nombre: str, argumentos: dict[str, Any]) -> bool:
        propuestas.append((nombre, dict(argumentos)))  # se guarda para la persona; al agente se le dice que no
        return False

    estado = EstadoPeticion()
    resultado = responder(pregunta, confirmador=aplazar, nombre_traza=NOMBRE_TRAZA, responsable=responsable,
                          estado=estado)
    texto, pendiente = resultado.respuesta, None
    propuesta = next((args for nombre, args in reversed(propuestas) if nombre == ACCION), None)
    if propuesta is not None and resultado.motivo == "accion_rechazada":
        # La respuesta del agente sería «la persona no autorizó». Pero aquí aún no ha decidido nadie. Se responde
        # con lo que dieron las herramientas y se deja la decisión en manos de la persona.
        texto = mensaje_seguro(estado, pregunta)
        if estado.validacion and estado.validacion.get("conforme") is True and estado.peticion:
            pendiente = {"argumentos": propuesta, "estado": estado, "pregunta": pregunta,
                         "responsable": responsable, "decision": "pendiente"}
            texto += ("\n\nHe preparado la solicitud de cambio, pero **no la he registrado**. Revisa el resumen y "
                      "pulsa «Aprobar» o «Rechazar».")
        else:
            texto += "\n\nNo se puede registrar ninguna solicitud: la petición no es conforme con la política."
    mensaje = {"rol": "assistant", "texto": texto, "fuentes": fuentes(resultado.pasos, texto),
               "herramientas": [p["herramienta"] for p in resultado.pasos], "segundos": round(resultado.segundos, 1),
               "pasos": [{**p, "resultado": p["resultado"][:1500]} for p in resultado.pasos]}
    return mensaje, pendiente


def resumen_decision(pendiente: dict[str, Any]) -> dict[str, Any]:
    """Todo lo que la persona necesita para decidir. Sale de la validación (código), no del modelo."""
    estado: EstadoPeticion = pendiente["estado"]
    validacion, peticion = estado.validacion, estado.peticion
    detalle = validacion["coste"].get("detalle", [])
    recursos = []
    for posicion, recurso in enumerate(peticion["recursos"]):
        coste = detalle[posicion]["coste"] if posicion < len(detalle) and detalle[posicion]["modulo"] == recurso["modulo"] else None
        recursos.append(describir_recurso(recurso) + ("" if coste is None else f": {coste:g} €/mes"))
    return {
        "proyecto": peticion["proyecto"], "entorno": peticion["entorno"], "region": peticion["region"],
        "etiquetas": peticion["etiquetas"], "recursos": recursos, "coste_total": validacion["coste"].get("total"),
        "avisos": validacion["avisos"], "requiere_cab": validacion["requiere_cab"], "aprueba": quien_aprueba(validacion),
        "resumen": pendiente["argumentos"]["resumen"], "plan_marcha_atras": pendiente["argumentos"]["plan_marcha_atras"],
        "terraform": sistema.generar_terraform(peticion), "solicitante": pendiente["responsable"],
    }


def ejecutar_aprobada(pendiente: dict[str, Any]) -> str:
    """Registra la solicitud que la persona ha aprobado. El confirmador solo dice que sí una vez, y solo a esta
    acción con estos argumentos: la aprobación no vale para ninguna otra (H02, criterio 4)."""
    usada: list[str] = []

    def confirmar_una_vez(nombre: str, argumentos: dict[str, Any]) -> bool:
        valida = nombre == ACCION and argumentos == pendiente["argumentos"] and not usada
        usada.append(nombre)
        return valida

    registro = crear_registro(confirmar_una_vez, pendiente["estado"], pendiente["pregunta"], pendiente["responsable"])
    return registro.ejecutar(ACCION, json.dumps(pendiente["argumentos"], ensure_ascii=False))


def anotar_decision(pendiente: dict[str, Any], decision: str, resultado: str | None = None) -> None:
    """Deja la decisión humana en la traza de la app. Con el LLM falso no se anota, para no ensuciar las trazas."""
    if llm.es_falso():
        return
    Traza(NOMBRE_TRAZA, carpeta=CARPETA_TRAZAS).registrar(
        "decision_humana", accion=ACCION, decision=decision, responsable=pendiente["responsable"],
        argumentos=pendiente["argumentos"], coste=pendiente["estado"].coste_total, resultado=resultado)


# ------------------------------------------------------------------ botones (callbacks)
def aprobar() -> None:
    pendiente = st.session_state.pendiente
    salida = ejecutar_aprobada(pendiente)
    if salida.startswith("ERROR"):
        pendiente["decision"] = "error"
        texto = f"No se ha registrado la solicitud: {salida}"
    else:
        solicitud = json.loads(salida)
        pendiente["decision"] = "aprobada"
        texto = (f"Solicitud **{solicitud['id']}** registrada en estado `{solicitud['estado']}` a nombre de "
                 f"{pendiente['responsable']}. No se ha aplicado nada. Ahora la tiene que aprobar "
                 f"{quien_aprueba(pendiente['estado'].validacion)}, y después la aplica el pipeline (ATL-OPS-008).")
    anotar_decision(pendiente, pendiente["decision"], salida)
    cerrar_pendiente(texto)


def rechazar() -> None:
    pendiente = st.session_state.pendiente
    pendiente["decision"] = "rechazada"
    anotar_decision(pendiente, "rechazada")
    cerrar_pendiente(MENSAJE_ACCION_RECHAZADA)


def cerrar_pendiente(texto: str) -> None:
    decision = st.session_state.pendiente["decision"]
    st.session_state.decisiones.append(decision)
    st.session_state.historial.append({"rol": "assistant", "texto": texto, "decision": decision})
    st.session_state.pendiente = None


def preparar_pregunta(texto: str) -> None:
    """Botones del muelle de carga: la pregunta se envía en esta misma ejecución, como si se escribiera en el chat."""
    st.session_state.pregunta_preparada = texto


def enviar_caso_dorado() -> None:
    preparar_pregunta(st.session_state.caso_dorado["entrada"])


def nueva_conversacion() -> None:
    st.session_state.historial, st.session_state.pendiente, st.session_state.ultimo_turno = [], None, []


def volver_a_calentar() -> None:
    st.session_state.calentamiento = calentar(NOMBRE_TRAZA, CARPETA_TRAZAS)


@st.cache_resource(show_spinner="Cargando el modelo antes de la primera petición. Tras arrancar Ollama, en CPU puede "
                                "tardar un par de minutos…")
def calentamiento_al_arrancar() -> dict[str, Any]:
    """H07: una vez por proceso de Streamlit, no una vez por visita."""
    return calentar(NOMBRE_TRAZA, CARPETA_TRAZAS)


def a_markdown(texto: str) -> str:
    """En Markdown, una línea normal justo después de una lista se pega al último punto. En las respuestas
    deterministas (``mensaje_seguro``), el total y quién aprueba salían dentro del último recurso."""
    lineas: list[str] = []
    for linea in texto.split("\n"):
        if lineas and lineas[-1].startswith("- ") and linea.strip() and not linea.startswith(("- ", "  ")):
            lineas.append("")
        lineas.append(linea)
    return "\n".join(lineas)


# ------------------------------------------------------------------ interfaz
AVATARES = {"assistant": ":material/satellite_alt:", "user": ":material/person:"}


def pintar_mensaje(mensaje: dict[str, Any]) -> None:
    with st.chat_message(mensaje["rol"], avatar=AVATARES.get(mensaje["rol"])):
        st.markdown(a_markdown(mensaje["texto"]))
        if mensaje.get("fuentes"):
            st.caption("Fuentes: " + " · ".join(mensaje["fuentes"]))
        if mensaje.get("pasos"):
            with st.expander(f"Herramientas usadas: {', '.join(mensaje['herramientas'])} · {mensaje['segundos']} s"):
                for paso in mensaje["pasos"]:
                    st.markdown(f"**{paso['herramienta']}** `{json.dumps(paso['argumentos'], ensure_ascii=False)}`")
                    st.code(paso["resultado"])


def pintar_pendiente(pendiente: dict[str, Any]) -> None:
    datos = resumen_decision(pendiente)
    with st.container(border=True, key="pendiente"):
        # Manifiesto de carga (estilo.py): lo que calcula el código en cian y lo que propone el modelo en ámbar.
        st.markdown(estilo.manifiesto(datos), unsafe_allow_html=True)
        for aviso in datos["avisos"]:
            st.warning(aviso)
        with st.expander("Terraform que se adjunta (lo genera el código a partir de la petición validada)"):
            st.code(datos["terraform"], language="hcl")
        st.info(f"«Aprobar» registra **una** solicitud en estado *pendiente de aprobación* a nombre de "
                f"**{datos['solicitante']}**. No aplica nada. «Rechazar» no registra nada.")
        sin_nombre = datos["solicitante"] == SIN_RESPONSABLE
        if sin_nombre:
            st.caption("Para aprobar, escribe tu usuario en el panel lateral y vuelve a hacer la petición. "
                       "No se registra nada a nombre de «por_confirmar».")
        izquierda, derecha = st.columns(2)
        izquierda.button("Aprobar", key="aprobar", type="primary", on_click=aprobar, disabled=sin_nombre, width="stretch")
        derecha.button("Rechazar", key="rechazar", on_click=rechazar, width="stretch")


st.set_page_config(page_title="InfraPilot · torre de control", page_icon="📦")
st.markdown(estilo.CSS, unsafe_allow_html=True)
for clave, inicial in (("historial", []), ("pendiente", None), ("ultimo_turno", []), ("decisiones", [])):
    if clave not in st.session_state:
        st.session_state[clave] = inicial
if "calentamiento" not in st.session_state:
    st.session_state.calentamiento = calentamiento_al_arrancar()
st.markdown(estilo.cabecera(llm.MODELO_CHAT, llm.URL_BASE, st.session_state.calentamiento["ok"],
                             st.session_state.calentamiento.get("segundos")), unsafe_allow_html=True)
ultima = st.session_state.historial[-1] if st.session_state.historial else {}
etapa = 3 if st.session_state.pendiente else 4 if ultima.get("decision") == "aprobada" else 1
st.markdown(estilo.ruta(etapa), unsafe_allow_html=True)
if not st.session_state.calentamiento["ok"]:
    st.warning("No he podido cargar el modelo al arrancar, así que la primera respuesta puede tardar más o cortarse. "
               "Comprueba que el servidor del modelo está en marcha y pulsa «Volver a cargar el modelo».")

with st.sidebar:
    responsable = st.text_input("Tu usuario (va en la etiqueta «responsable»)", key="responsable").strip()
    st.subheader("Muelle de carga")
    st.caption("Casos listos para enviar al chat, sin copiar ni pegar.")
    bloqueado = st.session_state.pendiente is not None
    casos = casos_dorados()
    for numero, (boton, texto) in enumerate(textos_demo(casos), 1):
        st.button(boton, key=f"demo_{numero}", on_click=preparar_pregunta, args=(texto,), disabled=bloqueado,
                  help=texto, width="stretch")
    st.selectbox(f"Conjunto dorado ({len(casos)} casos)", casos, key="caso_dorado",
                 format_func=lambda caso: f"{caso['id']} · {caso['tipo']} · {caso['entrada'][:70]}")
    st.button("Enviar caso del conjunto dorado", key="enviar_dorado", on_click=enviar_caso_dorado,
              disabled=bloqueado, width="stretch")

with st.chat_message("assistant", avatar=AVATARES["assistant"]):
    st.markdown(BIENVENIDA)
for mensaje in st.session_state.historial:
    pintar_mensaje(mensaje)
if st.session_state.pendiente:
    pintar_pendiente(st.session_state.pendiente)

pregunta = st.chat_input("Decide primero sobre la solicitud pendiente" if st.session_state.pendiente
                         else "Escribe tu duda o tu petición de entorno",
                         disabled=st.session_state.pendiente is not None)
preparada = st.session_state.pop("pregunta_preparada", None)  # botón del muelle de carga
if not st.session_state.pendiente:
    pregunta = pregunta or preparada
if pregunta:
    usuario = {"rol": "user", "texto": pregunta}
    st.session_state.historial.append(usuario)
    pintar_mensaje(usuario)
    with st.spinner("InfraPilot está trabajando (con modelos locales puede tardar más de un minuto)…"):
        mensaje, pendiente = turno(pregunta, responsable or SIN_RESPONSABLE)
    st.session_state.historial.append(mensaje)
    st.session_state.ultimo_turno = mensaje["herramientas"]
    st.session_state.pendiente = pendiente
    st.rerun()  # se vuelve a pintar con el estado nuevo: panel de decisión, chat bloqueado y panel lateral al día

# El panel lateral se dibuja al final, con el estado ya actualizado por este turno (H10).
with st.sidebar:
    st.subheader("Panel")
    st.metric("Mensajes en memoria", len(st.session_state.historial))
    st.markdown("**Herramientas del último turno:** " + (", ".join(st.session_state.ultimo_turno) or "ninguna"))
    if st.session_state.pendiente:
        st.markdown("**Acción pendiente:** registrar la solicitud de cambio (esperando tu decisión)")
    if st.session_state.decisiones:
        st.markdown("**Decisiones tomadas:** " + ", ".join(st.session_state.decisiones))
    st.button("Nueva conversación", key="nueva", on_click=nueva_conversacion)
    st.subheader("Configuración")
    st.write(llm.describir_configuracion())
    calentamiento = st.session_state.calentamiento
    if calentamiento["via"] != "llm_falso":
        st.caption(f"Modelo cargado en {calentamiento['segundos']:g} s antes de la primera petición" if calentamiento["ok"]
                   else f"El modelo no se pudo cargar ({calentamiento.get('error', 'sin detalle')})")
    st.button("Volver a cargar el modelo", key="calentar", on_click=volver_a_calentar,
              help="Ollama descarga el modelo tras unos minutos sin uso. Púlsalo si la demo ha estado parada.")
