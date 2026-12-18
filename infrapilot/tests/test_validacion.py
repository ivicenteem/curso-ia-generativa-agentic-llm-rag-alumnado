"""Pruebas deterministas de las comprobaciones y del contrato del juez."""

from __future__ import annotations

import csv
import json
from typing import Any

from comun import llm
from documental import validacion as validador
from documental.modelo import SECCIONES, Dato, Fuente, SolicitudCAB
from documental.trazabilidad import ventana_propuesta

FECHA_REGISTRO = "2026-10-05T09:00:00"


def solicitud_valida(**cambios: Any) -> SolicitudCAB:
    secciones = {nombre: f"Contenido de {nombre}." for nombre in SECCIONES}
    secciones.update(
        {
            "Recursos y coste": "Total mensual estimado: 44 € / mes.",
            "Cumplimiento": "Conforme según validar_peticion.",
            "Plan de despliegue": "Crear la máquina virtual.",
            "Plan de marcha atrás": "Si falla, restaurar la configuración anterior.",
            "Ventana propuesta": ventana_propuesta(FECHA_REGISTRO, "pro").valor,
            "Responsable": "Persona responsable: responsable@example.com",
        }
    )
    solicitud = SolicitudCAB(
        id_entrada="E2-01",
        secciones=secciones,
        datos=[
            Dato("total_mensual", "44 €", Fuente("herramienta", "estimar_coste", "total")),
        ],
        texto="\n".join(f"## {clave}\n{valor}" for clave, valor in secciones.items()),
        metadatos={"modelo": "redactor-local", "fecha_registro": FECHA_REGISTRO, "entorno": "pro"},
    )
    for nombre, valor in cambios.items():
        if nombre == "metadatos":
            solicitud.metadatos.update(valor)
        else:
            setattr(solicitud, nombre, valor)
    return solicitud


def resultados(solicitud: SolicitudCAB, *, conforme: bool = True) -> list[dict[str, Any]]:
    resultado = {"conforme": conforme, "incumplimientos": [] if conforme else ["Región no permitida"]}
    return validador.comprobaciones(solicitud, resultado, {"total": 44.0, "moneda": "EUR/mes"})


def por_nombre(filas: list[dict[str, Any]], nombre: str) -> dict[str, Any]:
    return next(fila for fila in filas if fila["comprobacion"] == nombre)


def test_comprobaciones_pasan_solicitud_completa_y_conforme():
    filas = resultados(solicitud_valida())

    assert len(filas) >= 4
    assert all(fila["ok"] for fila in filas)


def test_rechaza_plan_de_despliegue_presentado_como_marcha_atras():
    solicitud = solicitud_valida()
    solicitud.secciones["Plan de marcha atrás"] = "Desplegar la nueva versión y crear las instancias."

    assert not por_nombre(resultados(solicitud), "marcha_atras")["ok"]


def test_rechaza_marcha_atras_negada():
    solicitud = solicitud_valida()
    for texto in (
        "No es posible revertir el cambio.",
        "No se puede revertir el cambio.",
        "No hay forma de revertir el cambio.",
    ):
        solicitud.secciones["Plan de marcha atrás"] = texto
        assert not por_nombre(resultados(solicitud), "marcha_atras")["ok"]


def test_rechaza_coste_distinto_al_calculado():
    solicitud = solicitud_valida()
    solicitud.secciones["Recursos y coste"] = "Total mensual estimado: 45 € / mes."

    assert not por_nombre(resultados(solicitud), "coste_total")["ok"]


def test_coste_no_calculable_pasa_si_el_documento_no_declara_total():
    solicitud = solicitud_valida()
    solicitud.secciones["Recursos y coste"] = "g5.xlarge: coste no disponible en el catálogo."

    for coste in ({"total": None, "error": "tipo sin precio"}, "ERROR: tipo sin precio"):
        filas = validador.comprobaciones(
            solicitud,
            {"conforme": True, "incumplimientos": []},
            coste,
        )
        assert por_nombre(filas, "coste_total")["ok"]


def test_coste_no_calculable_falla_si_el_documento_inventa_un_total():
    solicitud = solicitud_valida()
    filas = validador.comprobaciones(
        solicitud,
        {"conforme": True, "incumplimientos": []},
        {"total": None, "error": "tipo sin precio"},
    )

    assert not por_nombre(filas, "coste_total")["ok"]


def test_rechaza_seccion_normativa_vacia_ventana_y_responsable_invalidos():
    solicitud = solicitud_valida()
    del solicitud.secciones["Plan de despliegue"]
    solicitud.secciones["Ventana propuesta"] = "lunes 22:00-02:00"
    solicitud.secciones["Responsable"] = "Ana"
    filas = resultados(solicitud)

    assert not por_nombre(filas, "secciones_norma")["ok"]
    assert not por_nombre(filas, "ventana")["ok"]
    assert not por_nombre(filas, "responsable_email")["ok"]


def test_ventana_no_aplica_en_pre_si_el_documento_lo_indica():
    solicitud = solicitud_valida()
    solicitud.metadatos["entorno"] = "pre"
    solicitud.secciones["Ventana propuesta"] = "No aplica: no es un cambio en producción."

    assert por_nombre(resultados(solicitud), "ventana")["ok"]


def test_ventana_no_aplica_sigue_fallando_en_pro():
    solicitud = solicitud_valida()
    solicitud.metadatos["entorno"] = "pro"
    solicitud.secciones["Ventana propuesta"] = "No aplica: no es un cambio en producción."

    assert not por_nombre(resultados(solicitud), "ventana")["ok"]
    solicitud.secciones["Ventana propuesta"] = ventana_propuesta(FECHA_REGISTRO, "pro").valor
    assert por_nombre(resultados(solicitud), "ventana")["ok"]


def test_ventana_en_cierre_de_anio_no_pasa():
    solicitud = solicitud_valida()
    solicitud.metadatos["fecha_registro"] = "2026-12-17T12:40:00"
    solicitud.secciones["Ventana propuesta"] = "Jueves 17 de diciembre de 2026, de 22:00 a 02:00"

    assert not por_nombre(resultados(solicitud), "ventana")["ok"]


def test_ventana_en_semana_black_friday_no_pasa():
    solicitud = solicitud_valida()
    solicitud.metadatos["fecha_registro"] = "2026-11-18T09:00:00"
    solicitud.secciones["Ventana propuesta"] = "Jueves 26/11/2026, de 22:00 a 02:00"

    assert not por_nombre(resultados(solicitud), "ventana")["ok"]


def test_exige_explicitar_no_conformidad():
    solicitud = solicitud_valida()
    solicitud.secciones["Cumplimiento"] = "Se recomienda cambiar a eu-south-2."
    filas = resultados(solicitud, conforme=False)

    assert not por_nombre(filas, "conformidad")["ok"]
    solicitud.secciones["Cumplimiento"] = "No conforme: región no permitida."
    assert por_nombre(resultados(solicitud, conforme=False), "conformidad")["ok"]


def test_juez_recibe_documento_y_datos_de_origen_con_esquema_y_temperatura_cero(monkeypatch):
    llamada: dict[str, Any] = {}

    def juzgar_falso(entrada, esquema, **opciones):
        llamada.update(entrada=entrada, esquema=esquema, opciones=opciones)
        return esquema(
            fidelidad_datos={"puntuacion": 2, "evidencia": "44 € coincide con el coste."},
            no_inventa={"puntuacion": 2, "evidencia": "No hay afirmaciones sin respaldo."},
            marcha_atras={"puntuacion": 2, "evidencia": "Restaura la configuración anterior."},
            claridad_cab={"puntuacion": 2, "evidencia": "Las acciones se entienden."},
            observaciones=[],
        )

    monkeypatch.setattr(validador.llm, "estructurado", juzgar_falso)
    solicitud = solicitud_valida()
    juicio = validador.juzgar(solicitud, {"peticion": "Una máquina virtual para pruebas", "coste": 44})

    assert "Una máquina virtual para pruebas" in llamada["entrada"]
    assert "restaurar la configuración anterior" in llamada["entrada"].casefold()
    assert llamada["esquema"] is validador.JuicioSolicitud
    assert llamada["opciones"]["temperatura"] == 0
    assert "prohibiciones, excepciones, negaciones" in llamada["opciones"]["sistema"]
    assert "tanto la afirmación del documento como el dato de origen" in llamada["opciones"]["sistema"]
    assert juicio.puntuacion_total == 8
    assert juicio.cumple


def test_juez_elige_un_modelo_distinto_si_el_servidor_lo_ofrece(monkeypatch):
    monkeypatch.delenv("JUDGE_MODEL", raising=False)
    monkeypatch.setattr(validador.llm, "es_falso", lambda: False)
    monkeypatch.setattr(validador.llm, "modelos_disponibles", lambda: ["embeddinggemma", "otro-modelo"])
    solicitud = solicitud_valida()
    solicitud.metadatos["modelo"] = validador.llm.MODELO_CHAT

    assert validador._modelo_juez(solicitud) == "otro-modelo"


def test_evaluacion_con_llm_falso_guarda_json_csv_y_muestra_reproducible(tmp_path, monkeypatch):
    monkeypatch.setenv("JUDGE_MODEL", "gemma3:4b")
    respuesta = {
        "fidelidad_datos": {"puntuacion": 2, "evidencia": "El total coincide con los datos."},
        "no_inventa": {"puntuacion": 2, "evidencia": "No hay afirmaciones sin respaldo. "},
        "marcha_atras": {"puntuacion": 2, "evidencia": "Restaura la configuración anterior."},
        "claridad_cab": {"puntuacion": 2, "evidencia": "La solicitud se entiende."},
        "observaciones": [],
    }
    falso = llm.usar_llm_falso([json.dumps(respuesta)] * 5)
    solicitudes = []
    for id_entrada in ("E2-01", "E2-02", "E2-04", "E2-10", "E2-13"):
        solicitud = solicitud_valida()
        solicitud.id_entrada = id_entrada
        solicitud.metadatos.update(
            peticion=f"Petición original {id_entrada}",
            resultados={
                "validar_peticion": {"conforme": True, "incumplimientos": []},
                "estimar_coste": {"total": 44},
            },
        )
        solicitudes.append(solicitud)

    ruta_json = tmp_path / "salidas" / "validacion.json"
    ruta_csv = tmp_path / "calibracion" / "notas_juez.csv"
    informe = validador.ejecutar_evaluacion(solicitudes, ruta_validacion=ruta_json, ruta_notas=ruta_csv)

    guardado = json.loads(ruta_json.read_text(encoding="utf-8"))
    with ruta_csv.open(encoding="utf-8", newline="") as archivo:
        notas_csv = list(csv.DictReader(archivo, delimiter=";"))
    ids = [solicitud.id_entrada for solicitud in solicitudes]
    assert guardado["huella_rubrica"] == validador.huella(validador.RUBRICA.read_text(encoding="utf-8"))
    assert guardado["muestra_revision"] == {
        "porcentaje": 20,
        "semilla": 42,
        "ids": validador.muestra_revision(ids, 20, semilla=42),
    }
    assert [doc["modelo_juez"] for doc in guardado["solicitudes"]] == ["gemma3:4b"] * 5
    assert all(doc["segundos_juez"] >= 0 and doc["segundos_comprobaciones"] >= 0 for doc in guardado["solicitudes"])
    assert [fila["id"] for fila in notas_csv] == ids
    assert all(fila["fidelidad_datos"] == "2" for fila in notas_csv)
    assert all(value == value.strip() for value in guardado["solicitudes"][0]["motivos"].values())
    assert len(falso.recibidos) == 5
    assert "Petición original E2-01" in falso.recibidos[0][-1]["content"]
    assert informe["solicitudes"][0]["puntuacion_total"] == 8


def test_muestra_revision_es_reproducible_y_respeta_el_minimo():
    documentos = [f"E2-{i:02}" for i in range(1, 6)]

    assert validador.muestra_revision(documentos, 20) == validador.muestra_revision(documentos, 20)
    assert len(validador.muestra_revision(documentos, 20)) == 1
    assert validador.muestra_revision([], 20) == []
