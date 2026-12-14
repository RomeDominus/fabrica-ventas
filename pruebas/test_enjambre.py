"""Pruebas del enjambre: guardarraíl de cifras comerciales y normalización de voz.

Lo que se comprueba aquí no depende de ningún LLM: son las dos defensas deterministas
que impiden que un modelo invente una promoción o rompa el vídeo con una voz inválida.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "equipo"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "workers"))

from orquesta import sanear_lineas  # noqa: E402
from voz_subtitulos import normalizar_voz, VOCES_ES  # noqa: E402

BRIEF = {"producto": "cafetería de especialidad", "cta": "Pasa hoy y pide el de la casa"}


def test_descarta_descuento_inventado():
    limpias, quitadas = sanear_lineas(
        [{"voz": "Con tu compra, recibe un descuento del diez por ciento."}], BRIEF)
    assert limpias == [] and len(quitadas) == 1


def test_descarta_dos_por_uno():
    # Regresión: la primera versión lo dejaba pasar porque el brief contenía «hoy».
    limpias, quitadas = sanear_lineas(
        [{"voz": "Solo por hoy, dos por uno en todos los cafés."}], BRIEF)
    assert limpias == [] and len(quitadas) == 1


def test_descarta_precio_en_colones():
    limpias, _ = sanear_lineas([{"voz": "Precio especial: 5000 colones."}], BRIEF)
    assert limpias == []


def test_conserva_linea_sin_cifras():
    limpias, quitadas = sanear_lineas([{"voz": "Nuestro café es de Liberia."}], BRIEF)
    assert len(limpias) == 1 and quitadas == []


def test_autoriza_si_el_brief_lo_dice():
    limpias, quitadas = sanear_lineas(
        [{"voz": "Hoy hay descuento del diez por ciento."}],
        {"promo": "descuento del diez por ciento"})
    assert len(limpias) == 1 and quitadas == []


def test_voz_valida_se_respeta():
    assert normalizar_voz("es-MX-DaliaNeural") == "es-MX-DaliaNeural"


def test_voz_descrita_por_el_llm_se_traduce():
    assert normalizar_voz("una voz femenina, amable y profesional") == "es-CR-MariaNeural"
    assert normalizar_voz("voz masculina grave") == "es-CR-JuanNeural"


def test_voz_vacia_usa_la_de_casa():
    assert normalizar_voz(None) == "es-CR-MariaNeural"


def test_todas_las_voces_mapeadas_son_femeninas_o_masculinas():
    assert set(VOCES_ES.values()) == {"F", "M"}
