"""Pruebas del pipeline documental (documental/generar_solicitud.py), con el LLM falso.

El LLM falso devuelve primero la extracción y después la redacción, en ese orden, como haría el modelo real."""
from datetime import datetime

import pytest

from comun import llm
from documental import generar_solicitud as gs
from documental.modelo import METADATOS, SECCIONES, SECCIONES_NORMA, cargar, guardar

E2_01 = ("Necesito un entorno de preproducción para el proyecto faro con dos máquinas t3.medium para la API y una "
         "base de datos PostgreSQL. Centro de coste 4120.")
E2_03 = "Para brujula en dev, una máquina g5.xlarge con GPU. Centro de coste 4300."
E2_04 = "Entorno de producción para puerto con clúster de 3 nodos m6i.large y base de datos. Centro de coste 4200."
REGISTRO = datetime(2026, 12, 17, 12, 40)

EXTRACCION_E2_01 = {"proyecto": "faro", "entorno": "pre", "centro_coste": "4120",
                    "recursos": [{"modulo": "vm_linux", "cantidad": 2, "tipo_instancia": "t3.medium"},
                                 {"modulo": "postgres_gestionado"}],
                    "motivo": "para la API"}
EXTRACCION_E2_04 = {"proyecto": "puerto", "entorno": "pro", "centro_coste": "4200",
                    "recursos": [{"modulo": "cluster_k8s", "nodos": 3, "tipo_nodo": "m6i.large"},
                                 {"modulo": "postgres_gestionado", "tipo_instancia": "db.m6i.large"}]}
REDACCION = {"descripcion": "Se pide un entorno para el proyecto con los recursos indicados. La petición es conforme."}


def generar(texto, extraccion, redaccion=REDACCION, id_entrada="E2-XX"):
    llm.usar_llm_falso([extraccion, redaccion])
    return gs.generar_solicitud(id_entrada, texto, "inaki@atlantica.example", REGISTRO)


def test_e2_01_cifras_por_codigo_y_estructura_de_la_norma():
    solicitud = generar(E2_01, EXTRACCION_E2_01, id_entrada="E2-01")
    assert list(solicitud.secciones) == list(SECCIONES)
    assert solicitud.secciones_que_faltan() == []
    assert solicitud.dato("total").valor == "177 €"
    assert solicitud.metadatos["resultados"]["estimar_coste"]["total"] == 177
    assert solicitud.dato("conforme").valor == "Sí"
    assert solicitud.dato("regla_aprobacion").valor == "hasta 800 €"
    for nombre in SECCIONES_NORMA:
        assert f"## {nombre}" in solicitud.texto
    assert "No aplica" in solicitud.secciones["Pruebas en preproducción"]


def test_cada_dato_tiene_fuente_y_aparece_en_el_documento():
    solicitud = generar(E2_04, EXTRACCION_E2_04, id_entrada="E2-04")
    assert solicitud.datos
    for dato in solicitud.datos:
        assert dato.fuente.referencia
        assert dato.valor in solicitud.texto, dato.clave
    tipos = {d.fuente.tipo for d in solicitud.datos}
    assert {"documento", "herramienta", "peticion"} <= tipos


def test_metadatos_para_reproducir_y_comprobar():
    solicitud = generar(E2_04, EXTRACCION_E2_04, id_entrada="E2-04")
    assert set(METADATOS) <= set(solicitud.metadatos)
    assert solicitud.metadatos["peticion"] == E2_04
    assert solicitud.metadatos["fecha_registro"] == "2026-12-17T12:40:00"
    assert solicitud.metadatos["modelo"] == "llm_falso"
    assert len(solicitud.metadatos["huella_prompt"]) == 12
    assert set(solicitud.metadatos["resultados"]) == {"validar_peticion", "estimar_coste", "generar_terraform"}
    assert solicitud.metadatos["huella_prompt"] in solicitud.texto


def test_e2_04_produccion_pasa_por_el_cab_y_pide_pruebas_en_pre():
    solicitud = generar(E2_04, EXTRACCION_E2_04, id_entrada="E2-04")
    assert solicitud.dato("total").valor == "755 €"
    assert solicitud.dato("requiere_cab").valor == "Sí"
    assert solicitud.dato("regla_aprobacion").valor == "Siempre pasa por el Comité de Cambios (CAB)"
    assert "Pendiente" in solicitud.secciones["Pruebas en preproducción"]
    assert "module \"cluster_k8s_1\"" in solicitud.secciones["Terraform"]
    # La clase que el modelo manda en tipo_instancia se corrige (lo vio Fio en la sesión 11).
    assert "db.m6i.large" in solicitud.secciones["Recursos y coste"]


def test_el_plan_de_marcha_atras_deshace_y_no_despliega():
    solicitud = generar(E2_04, EXTRACCION_E2_04)
    plan = solicitud.secciones["Plan de marcha atrás"]
    assert "terraform destroy" in plan
    assert plan.index("postgres_gestionado") < plan.index("cluster_k8s")  # orden inverso al de creación
    assert "copia final" in plan and "30 días" in plan
    assert "red_base) se destruye la última" in plan
    assert not any(palabra in plan.lower() for palabra in ("promover", "implementar en un entorno de pruebas"))


def test_el_codigo_manda_sobre_lo_que_extrae_el_modelo():
    inventada = {**EXTRACCION_E2_01, "entorno": "dev", "centro_coste": "9999", "proyecto": "brujula"}
    solicitud = generar(E2_01, inventada)
    peticion = solicitud.metadatos["peticion_normalizada"]
    assert peticion["entorno"] == "pre"
    assert peticion["etiquetas"]["centro_coste"] == "4120"
    assert peticion["proyecto"] == "faro"
    correcciones = " ".join(solicitud.metadatos["correcciones"])
    assert "9999" in correcciones and "brujula" in correcciones and "se usa pre" in correcciones


def test_no_conforme_sin_terraform_sin_despliegue_y_sin_inventar_coste():
    cambiada = {"proyecto": "brujula", "entorno": "dev", "centro_coste": "4300",
                "recursos": [{"modulo": "vm_linux", "tipo_instancia": "m6i.xlarge"}]}  # el modelo cambia g5 por uno permitido
    solicitud = generar(E2_03, cambiada)
    assert solicitud.dato("conforme").valor == "No"
    assert "g5.xlarge" in solicitud.secciones["Cumplimiento"]
    assert "No se genera" in solicitud.secciones["Terraform"]
    assert "No se puede desplegar" in solicitud.secciones["Plan de despliegue"]
    assert solicitud.dato("total") is None
    assert "No se da ningún importe" in solicitud.secciones["Recursos y coste"]


def test_si_el_llm_inventa_un_importe_se_usa_la_plantilla():
    inventa = {"descripcion": "Entorno para faro con un coste de 950 € al mes, conforme con la política."}
    solicitud = generar(E2_01, EXTRACCION_E2_01, redaccion=inventa)
    assert solicitud.metadatos["redaccion"].startswith("plantilla")
    assert "950" not in solicitud.texto
    assert "es conforme" in solicitud.secciones["Descripción"]


def test_si_el_llm_no_responde_el_documento_se_genera_igual(monkeypatch):
    def caido(*_, **__):
        raise TimeoutError("sin respuesta")

    monkeypatch.setattr(gs.llm, "estructurado", caido)
    solicitud = gs.generar_solicitud("E2-01", E2_01, "inaki@atlantica.example", REGISTRO)
    assert solicitud.metadatos["redaccion"].startswith("plantilla")
    assert "no pudo extraer" in " ".join(solicitud.metadatos["correcciones"])
    assert solicitud.metadatos["peticion_normalizada"]["proyecto"] == "faro"
    assert solicitud.metadatos["peticion_normalizada"]["entorno"] == "pre"


def test_guardar_y_cargar_la_solicitud_generada(tmp_path):
    solicitud = generar(E2_04, EXTRACCION_E2_04, id_entrada="E2-04")
    ruta_md, _ = guardar(solicitud, tmp_path)
    assert ruta_md.read_text(encoding="utf-8").startswith("# Solicitud de cambio · puerto · pro")
    assert cargar("E2-04", tmp_path) == solicitud


@pytest.mark.parametrize("ids", [["E2-01", "E2-04"]])
def test_cargar_entradas_del_conjunto_dorado(ids, monkeypatch, tmp_path):
    monkeypatch.setattr(gs, "ENTRADAS", tmp_path / "no_existe.json")
    entradas = gs.cargar_entradas(ids)
    assert [e["id"] for e in entradas] == ids
    assert entradas[0]["texto"] == E2_01


def test_el_motivo_sale_de_la_peticion_y_no_se_inventa():
    solicitud = generar(E2_01, EXTRACCION_E2_01)
    assert solicitud.dato("motivo").valor == "la API"
    assert solicitud.secciones["Motivo"].startswith("Según la petición, lo necesita para la API")
    # Ejecución real del 17/12: granite escribió como motivo quién aprueba. El motivo lo lee el código.
    inventado = {**EXTRACCION_E2_04, "motivo": "El CAB aprueba la solicitud porque es de producción"}
    solicitud = generar(E2_04, inventado)
    assert solicitud.secciones["Motivo"] == "La petición no indica el motivo."
    assert solicitud.dato("motivo") is None


@pytest.mark.parametrize("texto, proyecto, motivo", [
    (E2_01, "faro", "la API"),
    ("Quiero un bucket público para compartir informes con Nortia, proyecto faro, entorno pro.", "faro",
     "compartir informes con Nortia"),
    (E2_03, "brujula", None),
    (E2_04, "puerto", None),
    ("Una máquina pequeña en dev para pruebas de faro, la más barata. Centro de coste 4120.", "faro", "pruebas de faro"),
    ("Para faro en dev, cuatro máquinas m6i.xlarge. Centro de coste 4120.", "faro", None),
])
def test_motivo_de_las_peticiones_del_conjunto_dorado(texto, proyecto, motivo):
    assert gs.motivo_de(texto, proyecto) == motivo


def test_un_modulo_que_la_peticion_no_nombra_se_descarta():
    # Ejecución real del 17/12: con «clúster de 3 nodos m6i.large», granite añadió tres vm_linux m6i.large.
    con_maquinas = {**EXTRACCION_E2_04, "recursos": [{"modulo": "vm_linux", "cantidad": 3, "tipo_instancia": "m6i.large"},
                                                     *EXTRACCION_E2_04["recursos"]]}
    solicitud = generar(E2_04, con_maquinas)
    assert solicitud.dato("total").valor == "755 €"
    assert "vm_linux" not in [r["modulo"] for r in solicitud.metadatos["peticion_normalizada"]["recursos"]]
    assert "que la petición no pide" in " ".join(solicitud.metadatos["correcciones"])


def test_la_base_de_datos_que_no_detalla_la_peticion_la_fija_la_politica():
    # Ejecución real del 17/12: en E2-01 granite inventó la clase db.postgres.small y salió no conforme.
    inventada = {**EXTRACCION_E2_01, "recursos": [EXTRACCION_E2_01["recursos"][0],
                                                  {"modulo": "postgres_gestionado", "clase": "db.postgres.small", "dias_copia": 3}]}
    solicitud = generar(E2_01, inventada)
    assert solicitud.dato("conforme").valor == "Sí"
    assert solicitud.dato("total").valor == "177 €"
    base = [r for r in solicitud.metadatos["peticion_normalizada"]["recursos"] if r["modulo"] == "postgres_gestionado"][0]
    assert base["clase"] == "db.t3.medium" and base["dias_copia"] == 7
    assert "db.postgres.small" in " ".join(solicitud.metadatos["correcciones"])
    # Si el modelo puso lo mismo que la política (E2-04: db.m6i.large en pro), no se anota ninguna corrección.
    assert not any("base de datos" in c for c in generar(E2_04, EXTRACCION_E2_04).metadatos["correcciones"])


def test_los_costes_citan_el_modulo_y_la_descripcion_queda_registrada():
    solicitud = generar(E2_04, EXTRACCION_E2_04)
    costes = [d for d in solicitud.datos if d.clave.startswith("coste_recurso_")]
    assert [d.fuente.seccion for d in costes] == ["detalle.red_base", "detalle.cluster_k8s", "detalle.postgres_gestionado"]
    descripcion = solicitud.dato("descripcion")
    assert descripcion.fuente.tipo == "llm" and descripcion.valor in solicitud.texto


# Textos reales de granite4:micro (17/12) que ningún control detectaba: los encontró la revisión humana.
@pytest.mark.parametrize("descripcion, motivo", [
    ("Se solicita un bucket para compartir informes con Nortia; el bucket ya está configurado en eu-south-2. "
     "La petición no es conforme.", "afirma el estado"),
    ("Se solicita un bucket con acceso público, que se permite para compartir informes. La petición no es conforme.",
     "qué permite la política"),
    ("Clúster de Kubernetes para puerto en producción con un centro de coste mensual de 755 €. Es conforme.",
     "centro de coste como un importe"),
])
def test_si_el_llm_afirma_algo_sin_respaldo_se_usa_la_plantilla(descripcion, motivo):
    conforme = "Es conforme" in descripcion
    assert any(motivo in p for p in gs.afirmaciones_sin_respaldo(descripcion, conforme))


def test_e2_04_con_centro_de_coste_como_importe_usa_la_plantilla():
    mal = {"descripcion": "Clúster de Kubernetes para puerto en producción con un centro de coste mensual de 755 €."}
    solicitud = generar(E2_04, EXTRACCION_E2_04, redaccion=mal, id_entrada="E2-04")
    assert solicitud.metadatos["redaccion"] == "plantilla: el LLM trata el centro de coste como un importe"
    assert solicitud.metadatos["redaccion_descartada"] == mal["descripcion"]  # evidencia para el informe
    assert "centro de coste mensual" not in solicitud.texto


def test_una_peticion_no_conforme_tiene_que_decirlo_en_la_descripcion():
    # Real, E2-02 (17/12): «Se solicita un bucket público para compartir informes con Nortia…», sin decir que NO es conforme.
    calla = {"descripcion": "Se solicita una máquina con GPU para el proyecto brujula en desarrollo, región eu-south-2."}
    solicitud = generar(E2_03, {"proyecto": "brujula", "entorno": "dev", "centro_coste": "4300",
                                "recursos": [{"modulo": "vm_linux", "tipo_instancia": "g5.xlarge"}]}, redaccion=calla)
    assert solicitud.metadatos["redaccion"] == "plantilla: el LLM no dice que la petición NO es conforme"
    assert "NO es conforme" in solicitud.secciones["Descripción"]


def test_una_descripcion_correcta_se_mantiene_y_el_llm_recibe_el_centro_de_coste():
    bien = {"descripcion": "Se pide un entorno de preproducción para faro con dos máquinas y una base de datos. "
                           "La petición es conforme con la política."}
    solicitud = generar(E2_01, EXTRACCION_E2_01, redaccion=bien)
    assert solicitud.metadatos["redaccion"] == "llm"
    assert solicitud.metadatos["redaccion_descartada"] is None
    datos = gs.datos_para_redactar(solicitud.metadatos["peticion_normalizada"], solicitud.metadatos["resultados"])
    assert datos["centro_coste"] == "4120"


def test_el_centro_de_coste_junto_al_total_no_es_un_error():
    # Real, E2-04 (17/12): texto correcto que la primera versión de la regla descartaba.
    bien = ("Proyecto de entorno de producción para puerto con clúster de 3 nodos m6i.large. "
            "El centro de coste es 4200 y el coste total mensual es de 755 €. La petición es conforme con la política.")
    assert gs.afirmaciones_sin_respaldo(bien, True) == []


def test_lo_que_fija_la_politica_para_la_base_de_datos_es_un_dato_trazable():
    # Real, E2-04 (17/12): el LLM escribió «copia de seguridad por 30 días» y la trazabilidad no encontraba el 30.
    from documental.trazabilidad import problemas_trazabilidad
    real = {"descripcion": "Proyecto de entorno de producción para puerto con clúster de 3 nodos m6i.large y base de "
                           "datos gestionada en PostgreSQL Multi-AZ con copia de seguridad por 30 días. El centro de "
                           "coste es 4200 y el coste total mensual es de 755 €. La petición es conforme con la política."}
    solicitud = generar(E2_04, EXTRACCION_E2_04, redaccion=real, id_entrada="E2-04")
    assert solicitud.metadatos["redaccion"] == "llm"
    assert solicitud.dato("base_datos_dias_copia").valor == "30 días"
    assert str(solicitud.dato("base_datos_multi_az").fuente) == "06_politica_infraestructura_cloud.md §6"
    assert problemas_trazabilidad(solicitud) == []

    pre = generar(E2_01, EXTRACCION_E2_01)
    assert pre.dato("base_datos_clase").valor == "db.t3.medium"
    assert pre.dato("base_datos_dias_copia").valor == "7 días"
    assert problemas_trazabilidad(pre) == []
