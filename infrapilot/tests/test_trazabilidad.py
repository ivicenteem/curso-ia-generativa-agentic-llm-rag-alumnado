"""Pruebas de la trazabilidad de la solicitud de cambio (documental/trazabilidad.py). Sin LLM.

Los resultados de las herramientas son los de ejecutarlas de verdad, no están escritos a mano.
"""
from dataclasses import replace
from datetime import datetime

import pytest

from documental.modelo import DOCUMENTOS, NORMA, Dato, Fuente, SolicitudCAB, cargar, guardar
from documental.trazabilidad import (
    NO_APLICA,
    aparece_en_fuente,
    normalizar,
    problemas_trazabilidad,
    ventana_propuesta,
)
from equipos.e2_infrapilot import herramientas

POLITICA = "06_politica_infraestructura_cloud.md"
CATALOGO = "07_catalogo_modulos_terraform.md"
E2_04 = "Entorno de producción para puerto con clúster de 3 nodos m6i.large y base de datos. Centro de coste 4200."
RECURSOS = [{"modulo": "red_base"}, {"modulo": "cluster_k8s", "nodos": 3, "tipo_nodo": "m6i.large"},
            {"modulo": "postgres_gestionado", "clase": "db.m6i.large", "multi_az": True, "dias_copia": 30}]
PETICION = {"proyecto": "puerto", "entorno": "pro", "recursos": RECURSOS,
            "etiquetas": {"proyecto": "puerto", "entorno": "pro", "centro_coste": "4200", "responsable": "Persona de prueba"}}
REGISTRO = "2026-12-17T12:40:00"


def herramienta(nombre, campo=None):
    return Fuente("herramienta", nombre, campo)


def documento(fichero, seccion):
    return Fuente("documento", fichero, seccion)


def peticion(campo, referencia="E2-04"):
    return Fuente("peticion", referencia, campo)


DATOS = [
    Dato("proyecto", "puerto", peticion("proyecto")),
    Dato("entorno", "pro", peticion("entorno")),
    Dato("centro_coste", "4200", peticion("centro_coste")),
    Dato("coste_total", "755,00 €", herramienta("estimar_coste", "total")),
    Dato("coste_red", "35 €", herramienta("estimar_coste", "detalle.red_base")),
    Dato("requiere_cab", "Sí", herramienta("validar_peticion", "requiere_cab")),
    Dato("incumplimientos", "Ninguno", herramienta("validar_peticion", "incumplimientos")),
    Dato("responsable", "Persona de prueba", peticion("responsable")),
    Dato("dias_copia", "30 días", documento(POLITICA, "§6")),
    ventana_propuesta(REGISTRO, "pro"),
]


def solicitud(datos=None, texto=None, **metadatos) -> SolicitudCAB:
    datos = list(DATOS if datos is None else datos)
    if texto is None:
        texto = "# Solicitud\n\n" + "\n".join(f"- **{d.clave}:** {d.valor}" for d in datos)
    base = {"fecha_registro": REGISTRO, "entorno": "pro", "peticion": E2_04, "responsable": "Persona de prueba",
            "resultados": {"validar_peticion": herramientas.validar_peticion(PETICION),
                           "estimar_coste": herramientas.estimar_coste(RECURSOS),
                           "generar_terraform": herramientas.generar_terraform(PETICION)}}
    return SolicitudCAB("E2-04", {}, datos, texto, {**base, **metadatos})


# ---------------------------------------------------------------- ventana propuesta
@pytest.mark.parametrize("registro, esperada", [
    # Semana normal: el CAB es el jueves y la ventana, esa noche. El martes aún no hay aprobación
    ("2026-10-05T09:00:00", "jueves 08/10/2026"),  # lunes → jueves de esa semana
    ("2026-10-06T13:59:59", "jueves 08/10/2026"),  # martes, justo a tiempo
    ("2026-10-06T14:00:00", "jueves 15/10/2026"),  # «antes de las 14:00»: a las 14:00 ya no
    ("2026-10-07T09:00:00", "jueves 15/10/2026"),  # miércoles → jueves de la semana siguiente
    ("2026-10-11T23:00:00", "jueves 15/10/2026"),  # domingo: el CAB siguiente
    # Semana del Black Friday (del 23 al 29 de noviembre de 2026)
    ("2026-11-16T09:00:00", "jueves 19/11/2026"),  # la semana anterior es normal
    ("2026-11-18T09:00:00", "martes 01/12/2026"),  # CAB del 26/11, en cierre
    # Cierre de año: del 15 de diciembre al 7 de enero, los dos incluidos
    ("2026-12-08T09:00:00", "jueves 10/12/2026"),  # última ventana antes del cierre
    ("2026-12-09T09:00:00", "martes 12/01/2027"),
    (REGISTRO, "martes 12/01/2027"),
    ("2027-01-04T09:00:00", "martes 12/01/2027"),  # CAB del 07/01, pero esa noche sigue cerrada
    ("2027-01-06T09:00:00", "jueves 14/01/2027"),  # CAB del 14/01
])
def test_ventana_en_produccion(registro, esperada):
    dato = ventana_propuesta(registro, "pro")
    assert dato == Dato("ventana", f"{esperada}, de 22:00 a 02:00", documento(NORMA, "§3"))
    assert ventana_propuesta(datetime.fromisoformat(registro), "pro") == dato


def test_ventana_no_termina_dentro_de_un_cierre():
    # En 2028 el 14/12 es jueves: la ventana empezaría fuera del cierre, pero acabaría el 15/12 a las 02:00
    assert datetime(2028, 12, 14).weekday() == 3
    assert ventana_propuesta("2028-12-11T09:00:00", "pro").valor.startswith("martes 09/01/2029")


@pytest.mark.parametrize("entorno", ["dev", "pre"])
def test_ventana_no_aplica_fuera_de_produccion(entorno):
    assert ventana_propuesta(REGISTRO, entorno) == Dato("ventana", NO_APLICA, documento(NORMA, "§1"))


@pytest.mark.parametrize("registro, entorno", [(REGISTRO, "producción"), (REGISTRO, None), ("2026-12-15", "pro"), ("mañana por la tarde", "pro")])
def test_ventana_rechaza_un_entorno_desconocido_o_una_fecha_sin_hora(registro, entorno):
    with pytest.raises(ValueError):
        ventana_propuesta(registro, entorno)


def test_las_reglas_del_calculo_son_las_de_la_norma():
    # Si cambia el procedimiento, esta prueba avisa de que hay que revisar ventana_propuesta
    norma = normalizar((DOCUMENTOS / NORMA).read_text(encoding="utf-8"))
    for regla in ("jueves a las 10:00", "antes del martes a las 14:00 de la misma semana", "martes y jueves de 22:00 a 02:00",
                  "del 15 de diciembre al 7 de enero", "la semana del Black Friday", "cambio planificado en producción"):
        assert normalizar(regla) in norma


def test_la_ventana_se_recalcula_desde_la_fecha_de_registro():
    buena = ventana_propuesta(REGISTRO, "pro")
    assert aparece_en_fuente(buena, solicitud())
    assert not aparece_en_fuente(replace(buena, valor="jueves 17/12/2026, de 22:00 a 02:00"), solicitud())  # en cierre
    assert not aparece_en_fuente(replace(buena, valor="martes y jueves de 22:00 a 02:00"), solicitud())  # no dice cuál
    assert not aparece_en_fuente(replace(buena, fuente=documento(NORMA, "§2")), solicitud())
    todo = documento(NORMA, "Procedimiento de gestión de cambios")  # el documento entero contiene la regla, pero no es la sección
    assert not aparece_en_fuente(replace(buena, fuente=todo), solicitud())
    assert not aparece_en_fuente(buena, solicitud(fecha_registro=None))
    assert not aparece_en_fuente(buena, solicitud(entorno="pre"))
    assert aparece_en_fuente(ventana_propuesta(REGISTRO, "pre"), solicitud(entorno="pre"))


def test_la_ventana_falla_si_la_norma_deja_de_decirlo(tmp_path):
    texto = (DOCUMENTOS / NORMA).read_text(encoding="utf-8")
    (tmp_path / NORMA).write_text(texto.replace("martes y jueves de 22:00", "lunes de 22:00"), encoding="utf-8")
    assert not aparece_en_fuente(ventana_propuesta(REGISTRO, "pro"), solicitud(), documentos=tmp_path)


# ---------------------------------------------------------------- normalización
@pytest.mark.parametrize("texto", ["755 €", "755,00 €", "755.0 €", "755€", "**755 €**", "755 EUR", "755 €/mes", "755 EUR/mes", "755 euros"])
def test_normalizar_deja_igual_el_mismo_importe(texto):
    assert normalizar(texto) == "755 €"


def test_normalizar_miles_mayusculas_y_tildes():
    assert normalizar("1.234,50 €") == normalizar("1234,5 €") == "1234.5 €"
    assert normalizar("1.200 €") == normalizar("1200 €") == "1200 €"
    assert normalizar("  Petición  de\nPRODUCCIÓN ") == "peticion de produccion"
    assert normalizar("de 22:00 a 02:00, v2.3.0") == "de 22:00 a 02:00, v2.3.0"  # no son importes


# ---------------------------------------------------------------- aparece_en_fuente
@pytest.mark.parametrize("valor, fuente, esperado", [
    # Documento: tiene que estar en ese fichero Y en esa sección
    ("jueves a las 10:00", documento(NORMA, "§2"), True),
    ("JUEVES a las 10:00", documento(NORMA, "2. Comité de cambios (CAB)"), True),
    ("jueves a las 10:00", documento(NORMA, "§3"), False),  # sección equivocada
    ("jueves a las 10:00", documento(POLITICA, "§2"), False),  # fichero equivocado
    ("viernes a las 10:00", documento(NORMA, "§2"), False),  # inventado
    ("800,00 €", documento(POLITICA, "§8"), True),
    ("80 €", documento(POLITICA, "§8"), False),  # «80» no es «800»
    ("v1.8.1", documento(CATALOGO, "vm_linux"), True),
    ("v1.8.1", documento(CATALOGO, "red_base"), False),
    ("jueves a las 10:00", documento(NORMA, "§9"), False),  # la sección no existe
    ("jueves a las 10:00", documento("99_no_existe.md", "§2"), False),
    ("jueves a las 10:00", documento(NORMA, None), False),  # sin sección no se puede comprobar
    # Herramienta: coincide con lo que devolvió
    ("755 €", herramienta("estimar_coste", "total"), True),
    ("755,00 €", herramienta("validar_peticion", "coste.total"), True),
    ("756 €", herramienta("estimar_coste", "total"), False),  # inventado
    ("755 €", herramienta("estimar_coste", "total_mensual"), False),  # ese campo no existe
    ("755 €", herramienta("estimar_coste"), False),  # sin campo no se sabe qué se compara
    ("755 €", herramienta("consultar_catalogo", "total"), False),  # no se llamó
    ("330 €", herramienta("estimar_coste", "detalle.cluster_k8s"), True),
    ("390 €", herramienta("estimar_coste", "detalle.cluster_k8s"), False),  # es el coste de la base de datos
    ("Sí", herramienta("validar_peticion", "conforme"), True),
    ("No", herramienta("validar_peticion", "conforme"), False),
    ("Ninguno", herramienta("validar_peticion", "avisos"), True),
    ("atl-puerto-pro-red-base-1", herramienta("generar_terraform"), True),
    # Petición: aparece en su texto
    ("Puerto", peticion("proyecto"), True),
    ("faro", peticion("proyecto"), False),  # inventado
    ("pro", peticion("entorno"), True),  # dice «producción»
    ("producción", peticion("entorno"), True),
    ("pre", peticion("entorno"), False),
    ("", peticion("entorno"), False),
    ("3", peticion("nodos"), True),
    ("420", peticion("centro_coste"), False),  # «420» no es «4200»
    ("puerto", peticion("proyecto", "E2-01"), False),  # otra petición
    # El LLM no es una fuente comprobable, aunque el valor sea cierto
    ("755 €", Fuente("llm", "granite4:micro"), False),
])
def test_aparece_en_fuente(valor, fuente, esperado):
    assert aparece_en_fuente(Dato("x", valor, fuente), solicitud()) is esperado


def test_el_responsable_es_quien_registra_aunque_no_haya_terraform():
    dato = Dato("responsable", "persona@atlantica.example", peticion("responsable"))
    no_conforme = {"resultados": {}}  # en una petición no conforme no se genera Terraform (E2-02)
    assert aparece_en_fuente(dato, solicitud(responsable="Persona@atlantica.example", **no_conforme))
    assert not aparece_en_fuente(dato, solicitud(responsable="otra-persona@atlantica.example", **no_conforme))
    assert not aparece_en_fuente(dato, solicitud(responsable="otra.persona@atlantica.example", **no_conforme))
    # Aunque el texto nombre a alguien, quien registra es quien dice la sesión
    assert not aparece_en_fuente(dato, solicitud(responsable=None, peticion=f"Lo pide {dato.valor}", **no_conforme))
    assert problemas_trazabilidad(solicitud([dato], responsable=None)) == [
        "Fuente inexistente: responsable = «persona@atlantica.example»: no consta quién registra la solicitud"]


def test_aparece_en_fuente_entiende_numeros_en_letra():
    caso = solicitud(peticion="Para faro en dev, cuatro máquinas m6i.xlarge.")
    assert aparece_en_fuente(Dato("cantidad", "4", peticion("cantidad")), caso)
    assert not aparece_en_fuente(Dato("cantidad", "5", peticion("cantidad")), caso)


def test_aparece_en_fuente_acepta_el_resultado_como_texto_json():
    caso = solicitud(resultados={"estimar_coste": '{"total": 755, "detalle": []}'})
    assert aparece_en_fuente(Dato("coste", "755 €", herramienta("estimar_coste", "total")), caso)


# ---------------------------------------------------------------- problemas_trazabilidad
def test_una_solicitud_correcta_no_tiene_problemas():
    assert problemas_trazabilidad(solicitud()) == []


def test_se_puede_comprobar_una_solicitud_guardada(tmp_path):
    guardar(solicitud(), tmp_path)
    assert problemas_trazabilidad(cargar("E2-04", tmp_path)) == []


@pytest.mark.parametrize("malo, esperado", [
    (Dato("coste", "900 €", herramienta("estimar_coste", "total")), "No está en su fuente: coste = «900 €» (estimar_coste total)"),
    (Dato("cab", "jueves a las 10:00", documento(NORMA, "§3")), f"No está en su fuente: cab = «jueves a las 10:00» ({NORMA} §3)"),
    (Dato("cab", "jueves a las 10:00", documento(NORMA, "§9")), f"Fuente inexistente: cab = «jueves a las 10:00»: {NORMA} no tiene la sección §9"),
    (Dato("cab", "jueves", documento("99_no_existe.md", "§1")), "Fuente inexistente: cab = «jueves»: no existe el documento 99_no_existe.md"),
    (Dato("x", "1", herramienta("inventada", "y")), "Fuente inexistente: x = «1»: no hay resultado de la herramienta inventada"),
    (Dato("motivo", "porque sí", None), "Sin fuente: motivo = «porque sí»"),
    (Dato("motivo", " ", peticion("motivo")), "Sin valor: motivo"),
])
def test_cada_dato_malo_da_su_problema(malo, esperado):
    assert problemas_trazabilidad(solicitud([*DATOS, malo])) == [esperado]


def test_un_dato_que_no_esta_en_el_texto_es_un_problema():
    texto = solicitud().texto.replace("755,00 €", "766,00 €")
    assert problemas_trazabilidad(solicitud(texto=texto)) == ["No aparece en el documento: coste_total = «755,00 €»"]
    # El importe puede estar escrito de otra forma
    assert problemas_trazabilidad(solicitud(texto=solicitud().texto.replace("755,00 €", "**755 €**/mes"))) == []


def test_el_texto_del_llm_no_puede_traer_cifras_nuevas():
    def con(texto):
        return problemas_trazabilidad(solicitud([*DATOS, Dato("descripcion", texto, Fuente("llm", "granite4:micro"))]))

    assert con("Un clúster de 3 nodos m6i.large para puerto, con un coste de 755 €.") == []
    assert con("Un clúster para puerto que ahorra 1.200 € en 5 meses.") == [
        "Cifra del LLM sin respaldo: 1200 € en descripcion", "Cifra del LLM sin respaldo: 5 en descripcion"]
    # Un número dentro de un nombre no es una cifra…
    assert con("Entorno de producción en eu-south-2 para la solicitud E2-04, con db.m6i.large.") == []
    # …pero un guion no sirve para esconderla
    assert con("Reduce un -5 % la latencia y admite 10-20 nodos.") == [
        "Cifra del LLM sin respaldo: 5 en descripcion", "Cifra del LLM sin respaldo: 10-20 en descripcion"]


def test_una_solicitud_sin_datos_no_pasa():
    assert problemas_trazabilidad(solicitud([])) == ["La solicitud no tiene datos con fuente"]
