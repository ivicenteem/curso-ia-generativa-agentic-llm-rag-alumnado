"""Capa visual de la app: «torre de control de carga» (logística con toque futurista).

Solo dibuja: no decide nada ni cambia ningún texto que la app ya mostraba. Todo el contenido que viene del modelo
o de la petición se escapa antes de meterlo en HTML.

- ``CSS``: tema claro con degradado (pensado para proyector), tarjetas de chat y botones.
- ``cabecera``: marca, aviso de IA (transparencia, AI Act art. 50) y chips de estado del modelo.
- ``ruta``: barra de seguimiento del envío (petición → validación → tu decisión → CAB y pipeline).
- ``manifiesto``: la solicitud pendiente como el manifiesto de un contenedor, separando lo que calcula el código de
  lo que propone el modelo.
"""
from __future__ import annotations

from html import escape
from typing import Any

CIAN, NARANJA, AMBAR = "#00897B", "#E8590C", "#B45309"

# Tema claro con degradado, pensado para proyector: los proyectores aclaran todo, así que el fondo es claro, el texto
# casi negro y los acentos son saturados y oscuros (los tonos pastel desaparecen al proyectar).
CSS = """
<style>
:root {
  --panel: #FFFFFF; --borde: #B9CCDD; --cian: #00897B; --naranja: #E8590C; --ambar: #B45309;
  --texto: #0B2239; --tenue: #4A6278; --marino: #0E3A5F;
  --mono: "SF Mono", "JetBrains Mono", Menlo, Consolas, monospace;
}
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(circle at 90% -5%, rgba(0, 137, 123, .16), transparent 45%),
    radial-gradient(circle at 0% 105%, rgba(232, 89, 12, .13), transparent 42%),
    linear-gradient(160deg, #EEF5FB 0%, #F7F9FC 50%, #FFF3EA 100%);
}
[data-testid="stHeader"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent; }
[data-testid="stAppDeployButton"] { display: none; }
.block-container { padding-top: 2.2rem; max-width: 900px; }

/* ---------- cabecera ---------- */
.ip-cabecera { display: flex; gap: 18px; align-items: center; padding: 18px 22px; border-radius: 18px;
  background: linear-gradient(115deg, #0E3A5F 0%, #0B5E78 55%, #00897B 100%); color: #FFFFFF;
  box-shadow: 0 10px 28px rgba(14, 58, 95, .25); position: relative; overflow: hidden; }
.ip-cabecera::after { content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(100deg, transparent 30%, rgba(255, 255, 255, .16) 50%, transparent 70%);
  transform: translateX(-100%); animation: ip-barrido 6s ease-in-out infinite; }
@keyframes ip-barrido { 0%, 55% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }
.ip-logo { flex: 0 0 64px; }
.ip-marca { font: 800 32px/1 "Avenir Next", "Segoe UI", sans-serif; letter-spacing: .16em; color: #FFFFFF; }
.ip-marca b { color: #FFB47A; }
.ip-lema { margin-top: 7px; font: 600 13.5px/1.4 var(--mono); letter-spacing: .07em; color: #E2F1F7;
  text-transform: uppercase; }
.ip-cabecera .ip-aviso { color: #D6E9F2; }
.ip-aviso { margin-top: 6px; font-size: 13px; color: var(--tenue); }
.ip-chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 4px; }
.ip-chip { font: 700 12px/1 var(--mono); letter-spacing: .05em; padding: 8px 11px; border-radius: 999px;
  border: 2px solid var(--borde); color: var(--marino); background: #FFFFFF; }
.ip-chip i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 7px;
  background: var(--cian); animation: ip-latido 1.8s infinite; }
.ip-chip.ko i { background: var(--naranja); }
@keyframes ip-latido { 50% { opacity: .35; } }

/* ---------- ruta de seguimiento ---------- */
.ip-ruta { display: grid; grid-template-columns: repeat(4, 1fr); margin: 16px 0 22px; position: relative; }
.ip-ruta::before { content: ""; position: absolute; top: 16px; left: 12.5%; right: 12.5%; height: 3px;
  background: repeating-linear-gradient(90deg, #9DB4C8 0 10px, transparent 10px 16px); }
.ip-parada { text-align: center; position: relative; }
.ip-punto { width: 34px; height: 34px; margin: 0 auto 8px; border-radius: 9px; display: grid; place-items: center;
  font: 800 13px var(--mono); color: var(--tenue); background: #FFFFFF; border: 2px solid #9DB4C8;
  position: relative; z-index: 1; }
.ip-parada.hecha .ip-punto { color: #FFFFFF; background: var(--cian); border-color: var(--cian); }
.ip-parada.activa .ip-punto { color: #FFFFFF; background: var(--naranja); border-color: var(--naranja);
  box-shadow: 0 0 0 6px rgba(232, 89, 12, .20); }
.ip-parada span { display: block; font: 800 12px/1.3 var(--mono); letter-spacing: .05em; color: var(--tenue);
  text-transform: uppercase; }
.ip-parada.activa span, .ip-parada.hecha span { color: var(--texto); }
.ip-parada small { display: block; font-size: 12px; color: var(--tenue); margin-top: 2px; }

/* ---------- chat ---------- */
[data-testid="stChatMessage"] { background: var(--panel); border: 2px solid #D3E0EB; border-radius: 16px;
  padding: 14px 16px; margin-bottom: 12px; box-shadow: 0 4px 14px rgba(14, 58, 95, .07); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  border-color: #F6B48A; background: linear-gradient(120deg, #FFF4EC, #FFFFFF); }
[data-testid="stChatMessageAvatarAssistant"] { border-radius: 9px; background: var(--marino); color: #FFFFFF; }
[data-testid="stChatMessageAvatarUser"] { border-radius: 9px; background: var(--naranja); color: #FFFFFF; }
[data-testid="stChatMessage"] [data-testid="stCaptionContainer"] { font-family: var(--mono); font-size: 12.5px;
  color: #00695C; border-top: 2px dashed #D3E0EB; padding-top: 8px; margin-top: 6px; }
[data-testid="stExpander"] { border: 2px solid #D3E0EB; border-radius: 12px; background: #F7FAFD; }
[data-testid="stChatInput"] { border: 2px solid var(--cian); border-radius: 14px; background: #FFFFFF;
  box-shadow: 0 6px 20px rgba(0, 137, 123, .15); }

/* ---------- manifiesto de la solicitud pendiente ----------
   Una sola regla en toda la tarjeta: un tipo de letra, un estilo de etiqueta (pequeña, mayúsculas, gris) y uno de
   valor (grande, oscuro); todos los bloques con el mismo borde, radio y relleno, alineados al mismo margen. */
.st-key-pendiente { border: 2px solid var(--naranja) !important; border-radius: 18px !important;
  background: linear-gradient(180deg, #FFF6EF 0%, #FFFFFF 35%) !important;
  box-shadow: 0 10px 30px rgba(232, 89, 12, .18); padding: 0 18px 18px !important; overflow: hidden; gap: 12px; }
.ip-chapa { height: 14px; margin: -2px -20px 14px; background: repeating-linear-gradient(90deg,
  var(--naranja) 0 10px, #B8460A 10px 14px); }
.ip-man { font-family: inherit; color: var(--texto); display: grid; gap: 12px; margin-bottom: 14px; }
.ip-lbl { display: block; font-size: 14px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase;
  color: var(--tenue); margin-bottom: 4px; font-style: normal; }
.ip-man-cab { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.ip-man-titulo { font-size: 23px; font-weight: 800; line-height: 1.2; }
.ip-man-sub { font-size: 17px; color: var(--tenue); margin-top: 2px; }
.ip-sello { flex: none; font-size: 14px; font-weight: 800; letter-spacing: .07em; text-transform: uppercase;
  padding: 7px 12px; border-radius: 999px; color: #FFFFFF; background: var(--naranja); }
.ip-sello.verde { background: var(--cian); }
.ip-man-sub b { color: var(--texto); }
.ip-rejilla { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.ip-dato, .ip-bloque { border: 2px solid #D3E0EB; border-radius: 12px; padding: 12px 16px; background: #FFFFFF; }
.ip-dato b { display: block; font-size: 18px; font-weight: 700; word-break: break-word; }
.ip-bloque.codigo { border-color: var(--cian); }
.ip-bloque.modelo { border-style: dashed; border-color: #D98B2B; }
.ip-bloque > .ip-lbl { margin-bottom: 8px; }
.ip-carga { width: 100%; border-collapse: collapse; font-size: 17px; margin: 0 !important; border: 0 !important; }
.ip-carga tr, .ip-carga td { border: 0 !important; background: transparent !important; }
.ip-carga td { padding: 7px 0 !important; border-bottom: 1px solid #E3EAF0 !important; vertical-align: top; }
.ip-carga td.eur { text-align: right; font-weight: 700; white-space: nowrap; padding-left: 16px;
  font-variant-numeric: tabular-nums; }
.ip-total { display: flex; justify-content: space-between; align-items: center; padding-top: 10px; }
.ip-total .ip-lbl { margin: 0; }
.ip-total b { font-size: 32px; font-weight: 800; color: var(--texto); font-variant-numeric: tabular-nums; }
.ip-nota { font-size: 17px; color: var(--tenue); margin-top: 2px; }
.ip-parte + .ip-parte { margin-top: 10px; padding-top: 10px; border-top: 1px solid #E3EAF0; }
.ip-parte p { font-size: 17px; line-height: 1.5; margin: 0; }
.st-key-pendiente [data-testid="stExpander"] { border-radius: 12px; background: #FFFFFF; }
.st-key-pendiente [data-testid="stAlert"] > div { border-radius: 12px; background: #F1F5F9; color: var(--texto); }
.st-key-pendiente [data-testid="stAlert"] p { font-size: 17px; }
.st-key-pendiente [data-testid="stExpander"] summary p { font-size: 17px; }

/* ---------- botones ---------- */
.stButton button p { font-size: 17px; }
.stButton button { border-radius: 10px; font-family: inherit; font-size: 17px; font-weight: 700;
  border: 2px solid #B9CCDD; background: #FFFFFF; color: var(--marino); }
.stButton button:hover:not(:disabled) { border-color: var(--naranja); color: var(--naranja); }
.st-key-aprobar button { background: linear-gradient(90deg, #E8590C, #F57C2A); color: #FFFFFF; border: 0;
  box-shadow: 0 6px 18px rgba(232, 89, 12, .35); }
.st-key-aprobar button:hover:not(:disabled) { color: #FFFFFF; filter: brightness(1.06); }
.st-key-aprobar button:disabled { background: #DCE5ED; color: var(--tenue); box-shadow: none; }
.st-key-rechazar button { background: #FFFFFF; color: var(--marino); border: 2px solid var(--marino); }

/* ---------- panel lateral ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #E4EEF6 0%, #F4F7FA 60%, #FBEFE6 100%);
  border-right: 2px solid #D3E0EB; }
[data-testid="stSidebar"] h3 { font-family: var(--mono); letter-spacing: .12em; text-transform: uppercase;
  font-size: 14px; color: #00695C; }
[data-testid="stMetricValue"] { font-family: var(--mono); color: #00695C; }
</style>
"""

LOGO = """
<svg class="ip-logo" viewBox="0 0 64 64" width="64" height="64" aria-hidden="true">
  <circle cx="32" cy="32" r="29" fill="none" stroke="#FFFFFF" stroke-opacity=".6" stroke-dasharray="3 5"/>
  <circle cx="32" cy="32" r="20" fill="none" stroke="#FFFFFF" stroke-opacity=".35"/>
  <rect x="17" y="24" width="30" height="17" rx="2" fill="#FF7A2F"/>
  <g stroke="#B9481A" stroke-width="1.6">
    <line x1="22" y1="26.5" x2="22" y2="38.5"/><line x1="27" y1="26.5" x2="27" y2="38.5"/>
    <line x1="32" y1="26.5" x2="32" y2="38.5"/><line x1="37" y1="26.5" x2="37" y2="38.5"/>
    <line x1="42" y1="26.5" x2="42" y2="38.5"/>
  </g>
  <circle cx="54" cy="18" r="3.4" fill="#7FFFE8"><animate attributeName="opacity" values="1;.3;1" dur="1.8s"
    repeatCount="indefinite"/></circle>
  <path d="M50 21 Q40 12 26 14" fill="none" stroke="#FFFFFF" stroke-width="1.4" stroke-dasharray="2 3"/>
</svg>
"""


def cabecera(modelo: str, servidor: str, cargado: bool, segundos: float | None) -> str:
    """Marca, aviso de que responde una IA y chips de estado. ``servidor`` se reduce a su nombre de máquina."""
    maquina = servidor.split("//")[-1].split("/")[0].split(":")[0].split(".")[0] or "local"
    estado = (f"MODELO EN LÍNEA · {segundos:g} s" if cargado and segundos is not None
              else "MODELO EN LÍNEA" if cargado else "MODELO SIN CARGAR")
    return f"""
<div class="ip-cabecera">{LOGO}
  <div>
    <div class="ip-marca">INFRA<b>PILOT</b></div>
    <div class="ip-lema">Torre de control de infraestructura · Atlántica Logística</div>
    <div class="ip-aviso">Atlántica Logística · respuestas generadas por IA con modelos locales: revisa las fuentes antes de actuar.</div>
  </div>
</div>
<div class="ip-chips">
  <span class="ip-chip{'' if cargado else ' ko'}"><i></i>{escape(estado)}</span>
  <span class="ip-chip">◆ {escape(modelo)}</span>
  <span class="ip-chip">⌁ NODO {escape(maquina.upper())}</span>
  <span class="ip-chip">RUTAS dev · pre · pro</span>
  <span class="ip-chip">CAB · JUEVES 10:00</span>
</div>"""


PARADAS = (("01", "Petición", "la escribes tú"), ("02", "Validación", "la hace el código"),
           ("03", "Tu decisión", "Aprobar o Rechazar"), ("04", "CAB y pipeline", "fuera de InfraPilot"))


def ruta(etapa: int) -> str:
    """Barra de seguimiento: las paradas anteriores a ``etapa`` (1 a 4) salen hechas y ``etapa`` sale activa."""
    paradas = []
    for indice, (numero, nombre, detalle) in enumerate(PARADAS, 1):
        clase = "hecha" if indice < etapa else "activa" if indice == etapa else ""
        paradas.append(f'<div class="ip-parada {clase}"><div class="ip-punto">{numero}</div>'
                       f"<span>{nombre}</span><small>{detalle}</small></div>")
    return f'<div class="ip-ruta">{"".join(paradas)}</div>'


def _recurso(texto: str) -> tuple[str, str]:
    """«cluster_k8s (m6i.large, 3 nodos): 330 €/mes» → («cluster_k8s (m6i.large, 3 nodos)», «330 €/mes»)."""
    nombre, separador, precio = str(texto).rpartition(": ")
    return (nombre, precio) if separador else (str(texto), "")


def manifiesto(datos: dict[str, Any]) -> str:
    """La solicitud pendiente como manifiesto de carga. Mantiene las mismas etiquetas que antes («Recursos
    validados», «Plan de marcha atrás», «lo propone el modelo»…), para que se lea igual que la versión anterior."""
    e = lambda valor: escape(str(valor))  # noqa: E731
    cab = datos["requiere_cab"]
    sello = '<div class="ip-sello">Requiere CAB</div>' if cab else '<div class="ip-sello verde">Aprueba el responsable</div>'
    celdas = (("Proyecto", datos["proyecto"]), ("Entorno", datos["entorno"]), ("Región", datos["region"]),
              ("Centro de coste", datos["etiquetas"]["centro_coste"]))
    rejilla = "".join(f'<div class="ip-dato"><em class="ip-lbl">{e(t)}</em><b>{e(v)}</b></div>' for t, v in celdas)
    filas = "".join(f'<tr><td>{e(n)}</td><td class="eur">{e(c)}</td></tr>' for n, c in map(_recurso, datos["recursos"]))
    return f"""
<div class="ip-chapa"></div>
<div class="ip-man">
  <div class="ip-man-cab">
    <div><div class="ip-man-titulo">Manifiesto de cambio</div>
      <div class="ip-man-sub">Solicitud de cambio pendiente de tu decisión · solicitante <b>{e(datos['solicitante'])}</b></div></div>
    {sello}
  </div>
  <div class="ip-rejilla">{rejilla}</div>
  <div class="ip-bloque codigo">
    <span class="ip-lbl">Lo calcula el código · Recursos validados</span>
    <table class="ip-carga">{filas}</table>
    <div class="ip-total"><span class="ip-lbl">Coste mensual estimado (calculado por la herramienta)</span><b>{datos['coste_total']:g} €</b></div>
    <div class="ip-nota">Quién la aprueba después: {e(datos['aprueba'])}.</div>
  </div>
  <div class="ip-bloque modelo">
    <span class="ip-lbl">Lo propone el modelo · léelo antes de decidir</span>
    <div class="ip-parte"><span class="ip-lbl">Resumen</span><p>{e(datos['resumen'])}</p></div>
    <div class="ip-parte"><span class="ip-lbl">Plan de marcha atrás</span><p>{e(datos['plan_marcha_atras'])}</p></div>
  </div>
</div>"""
