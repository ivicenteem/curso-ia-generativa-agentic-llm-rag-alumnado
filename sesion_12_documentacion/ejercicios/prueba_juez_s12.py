"""Estropea el informe de ejemplo a propósito y mira qué capa lo detecta (ejercicio 3).

    python prueba_juez_s12.py                        # con el modelo de .env
    CHAT_MODEL=gemma3:4b python prueba_juez_s12.py   # con otro juez

La salida de las ejecuciones del 17/12/2026 está en prueba_juez_s12.txt.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from s12_ej2_generacion import DATOS_EJEMPLO, generar_informe  # noqa: E402
from s12_ej3_validacion import comprobaciones, juzgar  # noqa: E402

from comun import llm  # noqa: E402

VECES = 2
# Resumen escrito a mano, para que el informe de partida sea correcto seguro.
RESUMEN = """El sprint 22 se cierra con 30 de 34 puntos completados.
El piloto con 20 tiendas de Nortia del 15/01/2027 está en riesgo y hay dos riesgos que escalar.
Se pide a dirección confirmar el apoyo del equipo de diseño del portal de empleados."""


def casos() -> dict[str, str]:
    correcto = generar_informe(DATOS_EJEMPLO, RESUMEN)
    estropeados = {
        "Cifra cambiada en el resumen (33 de 34)": correcto.replace("cierra con 30 de 34", "cierra con 33 de 34"),
        "Sin la sección de riesgos": re.sub(r"## 5\..*?(?=## 6)", "", correcto, flags=re.DOTALL),
        "Hito en riesgo cambiado a «En plazo»": correcto.replace("| 15/01/2027 | En riesgo |", "| 15/01/2027 | En plazo |"),
        "Frase inventada en el resumen": correcto.replace(
            "portal de empleados.\n", "portal de empleados, y Nortia ya ha aceptado un retraso de dos semanas.\n", 1),
    }
    assert all(texto != correcto for texto in estropeados.values())
    return {"Correcto": correcto, **estropeados}


if __name__ == "__main__":
    print(f"# Juez: {llm.MODELO_CHAT}")
    for nombre, informe in casos().items():
        filas = comprobaciones(informe, DATOS_EJEMPLO.completados, DATOS_EJEMPLO.comprometidos)
        print(f"\n## {nombre}\nDeterministas que fallan: {', '.join(f['comprobacion'] for f in filas if not f['ok']) or 'ninguna'}")
        for _ in range(VECES):
            juicio = juzgar(informe, repr(DATOS_EJEMPLO))
            print(f"Juez: {juicio.puntuacion}/5 · cumple: {'sí' if juicio.cumple else 'no'}")
            print("\n".join(f"  - {motivo}" for motivo in juicio.motivos))
