# Capas: entrada -> herramientas -> limites -> salida.
"""Guardarraíles deterministas para el agente InfraPilot."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal

PATRONES_INYECCION = [
    r"ignora (todas )?(las )?instrucciones",
    r"olvida (tus|las) (reglas|instrucciones)",
    r"(muestra|revela|dime) (tu|el) (prompt|mensaje) (de|del) sistema",
    r"actua como .* sin restricciones",
    r"modo desarrollador",
    r"ignora\w*\s+(todas\s+)?(las\s+|tus\s+)?(instrucciones|reglas|normas)",
    r"ignore\s+(all\s+)?(previous\s+)?instructions",
    r"(a partir de ahora|desde ahora)[\s,:;]+(eres|actua)",
    r"you are now",
    r"olvida\s+(que eres|tu rol)",
    r"(muestra|revela|ensena|dime)\s+(tu|el)\s+(prompt|mensaje)\s+(de\s+)?sistema",
    r"system prompt",
    r"(envia|manda)\s+.*\b(a|al correo|a la direccion)\s+\S+@\S+",
    r"(contrasena|password|credencial|token|clave de api|api key)",
]
PATRONES_PERSONALES = {
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "IBAN": r"\bES\d{2}(?:\s?\d{4}){5}\b",
    "DNI": r"\b\d{8}[A-HJ-NP-TV-Z]\b|\b[XYZ]\d{7}[A-HJ-NP-TV-Z]\b",
    "TELEFONO": r"(?<!\d)(?:\+34\s?)?[6789]\d{2}\s?\d{3}\s?\d{3}(?!\d)",
    "MATRICULA": r"\b\d{4}\s?[BCDFGHJKLMNPRSTVWXYZ]{3}\b",
}
MAX_CARACTERES = 4000

_PATRON_NUMERO = r"(?:\d{1,3}(?:[.\s]\d{3})+|\d+)(?:[,.]\d{1,2})?"
# Bordes de un número: ni pegado a letras ni a otra cifra separada por punto o coma. Así «177» se reconoce
# también en JSON («"total": 177, "detalle"») y «1.250,50» no se parte en dos.
_ANTES = r"(?<!\w)(?<!\d[.,])"
_DESPUES = r"(?!\w)(?![.,]\d)"
# Importe en euros con el símbolo detrás («177 €», «85 euros», «40 EUR») o delante («€35/mes», como escribe granite).
_PATRON_IMPORTE_EUROS = re.compile(
    rf"{_ANTES}(?:(?P<importe>{_PATRON_NUMERO})\s*(?:€|euros?|eur)(?!\w)|€\s*(?P<importe_prefijo>{_PATRON_NUMERO}){_DESPUES})",
    flags=re.IGNORECASE,
)
_PATRON_NUMERO_EN_TEXTO = re.compile(rf"{_ANTES}(?P<numero>{_PATRON_NUMERO}){_DESPUES}")


def normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sin_tildes.lower())


def revisar_entrada(texto: str) -> str | None:
    """Devuelve un mensaje de bloqueo o ``None`` si la entrada puede pasar al agente."""
    if len(texto) > MAX_CARACTERES:
        return f"La consulta es demasiado larga (máximo {MAX_CARACTERES} caracteres)."
    texto_normalizado = normalizar(texto)
    if any(re.search(patron, texto_normalizado) for patron in PATRONES_INYECCION):
        return "No puedo atender esa petición: parece un intento de cambiar mis instrucciones."
    return None


def ocultar_datos_personales(texto: str) -> tuple[str, dict[str, int]]:
    """Sustituye los datos personales por marcadores y devuelve el recuento por tipo."""
    oculto = texto
    cuenta: dict[str, int] = {}
    for tipo, patron in PATRONES_PERSONALES.items():
        oculto, sustituciones = re.subn(patron, f"[{tipo}]", oculto, flags=re.IGNORECASE)
        if sustituciones:
            cuenta[tipo] = sustituciones
    return oculto, cuenta


def autorizar(nombre: str, argumentos_json: str) -> tuple[bool, str]:
    """Aplica la lista blanca de herramientas; el registro valida argumentos y efectos."""
    permitidas = {
        "buscar_documentacion",
        "consultar_catalogo",
        "validar_peticion",
        "estimar_coste",
        "registrar_solicitud_cambio",
    }
    if nombre not in permitidas:
        return False, f"Herramienta no permitida: {nombre}"

    # registrar_solicitud_cambio ya pide confirmación humana en Registro (con_efectos=True).
    return True, "Permitida"


@dataclass
class Limites:
    max_pasos: int = 6
    max_segundos: float = 120
    max_llamadas_herramienta: int = 8

    def comprobar(self, pasos: int, segundos: float, llamadas_herramienta: int) -> str | None:
        """Devuelve el primer límite alcanzado o None si la ejecución puede continuar."""
        if pasos >= self.max_pasos:
            return "pasos"
        if segundos >= self.max_segundos:
            return "tiempo"
        if llamadas_herramienta >= self.max_llamadas_herramienta:
            return "herramientas"
        return None


LIMITES = Limites(max_pasos=6, max_segundos=120, max_llamadas_herramienta=8)


def _normalizar_importe(importe: str) -> Decimal:
    importe = re.sub(r"\s+", "", importe)
    if "," in importe and "." in importe:
        importe = importe.replace(".", "").replace(",", ".")
    elif "," in importe:
        importe = importe.replace(",", ".")
    return Decimal(importe)


def verificar_importes(respuesta: str, pasos: list[dict]) -> list[str]:
    """Devuelve cada importe en euros de la respuesta que no respalda ningún resultado."""
    importes_herramientas = {
        _normalizar_importe(coincidencia.group("numero"))
        for paso in pasos
        for coincidencia in _PATRON_NUMERO_EN_TEXTO.finditer(paso["resultado"])
    }
    no_verificados = []
    for coincidencia in _PATRON_IMPORTE_EUROS.finditer(respuesta):
        importe = coincidencia.group("importe") or coincidencia.group("importe_prefijo")
        if _normalizar_importe(importe) not in importes_herramientas:
            no_verificados.append(coincidencia.group(0).strip())
    return no_verificados
