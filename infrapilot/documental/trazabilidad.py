"""Trazabilidad de la solicitud de cambio: cada dato con su fuente y comprobación de que aparece en ella.

Todo es código, sin LLM. Se usa así:

    from documental.trazabilidad import problemas_trazabilidad, ventana_propuesta
    ventana = ventana_propuesta("2026-12-17T12:40:00", "pro")   # Dato con su fuente
    problemas = problemas_trazabilidad(solicitud)               # [] si todo se puede rastrear

Qué sección lleva cada fuente:
- documento: «§3», o el nombre del apartado si no va numerado («vm_linux» en 07_catalogo_modulos_terraform.md).
- herramienta: el campo del resultado, con puntos para bajar de nivel: «total», «coste.total». En una lista de
  recursos se elige por módulo: «detalle.red_base». Si devuelve texto (generar_terraform), no hace falta.
- peticion: el campo extraído. «entorno» se compara por significado: «producción» es pro. «responsable» es la
  identidad de quien registra: no está en el texto y se compara con ``metadatos["responsable"]``.

Supuestos (la norma no lo aclara):
- La semana del Black Friday va de lunes a domingo, con el viernes que sigue al cuarto jueves de noviembre.
- El CAB se reúne todos los jueves, también durante los cierres del §3.

Límite: comprueba que el valor ESTÁ en su fuente, no que signifique lo que dice la clave.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from agente.asistente import NUMEROS, detectar_entorno
from documental.modelo import DOCUMENTOS, NORMA, Dato, Fuente, SolicitudCAB

CLAVE_VENTANA = "ventana"
ENTORNOS = ("dev", "pre", "pro")
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MARTES, JUEVES = 1, 3
HORA_LIMITE = time(14, 0)  # §2: registro «antes del martes a las 14:00»

NO_APLICA = "No aplica: no es un cambio en producción"
FUENTE_VENTANA = Fuente("documento", NORMA, "§3")
FUENTE_NO_APLICA = Fuente("documento", NORMA, "§1")
# La ventana se calcula: la fecha no está escrita en la norma. Lo que tiene que estar es la regla de la que sale.
REGLAS_VENTANA = {FUENTE_VENTANA: "martes y jueves de 22:00 a 02:00", FUENTE_NO_APLICA: "cambio planificado en producción"}


# ------------------------------------------------------------------ ventana de cambio

def _en_cierre(dia: date) -> bool:
    """§3: del 15 de diciembre al 7 de enero y la semana del Black Friday solo se admiten emergencias.

    Supuesto: la semana del Black Friday va de lunes a domingo, con el viernes que sigue al cuarto jueves de
    noviembre."""
    if (dia.month, dia.day) >= (12, 15) or (dia.month, dia.day) <= (1, 7):
        return True
    primero = date(dia.year, 11, 1)
    cuarto_jueves = primero + timedelta(days=(JUEVES - primero.weekday()) % 7 + 21)
    lunes = cuarto_jueves - timedelta(days=JUEVES)
    return lunes <= dia <= lunes + timedelta(days=6)


def ventana_propuesta(fecha_registro: str | datetime, entorno: str) -> Dato:
    """Primera ventana válida para un cambio normal registrado en ``fecha_registro`` (hora local, ISO con hora).

    1. Solo los cambios en producción tienen ventana (§1 y §3): en dev y pre, «No aplica».
    2. El CAB es el jueves a las 10:00 y se registra antes del martes a las 14:00 de esa semana (§2); si no da
       tiempo, es el CAB de la semana siguiente.
    3. La ventana es el primer martes o jueves a las 22:00 DESPUÉS de ese CAB (§3). En una semana normal es el
       mismo jueves: el martes todavía no hay aprobación.
    4. Se saltan los cierres del §3, también si la ventana empieza antes y termina dentro (de 22:00 a 02:00).

    Supuesto: el CAB se reúne todos los jueves, también durante los cierres."""
    if entorno not in ENTORNOS:
        raise ValueError(f"Entorno desconocido: {entorno!r}. Válidos: {ENTORNOS}")
    if entorno != "pro":
        return Dato(CLAVE_VENTANA, NO_APLICA, FUENTE_NO_APLICA)
    if isinstance(fecha_registro, str):
        if len(fecha_registro.strip()) <= len("2026-12-17"):  # sin hora no se sabe si llega al martes a las 14:00
            raise ValueError(f"fecha_registro necesita la hora: {fecha_registro!r}")
        fecha_registro = datetime.fromisoformat(fecha_registro.strip())
    lunes = fecha_registro.date() - timedelta(days=fecha_registro.weekday())
    limite = datetime.combine(lunes + timedelta(days=MARTES), HORA_LIMITE)
    dia = lunes + timedelta(days=JUEVES)  # el CAB
    if fecha_registro.replace(tzinfo=None) >= limite:
        dia += timedelta(days=7)
    while dia.weekday() not in (MARTES, JUEVES) or _en_cierre(dia) or _en_cierre(dia + timedelta(days=1)):
        dia += timedelta(days=1)
    return Dato(CLAVE_VENTANA, f"{DIAS[dia.weekday()]} {dia:%d/%m/%Y}, de 22:00 a 02:00", FUENTE_VENTANA)


# ------------------------------------------------------------------ normalización y comparación

_NUMERO = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
_EUROS = re.compile(rf"(?<![\w.,])({_NUMERO})\s*(?:€|eur\b|euros?\b)(?:\s*/\s*mes\b)?")


def _numero(texto: str) -> Decimal:
    """«1.234,50» → 1234.5 · «755,00» → 755 · «755.0» → 755 · «1.234» → 1234."""
    if "," in texto or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", texto):
        texto = texto.replace(".", "").replace(",", ".")
    return Decimal(texto)


def normalizar(texto: str) -> str:
    """Sin mayúsculas, tildes, negritas ni espacios de más, y con los importes iguales («755,00 €» → «755 €»)."""
    texto = unicodedata.normalize("NFD", str(texto).lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"\s+", " ", re.sub(r"[*`]", "", texto)).strip()
    return _EUROS.sub(lambda m: f"{_numero(m[1]).normalize():f} €", texto)


def _contiene(valor: str, texto: str) -> bool:
    """True si el valor aparece entero en el texto: «30» no está en «300», ni «t3» en «t3.medium»."""
    valor, texto = normalizar(valor), normalizar(texto)
    if not valor:
        return False
    antes = r"(?<!\w)(?<!\w[.\-/])(?<!\d[,:])"
    despues = r"(?!\w)(?![.\-/]\w)(?![,:]\d)"
    return re.search(antes + re.escape(valor) + despues, texto) is not None


def _coincide(valor: str, resultado: Any) -> bool:
    """Compara un valor escrito con lo que devolvió la herramienta (o con algo de dentro, si es una lista)."""
    escrito = normalizar(valor)
    if isinstance(resultado, bool):
        return escrito in (("si", "true") if resultado else ("no", "false"))
    if isinstance(resultado, (int, float)):
        numero = re.fullmatch(rf"({_NUMERO})(?: €)?", escrito)
        return numero is not None and _numero(numero[1]) == Decimal(str(resultado))
    if isinstance(resultado, (dict, list)):
        if not resultado:
            return escrito in ("ninguno", "ninguna")  # p. ej., incumplimientos: []
        hijos = resultado.values() if isinstance(resultado, dict) else resultado
        return any(_coincide(valor, hijo) for hijo in hijos)
    return resultado is not None and _contiene(valor, str(resultado))


# ------------------------------------------------------------------ fuentes

class FuenteInexistente(LookupError):
    """La fuente del dato no existe: ni el fichero, ni la sección, ni la herramienta, ni el campo."""


def _seccion_documento(fuente: Fuente, documentos: Path) -> str:
    """Texto del apartado, de su título al siguiente del mismo nivel o superior."""
    ruta = documentos / fuente.referencia
    if Path(fuente.referencia).name != fuente.referencia or not ruta.is_file():
        raise FuenteInexistente(f"no existe el documento {fuente.referencia}")
    if not fuente.seccion:
        raise FuenteInexistente(f"falta la sección de {fuente.referencia}")
    buscada = normalizar(fuente.seccion)
    numero = re.fullmatch(r"§\s*(\d+(?:\.\d+)*)", buscada)
    nivel, lineas = 0, []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        titulo = re.match(r"(#+)\s+(.*)", linea)
        if nivel and titulo and len(titulo[1]) <= nivel:
            break
        if nivel:
            lineas.append(linea)
        elif titulo:
            texto = normalizar(titulo[2])
            if (re.match(rf"{re.escape(numero[1])}\.?\s", texto) if numero
                    else buscada in (texto, texto.split(" · ")[0])):
                nivel = len(titulo[1])
                lineas.append(titulo[2])
    if not nivel:
        raise FuenteInexistente(f"{fuente.referencia} no tiene la sección {fuente.seccion}")
    return "\n".join(lineas)


def _campo_herramienta(fuente: Fuente, resultados: dict[str, Any]) -> Any:
    """Lo que devolvió la herramienta en el campo ``seccion`` («coste.total», «detalle.red_base»)."""
    if fuente.referencia not in resultados:
        raise FuenteInexistente(f"no hay resultado de la herramienta {fuente.referencia}")
    valor = resultados[fuente.referencia]
    if isinstance(valor, str) and valor.lstrip().startswith(("{", "[")):
        try:
            valor = json.loads(valor)  # el registro de herramientas devuelve JSON como texto
        except ValueError:
            pass
    if not fuente.seccion:
        if isinstance(valor, (dict, list)):
            raise FuenteInexistente(f"falta el campo de {fuente.referencia}")
        return valor
    for parte in fuente.seccion.split("."):
        if isinstance(valor, dict) and parte in valor:
            valor = valor[parte]
        elif isinstance(valor, list) and (del_modulo := [x for x in valor if isinstance(x, dict) and x.get("modulo") == parte]):
            valor = del_modulo
        else:
            raise FuenteInexistente(f"{fuente.referencia} no devolvió el campo {fuente.seccion}")
    return valor


def _en_peticion(dato: Dato, solicitud: SolicitudCAB) -> bool:
    peticion = solicitud.metadatos.get("peticion")
    if dato.fuente.referencia != solicitud.id_entrada or not peticion:
        raise FuenteInexistente(f"no hay texto de la petición {dato.fuente.referencia}")
    if dato.fuente.seccion == "responsable":  # quien registra: lo pone la sesión, no el texto
        responsable = normalizar(solicitud.metadatos.get("responsable") or "")
        if not responsable:
            raise FuenteInexistente("no consta quién registra la solicitud")
        return normalizar(dato.valor) == responsable
    if dato.fuente.seccion == "entorno":
        return detectar_entorno(peticion) == (detectar_entorno(dato.valor) or "")
    if _contiene(dato.valor, peticion):
        return True
    en_letra = NUMEROS.get(int(dato.valor)) if re.fullmatch(r"[0-9]{1,2}", dato.valor.strip()) else None
    return en_letra is not None and _contiene(en_letra, peticion)  # «dos máquinas» → 2


def _ventana_correcta(dato: Dato, solicitud: SolicitudCAB, documentos: Path) -> bool:
    """La regla está en la norma y la fecha es la que sale de aplicarla a ``fecha_registro``."""
    seccion = _seccion_documento(dato.fuente, documentos)
    try:
        esperada = ventana_propuesta(str(solicitud.metadatos["fecha_registro"]), solicitud.metadatos["entorno"])
    except (KeyError, ValueError):
        return False  # sin fecha de registro o sin entorno no se puede comprobar
    return (dato.fuente == esperada.fuente and normalizar(dato.valor) == normalizar(esperada.valor)
            and _contiene(REGLAS_VENTANA[esperada.fuente], seccion))


def _comprobar(dato: Dato, solicitud: SolicitudCAB, documentos: Path) -> bool:
    """Como ``aparece_en_fuente``, pero lanza ``FuenteInexistente`` si no hay dónde mirar."""
    if dato.fuente.tipo == "documento":
        if dato.clave == CLAVE_VENTANA:
            return _ventana_correcta(dato, solicitud, documentos)
        return _contiene(dato.valor, _seccion_documento(dato.fuente, documentos))
    if dato.fuente.tipo == "herramienta":
        return _coincide(dato.valor, _campo_herramienta(dato.fuente, solicitud.metadatos.get("resultados") or {}))
    if dato.fuente.tipo == "peticion":
        return _en_peticion(dato, solicitud)
    return False  # llm: no es una fuente que se pueda comprobar


def aparece_en_fuente(dato: Dato, solicitud: SolicitudCAB, documentos: Path = DOCUMENTOS) -> bool:
    """True si el valor del dato está en su fuente. Los originales salen de ``solicitud.metadatos``: ``peticion``,
    ``resultados``, ``responsable`` y, para la ventana, ``fecha_registro`` y ``entorno``. Con fuente «llm» siempre es False."""
    try:
        return dato.fuente is not None and _comprobar(dato, solicitud, documentos)
    except FuenteInexistente:
        return False


def _cifras_sin_respaldo(dato: Dato, solicitud: SolicitudCAB) -> list[str]:
    """Cifras de un texto del LLM que no están ni en la petición ni en los datos con fuente comprobable."""
    respaldo = [str(solicitud.metadatos.get("peticion") or "")]
    respaldo += [d.valor for d in solicitud.datos if d.fuente is not None and d.fuente.tipo != "llm"]
    # (?<!\w-): el 2 de «eu-south-2» es parte de un nombre. «-5 %» y «10-20» sí son cifras.
    cifras = re.findall(r"(?<![\w.])(?<!\w-)\d+(?:[.,:/-]\d+)*(?: €)?(?!\w)", normalizar(dato.valor))
    return [c for c in dict.fromkeys(cifras) if not any(_contiene(c, r) for r in respaldo)]


def problemas_trazabilidad(solicitud: SolicitudCAB, documentos: Path = DOCUMENTOS) -> list[str]:
    """Lista de problemas (vacía si todo se puede rastrear). Por cada dato:

    - «Sin valor» o «Sin fuente».
    - «Fuente inexistente»: no existe el documento, la sección, la herramienta, el campo o la petición.
    - «No está en su fuente»: la fuente existe, pero no dice eso.
    - «Cifra del LLM sin respaldo»: un texto del LLM con una cifra que no sale de ningún otro dato.
    - «No aparece en el documento»: el dato no está en ``solicitud.texto``.
    Una solicitud sin datos también es un problema: no hay nada que rastrear."""
    if not solicitud.datos:
        return ["La solicitud no tiene datos con fuente"]
    problemas: list[str] = []
    for dato in solicitud.datos:
        if not dato.valor.strip():
            problemas.append(f"Sin valor: {dato.clave}")
            continue
        nombre = f"{dato.clave} = «{dato.valor if len(dato.valor) <= 60 else dato.valor[:57] + '...'}»"
        if dato.fuente is None:
            problemas.append(f"Sin fuente: {nombre}")
        elif dato.fuente.tipo == "llm":
            problemas += [f"Cifra del LLM sin respaldo: {c} en {dato.clave}" for c in _cifras_sin_respaldo(dato, solicitud)]
        else:
            try:
                if not _comprobar(dato, solicitud, documentos):
                    problemas.append(f"No está en su fuente: {nombre} ({dato.fuente})")
            except FuenteInexistente as error:
                problemas.append(f"Fuente inexistente: {nombre}: {error}")
        if not _contiene(dato.valor, solicitud.texto):
            problemas.append(f"No aparece en el documento: {nombre}")
    return problemas
