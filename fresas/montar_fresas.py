#!/usr/bin/env python3
"""
MONTAJE FRESAS — tres piezas desde una biblioteca de nueve planos.

Un plano se rueda una vez y entra en el vertical y en el horizontal; el texto se quema
DESPUÉS, a la medida de cada formato (el error del cortometraje fue quemar el subtítulo en
16:9 y recortar: se partía el texto).

Cada pieza: EDL → cortes → rótulos de marca → voz (es-CR-JuanNeural) + marimba sintética →
tarjeta final con precios base y WhatsApp → medida con `qa_fresas.py`.

Uso:  python3 fresas/montar_fresas.py            # las tres
      python3 fresas/montar_fresas.py hero 30    # una
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = f"{RAIZ}/fresas"
BUILD = f"{BASE}/build"
SALIDAS = f"{RAIZ}/salidas/fresas"

CREMA = "0xFFFAF3"
ROJO = "0xBD2D42"
VERDE = "0x286444"
MIEL = "0xF4D786"
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
VOZ = "es-CR-JuanNeural"
RITMO = "+10%"   # ritmo comercial: la locución cabe en planos de 2,6 s sin sonar apurada
MARCA = "FRESAS DE COSTA RICA"

# ─────────────────────────────────────────────────────────── piezas (EDL)
# (plano, entrada en el plano, duración, rótulo, voz)
PIEZAS = {
    "hero": dict(formato="9x16", nombre="FRESAS_hero_15s_9x16", lineas=[
        ("macro", 0.0, 2.6, "FRESA TODO EL AÑO",
         "Fresa todo el año."),
        ("congelada", 0.2, 2.8, "PACK 5 KG · ₡14.500 BASE",
         "Congelada, pulpa y mermelada."),
        ("pulpa", 0.3, 2.8, "PULPA 100% NATURAL · ₡13.000",
         "Pulpa natural, bolsa de un kilo."),
        ("batido", 0.5, 3.0, "≈35 BATIDOS DE 14 OZ POR PACK",
         "Un pack rinde treinta y cinco batidos."),
    ]),
    "spot": dict(formato="16x9", nombre="FRESAS_spot_30s_16x9", lineas=[
        ("campo", 0.0, 4.0, "POÁS, COSTA RICA",
         "En Poás, la fresa se recoge temprano."),
        ("manos", 0.4, 3.0, "CONGELADA EL MISMO DÍA",
         "Y se congela el mismo día."),
        ("macro", 0.2, 3.4, "FRESA CONGELADA · PACK 5 KG · ₡14.500",
         "Pack de cinco kilos, catorce mil quinientos."),
        ("pulpa", 0.3, 3.8, "PULPA 100% NATURAL · ₡13.000",
         "Pulpa natural, en bolsa de un kilo."),
        ("mermelada", 0.4, 3.8, "MERMELADA CON TROZOS · 2 KG · ₡7.800",
         "Mermelada con trozos, cubeta de dos kilos."),
        ("barra", 0.3, 3.6, "PARA SODAS, CAFETERÍAS, HELADERÍAS",
         "Para sodas, cafeterías y heladerías."),
        ("entrega", 0.4, 3.6, "TARIFA PLANA POR ZONA · MÍNIMO 5 KG EN POÁS",
         "Entrega con tarifa plana por zona."),
    ]),
    "teaser": dict(formato="9x16", nombre="FRESAS_teaser_9s_9x16", lineas=[
        ("macro", 0.6, 2.8, "FRESA CONGELADA POR MAYOR",
         "Fresa congelada por mayor."),
        ("congelada", 0.4, 2.8, "PACK 5 KG · ₡14.500 BASE",
         "Pack de cinco kilos."),
    ]),
}

# ── LA HISTORIA «QUE NO FALTE» ────────────────────────────────────────────────
# El argumento, en una línea: en la mesa de cada costarricense hay un puesto que la fruta
# de temporada no alcanza a llenar. Se cuenta con subtítulos (la voz dice EXACTAMENTE lo
# mismo: un subtítulo que no coincide con lo que se oye es un error, no un matiz), sin caja
# de precio hasta el cierre: aquí la marca no vende, cuenta.
TEXTO_HISTORIA = [
    ("mesa_vacia",   0.0, 6.2, "Hay un puesto vacío en la mesa de cada costarricense."),
    ("campo",        0.3, 6.0, "No es un adorno: es la fruta que falta."),
    ("manos",        0.2, 6.2, "En Poás se recoge temprano, cuando todavía hay neblina."),
    ("congelada",    0.3, 6.4, "Y se congela el mismo día, para que no dependa de la temporada."),
    ("entrega",      0.2, 5.8, "Así llega a la soda de la esquina,"),
    ("mesa_familia", 0.3, 6.4, "a la mesa donde alguien espera un batido."),
    ("pan",          0.2, 5.8, "a la panadería del barrio, con la mermelada de trozos."),
    ("heladeria",    0.2, 5.6, "y a la heladería, el domingo."),
    ("mesa_llena",   0.2, 7.0, "Que no falte. Porque la mesa se llena entre todos."),
]

_HIST_LINEAS = [(p_, e, d, txt, txt) for (p_, e, d, txt) in TEXTO_HISTORIA]

PIEZAS["historia"] = dict(
    formato="16x9", nombre="FRESAS_historia_60s_16x9", tarjeta="historia",
    musica="historia", estilo="sub", lineas=_HIST_LINEAS)

PIEZAS["historia_v"] = dict(
    formato="9x16", nombre="FRESAS_historia_60s_9x16", tarjeta="historia",
    musica="historia", estilo="sub", lineas=_HIST_LINEAS)

PIEZAS["loop7"] = dict(formato="9x16", nombre="FRESAS_loop_7s_9x16", sin_tarjeta=True,
    lineas=[
        ("macro", 0.0, 3.5, "FRESA FUERA DE TEMPORADA", ""),
        ("congelada", 0.4, 3.5, "PACK 5 KG · ₡14.500 BASE", ""),
    ])

PIEZAS["cuenta"] = dict(formato="9x16", nombre="FRESAS_cuenta_21s_9x16", lineas=[
    ("batido", 0.0, 3.0, "₡14.500 ÷ 35 = ?", "¿Cuánto cuesta un batido de fresa?"),
    ("macro", 0.3, 4.0, "PACK 5 KG · ₡14.500 BASE", "El pack de cinco kilos cuesta catorce mil quinientos."),
    ("batido", 0.8, 4.0, "RINDE ≈35 BATIDOS DE 14 OZ", "Y rinde unos treinta y cinco batidos de catorce onzas."),
    ("congelada", 0.2, 3.6, "≈₡414 POR BATIDO", "Son unos cuatrocientos catorce por batido."),
    ("pulpa", 0.4, 2.4, "PRECIO BASE + IVA · SOLO FRUTA", "Precio base, más IVA."),
])

# el spot también en vertical: mismo montaje, otro encuadre. Se pide por separado porque
# el 16:9 y el 9:16 no se recortan entre sí, se montan cada uno.
PIEZAS["spot_v"] = dict(formato="9x16", nombre="FRESAS_spot_30s_9x16",
                        lineas=PIEZAS["spot"]["lineas"])

# ── «POV: hay fresa en enero» (2026) ─────────────────────────────────────────
# El formato que manda este año, según la investigación de `fresas/TENDENCIAS_2026.md`:
#   · sin caras (faceless) y en POV: los datos de Revid dan 114K de mediana a lo faceless
#     contra 67K con una persona en cuadro;
#   · menos de 40 caracteres hablados: mediana 123K contra 68K de los que hablan todo el rato;
#   · gancho en el primer segundo, texto en pantalla desde el fotograma 1 (más del 30 % mira
#     en silencio);
#   · 15-20 s, que es la mediana real de TikTok (16-20 s) y donde está el reparto por vista;
#   · final construido para que se GUARDE, porque guardar y compartir pesan más que el «me gusta».
POV_LINEAS = [
    ("macro", 0.0, 2.2, "POV: HAY FRESA EN ENERO", "Hay fresa en enero."),
    ("congelada", 0.3, 2.6, "SE CONGELÓ EL MISMO DÍA", ""),
    ("manos", 0.2, 2.4, "DEL CAMPO, TEMPRANO", ""),
    ("pulpa", 0.2, 2.6, "3 CUCHARADAS", ""),
    ("batido", 0.3, 2.8, "LECHE Y HIELO. NADA MÁS", ""),
    ("heladeria", 0.3, 2.6, "≈₡414 EL VASO", "Guardá este video."),
]
PIEZAS["pov"] = dict(formato="9x16", nombre="FRESAS_pov_congelador_18s_9x16",
                     lineas=POV_LINEAS, estilo="sub")
PIEZAS["pov_16"] = dict(formato="16x9", nombre="FRESAS_pov_congelador_18s_16x9",
                        lineas=POV_LINEAS, estilo="sub")
PIEZAS["pov_11"] = dict(formato="1x1", nombre="FRESAS_pov_congelador_18s_1x1",
                        lineas=POV_LINEAS, estilo="sub")
PIEZAS["pov_45"] = dict(formato="4x5", nombre="FRESAS_pov_congelador_18s_4x5",
                        lineas=POV_LINEAS, estilo="sub")

# versión larga del mismo corto: para donde se puede ver entero (web, WhatsApp, YouTube).
# Añade dos remates —para quién es y cómo llega— y cierra igual, pidiendo guardar.
POV_LARGO = POV_LINEAS[:6] + [
    ("barra", 0.3, 2.8, "PARA SODAS, CAFETERÍAS, HELADERÍAS", ""),
    ("entrega", 0.3, 2.8, "TARIFA PLANA POR ZONA · MÍNIMO 5 KG", "Pedidos por WhatsApp."),
    ("macro", 0.8, 2.4, "5 KG = ≈35 VASOS DE 14 OZ", "Rinde treinta y cinco vasos."),
]
PIEZAS["pov26"] = dict(formato="9x16", nombre="FRESAS_pov_congelador_26s_9x16",
                       lineas=POV_LARGO, estilo="sub")
PIEZAS["pov26_16"] = dict(formato="16x9", nombre="FRESAS_pov_congelador_26s_16x9",
                          lineas=POV_LARGO, estilo="sub")

# ── bloque D «cómo se usa»: montajes de 15 s ────────────────────────────────────
# El formato corto con voz completa: 3 frases, tres planos y el precio una vez. Es la pieza
# que se ve entera (watch time > shares) y la que se manda por WhatsApp.
# las frases se midieron contra su hueco ANTES de elegirlas: con 40 caracteres en 3,2 s la
# voz se aceleraba un 20 % (audible, y la casa no acelera). Ahora cada frase cabe sin forzar.
CTA = "PEDIDOS: WHATSAPP 6065 1612"

D47 = [
    # El rótulo se escribe PARA EL HUECO: en 9:16 con zona de 760 px el suelo de 4,5 %
    # admite ~7 letras por línea a cuerpo completo. «INGREDIENTES» (8,3 em) obligaba a
    # bajar a 83 px y el auditor lo marcaba. Tres palabras cortas dicen más que una larga.
    ("pulpa", 0.0, 3.0, "FRESA\nLECHE\nHIELO", "Fresa, leche y hielo."),
    ("batido", 0.3, 3.0, "CUCHARADAS\nPOR VASO", "Tres cucharadas por vaso."),
    ("macro", 0.2, 3.6, "TODO EL AÑO", "El mismo sabor todo el año."),
    ("batido", 1.4, 2.6, "≈₡414 EL VASO", "", "sub", CTA),
]
D50 = [
    ("macro", 0.0, 3.4, "POSTRE EN CINCO MINUTOS", "Pulpa congelada y mermelada."),
    ("pulpa", 0.3, 3.0, "Y LO QUE HAYA EN LA REFRI", "Y lo que haya en la refri."),
    ("mermelada", 0.3, 3.2, "CINCO MINUTOS", "Cinco minutos y hay postre."),
    ("mermelada", 1.6, 2.6, "2 KG · ₡7.800 BASE", "", "sub", CTA),
]
# 48 · «Hora pico»: la objeción del que atiende una soda, no del que compra fresas.
# 15 s, tres planos y el rendimiento como prueba (5 kg ≈ 35 vasos, dato de MARCA.md).
D48 = [
    ("barra", 0.0, 3.0, "HORA PICO", "En hora pico nadie limpia fresas.", "sub"),
    ("pulpa", 0.3, 3.0, "CUCHARA\nY LISTO", "Una cuchara de pulpa y listo.", "sub"),
    ("batido", 0.2, 3.2, "35 VASOS\nPOR PACK", "Un pack rinde treinta y cinco vasos.", "sub"),
    ("barra", 1.4, 2.6, "5 KG\n₡14.500 BASE", "", "sub", CTA),
]

PIEZAS["d48"] = dict(formato="9x16", nombre="FRESAS_d48_15s_9x16", lineas=D48, estilo="sub")
# --- bloque E (56) y bloque F (60, 61): las piezas con voz completa ---------------------
# 56 es la única de 30 s: va a un dueño de soda, que decide con números, no con estética.
D56 = [
    ("barra", 0.0, 6.4, "SI SU SODA\nSIRVE BATIDOS", "Si su soda sirve batidos, esto le cambia la cuenta.", "sub"),
    ("pulpa", 0.3, 6.4, "35 VASOS\nPOR PACK", "Un pack rinde treinta y cinco vasos.", "sub"),
    ("batido", 0.3, 6.4, "NO SE PASA", "La pulpa no se pasa porque está congelada.", "sub"),
    ("entrega", 0.3, 6.4, "≈₡414\nEL VASO", "Se pide por WhatsApp, con factura electrónica.", "sub", CTA),
]
D60 = [
    ("entrega", 0.0, 4.0, "DE POÁS", "Sale de Poás para Alajuela, Heredia y San José.", "sub"),
    ("campo", 0.3, 4.0, "Y TAMBIÉN\nLIBERIA", "Y también llega a Liberia y Bagaces.", "sub"),
    ("congelada", 0.3, 4.2, "TARIFA PLANA\nPOR ZONA", "Tarifa plana por zona.", "sub", CTA),
]
D61 = [
    ("campo", 0.0, 4.0, "QUE NO\nFALTE", "Que no falte fresa en la casa.", "sub"),
    ("congelada", 0.3, 4.0, "NI EN LA SODA", "Que no falte en la soda.", "sub"),
    ("batido", 0.3, 4.2, "UN PACK\nRINDE", "Un pack rinde y no se pasa.", "sub", CTA),
]
PIEZAS["d56"] = dict(formato="9x16", nombre="FRESAS_d56_30s_9x16", lineas=D56, estilo="sub")
PIEZAS["d60"] = dict(formato="9x16", nombre="FRESAS_d60_15s_9x16", lineas=D60, estilo="sub")
PIEZAS["d61"] = dict(formato="9x16", nombre="FRESAS_d61_15s_9x16", lineas=D61, estilo="sub")

# ══════════════════════════════════════════════════════════════════════════════════════
# PRIMER LOTE (guiones 3-20 de GUIONES_20.md). Se rodaron al final, con el motor ya
# probado: cada uno es una entrada de EDL y nada más. Los que el guion pide sin voz van
# sin voz (el feed se ve mudo); los de Stories van de una sola placa.
# ══════════════════════════════════════════════════════════════════════════════════════

# 3 · «La merma» — el enemigo es la fresa fresca del jueves
D03 = [
    ("barra", 0.0, 3.4, "LA FRESA\nFRESCA DURA\nPOCO", "La fresa fresca no aguanta la semana.", "sub"),
    ("macro", 0.3, 3.2, "CONGELADA\nDURA MESES", "Congelada dura meses.", "sub"),
    ("pulpa", 0.3, 3.6, "PULPA 1 KG\n₡13.000 BASE", "Pulpa en bolsa de un kilo.", "sub"),
    ("batido", 0.3, 3.8, "35 BATIDOS\nDE 14 OZ", "Rinde unos treinta y cinco batidos.", "sub"),
    ("entrega", 0.3, 3.4, "TARIFA PLANA\nPOR ZONA", "Le llega con tarifa plana.", "sub"),
    ("barra", 0.3, 2.6, "5 KG\n₡14.500 BASE", "", "sub", CTA),
]
# 4 · «Del campo al pack» — el proceso, que ninguna foto de producto cuenta
D04 = [
    ("campo", 0.0, 4.0, "POÁS,\nCOSTA RICA", "En Poás, la fresa se recoge temprano.", "sub"),
    ("manos", 0.3, 3.4, "SE CONGELA\nEL MISMO DÍA", "Y se congela el mismo día.", "sub"),
    ("macro", 0.3, 3.2, "PACK 5 KG", "Pack de cinco kilos.", "sub"),
    ("congelada", 0.3, 3.2, "₡14.500 BASE", "Base catorce mil quinientos.", "sub"),
    ("mermelada", 0.3, 3.4, "MERMELADA\n2 KG · ₡7.800", "Y mermelada con trozos.", "sub"),
    ("entrega", 0.3, 3.2, "TARIFA PLANA\nPOR ZONA", "Entrega con tarifa plana por zona.", "sub"),
    ("barra", 0.3, 2.6, "5 KG\n₡14.500 BASE", "", "sub", CTA),
]
# 5 · «3 errores» — lista numerada: el rótulo sostiene el ojo, no la voz
D05 = [
    ("macro", 0.0, 3.0, "3 ERRORES\nAL COMPRAR", "Tres errores al comprar fresa.", "sub"),
    ("congelada", 0.3, 5.8, "1 · COMPRAR\nPOR PESO", "Uno: comprar por peso sin saber qué rinde.", "sub"),
    ("batido", 0.3, 5.6, "≈35 BATIDOS\nDE 14 OZ", "Un pack rinde treinta y cinco batidos.", "sub"),
    ("pulpa", 0.3, 5.6, "2 · PULPA\nNO ES MERMELADA", "Dos: creer que la pulpa es mermelada.", "sub"),
    # 79 px = 4,1 % del alto. Partir el rótulo en tres líneas no subió el cuerpo: lo que lo
    # sube es decir menos. El precio ya lo dice la voz y lo repite la tarjeta de cierre.
    ("mermelada", 0.3, 5.6, "PULPA\nNO ES\nMERMELADA", "Son cosas distintas y precios distintos.", "sub"),
    ("barra", 0.3, 3.0, "3 · PREGUNTE\nLA RUTA", "Tres: no preguntar por la ruta.", "sub"),
    ("entrega", 0.3, 4.0, "TARIFA PLANA\nPOR ZONA", "Hay tarifa plana por zona.", "sub", CTA),
]
# 9 · «Por qué se congela el mismo día» — la pieza de búsqueda
D09 = [
    ("campo", 0.0, 4.5, "POÁS\nFRESA DE ALTURA", "En Poás la fresa madura despacio.", "sub"),
    ("manos", 0.3, 4.5, "SE RECOGE\nTEMPRANO", "Se recoge temprano.", "sub"),
    ("congelada", 0.3, 4.8, "SE CONGELA\nEL MISMO DÍA", "Y se congela el mismo día.", "sub"),
    ("macro", 0.3, 4.8, "SIN ROMPER\nLA CADENA\nDE FRÍO", "Sin romper la cadena de frío.", "sub"),
    ("pulpa", 0.3, 4.2, "PULPA 1 KG\n₡13.000 BASE", "Pulpa natural en bolsa de un kilo.", "sub"),
    ("entrega", 0.3, 3.6, "WHATSAPP\n6065 1612", "", "sub", CTA),
]
# 10 · institucional B2B (16:9) — el que se manda por correo
D10 = [
    ("campo", 0.0, 10.0, "", "", "sub"),
    ("campo", 0.3, 10.0, "FRESAS DE\nCOSTA RICA\nPOÁS", "Somos fresa de Poás, congelada para que dure.", "sub"),
    ("manos", 0.3, 10.0, "RECOGIDA Y\nCONGELADA\nEL MISMO DÍA", "Recogemos y congelamos el mismo día.", "sub"),
    ("macro", 0.3, 10.0, "PACK 5 KG\n₡14.500 BASE", "Fresa congelada en pack de cinco kilos.", "sub"),
    ("pulpa", 0.3, 10.0, "PULPA NATURAL\n1 KG · ₡13.000", "Pulpa natural, bolsa de un kilo, trece mil.", "sub"),
    ("mermelada", 0.3, 10.0, "MERMELADA\nCON TROZOS\n2 KG · ₡7.800", "Mermelada con trozos, cubeta de dos kilos.", "sub"),
    ("barra", 0.3, 10.0, "SODAS · CAFETERÍAS\nHELADERÍAS", "Trabajamos con sodas, cafeterías y heladerías.", "sub"),
    ("entrega", 0.3, 10.0, "TARIFA PLANA\nMÍNIMO 5 KG", "Entregamos con tarifa plana por zona.", "sub", CTA),
]
# 11 · bumper de 6 s (16:9, sin voz): marca y precio, nada más
D11 = [
    ("macro", 0.0, 2.5, "FRESAS DE\nCOSTA RICA", "", "sub"),
    ("barra", 0.4, 3.0, "5 KG · ₡14.500\n6065 1612", "", "sub"),
]
# 15 y 16 · feed 4:5 sin voz (el feed se ve mudo)
D15 = [
    ("macro", 0.0, 5.0, "FRESA\nCONGELADA", "", "sub"),
    ("congelada", 0.4, 7.0, "PACK 5 KG\n₡14.500 BASE", "", "sub", CTA),
]
D16 = [
    ("pulpa", 0.0, 5.0, "PULPA\n100 % NATURAL", "", "sub"),
    ("batido", 0.4, 7.0, "1 KG · ₡13.000\n≈35 BATIDOS", "", "sub", CTA),
]
# 19 · LinkedIn 45 s (16:9): previsibilidad, factura, tarifa plana
D19 = [
    ("campo", 0.0, 7.5, "ABASTECIMIENTO\nESTABLE", "", "sub"),
    ("congelada", 0.3, 7.5, "CONGELADO\nEL MISMO DÍA", "Congelamos el mismo día de la recolección.", "sub"),
    ("macro", 0.3, 7.5, "MARZO Y AGOSTO\nIGUAL", "El producto es el mismo en marzo y en agosto.", "sub"),
    ("pulpa", 0.3, 7.5, "PULPA Y\nMERMELADA", "También pulpa y mermelada, a precio base.", "sub"),
    ("entrega", 0.3, 7.5, "TARIFA PLANA\nCON FACTURA", "Con tarifa plana por zona y factura electrónica.", "sub"),
    ("barra", 0.3, 6.5, "WHATSAPP\n6065 1612", "Se pide por WhatsApp: atención humana.", "sub", CTA),
]
# 20 · WhatsApp Status 10 s: tres precios y el teléfono, sin voz
D20 = [
    ("macro", 0.0, 3.0, "PRECIOS\nDE HOY", "", "sub"),
    ("barra", 0.3, 3.2, "5 KG ₡14.500\n1 KG ₡13.000", "", "sub"),
    ("pulpa", 0.3, 3.4, "MERMELADA\n2 KG · ₡7.800", "", "sub", CTA),
]
# 13 · encuesta de Stories, tres placas de 7 s (sin voz; el sticker se pone al publicar)
# 71 px = 3,7 %: «¿CUÁNTO PAGÁS EL KILO?» en tres líneas no iba a subir del suelo nunca.
# En Costa Rica la pregunta se hace corta y así entra grande: «¿a cómo el kilo?».
D13A = [("macro", 0.0, 7.0, "¿A CÓMO\nEL KILO?", "", "sub")]
# 83 px = 4,3 %: sobraba «DESDE POÁS» (el plano ya lo dice y la marca está en pantalla)
D13B = [("campo", 0.0, 7.0, "TARIFA PLANA\nPOR ZONA", "", "sub")]
D13C = [("entrega", 0.0, 7.0, "PACK 5 KG\n₡14.500 BASE", "", "sub", CTA)]
# 18 · la placa que se mueve del carrusel (las otras cinco son fijas)
D18 = [("batido", 0.0, 6.0, "≈35 BATIDOS\nDE 14 OZ", "", "sub")]

def _pieza(clave, nombre, lineas, formato="9x16", tarjeta=True):
    d = dict(formato=formato, nombre=nombre, lineas=lineas, estilo="sub")
    if not tarjeta:
        d["sin_tarjeta"] = True
    PIEZAS[clave] = d

_pieza("d03", "FRESAS_d03_23s_9x16", D03)
_pieza("d04", "FRESAS_d04_30s_9x16", D04)
_pieza("d05", "FRESAS_d05_34s_9x16", D05, tarjeta=False)
_pieza("d09", "FRESAS_d09_30s_9x16", D09)
_pieza("d10", "FRESAS_d10_90s_16x9", D10, formato="16x9")
_pieza("d11", "FRESAS_d11_6s_16x9", D11, formato="16x9", tarjeta=False)
_pieza("d15", "FRESAS_d15_12s_4x5", D15, formato="4x5", tarjeta=False)
_pieza("d16", "FRESAS_d16_12s_4x5", D16, formato="4x5", tarjeta=False)
_pieza("d19", "FRESAS_d19_45s_16x9", D19, formato="16x9")
_pieza("d20", "FRESAS_d20_10s_9x16", D20, tarjeta=False)
_pieza("d13a", "FRESAS_d13a_7s_9x16", D13A, tarjeta=False)
_pieza("d13b", "FRESAS_d13b_7s_9x16", D13B, tarjeta=False)
_pieza("d13c", "FRESAS_d13c_7s_9x16", D13C, tarjeta=False)
_pieza("d18", "FRESAS_d18_6s_4x5", D18, formato="4x5", tarjeta=False)

# ── guiones 6, 8 y 14 (el resto del primer lote, cerrado el 17-12-2026) ─────────────
# 6 · POV soda en hora pico. El guion pedía una placa de barra con gente y prisa real y no
# la hay: esto es la VERSIÓN B que el propio guion autoriza —barra + batido— y se declara
# como tal, sin inventar clientes ni comandas. Sin locución: el POV se lee.
D06 = [
    ("barra", 0.0, 3.0, "POV: 6 PM\nOCHO BATIDOS", "", "sub"),
    ("barra", 0.3, 5.8, "LA FRESA\nNO PUEDE FALTAR", "", "sub"),
    ("batido", 0.3, 4.0, "UN PACK =\n≈35 BATIDOS", "", "sub"),
    ("entrega", 0.3, 3.0, "WHATSAPP\n6065 1612", "", "sub", CTA),
]
# 8 · Shorts 45 s «cuánto rinde un pack». Manual, no anuncio: qué entra, qué rinde, qué se
# guarda. Cierra en tarjeta porque el último dato es una lista de precios.
D08 = [
    ("congelada", 0.0, 4.0, "RINDE UN PACK\nDE 5 KG", "Cuánto rinde un pack de cinco kilos.", "sub"),
    ("macro", 0.3, 6.0, "≈35 BATIDOS\nDE 14 OZ", "Rinde unos treinta y cinco batidos de catorce onzas.", "sub"),
    ("pulpa", 0.3, 6.0, "PULPA 1 KG\n₡13.000", "La pulpa viene en bolsa de un kilo.", "sub"),
    ("mermelada", 0.3, 6.0, "MERMELADA 2 KG\n₡7.800", "La mermelada, en cubeta de dos kilos.", "sub"),
    ("batido", 0.3, 6.0, "EL AZÚCAR\nES SUYO", "El rendimiento es de fruta sola: el azúcar y la leche los pone usted.", "sub"),
    ("entrega", 0.3, 6.0, "MÍNIMO 5 KG\nEN POÁS", "El mínimo en Poás son cinco kilos.", "sub"),
    ("barra", 0.3, 6.0, "SODAS,\nCAFETERÍAS,\nHELADERÍAS", "Para sodas, cafeterías y heladerías.", "sub"),
]
_pieza("d06", "FRESAS_d06_15s_9x16", D06, tarjeta=False)
_pieza("d08", "FRESAS_d08_45s_9x16", D08)

PIEZAS["d47"] = dict(formato="9x16", nombre="FRESAS_d47_15s_9x16", lineas=D47, estilo="sub")
PIEZAS["d50"] = dict(formato="9x16", nombre="FRESAS_d50_15s_9x16", lineas=D50, estilo="sub")

DUR_TARJETA = {"9x16": 3.2, "16x9": 3.0, "1x1": 3.2, "4x5": 3.2, "2x3": 3.2,
               "historia": 6.5}
LEGAL = "Precios base; se agrega el IVA según factura electrónica."


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


# ─────────────────────────────────────────────────────────── voz
def seg(texto: str, voz: str = VOZ) -> float:
    return max(1.4, 0.083 * len(texto) + 0.55)


def voz_a_wav(texto: str, destino: str, voz: str | None = None) -> str:
    """Locución a WAV. `voz` permite un segundo hablante (los carteles son un diálogo)."""
    import asyncio
    import edge_tts
    mp3 = destino.replace(".wav", ".mp3")

    async def _f(_t=texto, _v=voz or VOZ, _m=mp3):
        await edge_tts.Communicate(_t, _v, rate=RITMO).save(_m)
    asyncio.run(_f())
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", mp3,
                    "-ar", "48000", "-ac", "1", destino], check=True)
    return destino


def dur_wav(path: str) -> float:
    import wave
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def ajustar_voz(src: str, destino: str, maximo: float) -> float:
    """Si la locución no cabe en su plano, se acelera como mucho un 15 % (nunca se corta)."""
    d = dur_wav(src)
    if d > maximo:
        tempo = min(1.15, d / maximo)
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", src,
                        "-filter:a", f"atempo={tempo:.4f}", destino], check=True)
        return dur_wav(destino)
    # si cabe, el archivo igual tiene que existir: el mezclador lo abre por nombre
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", src, destino],
                   check=True)
    return d


# ─────────────────────────────────────────────────────────── tarjeta final
def tarjeta_historia(formato: str) -> str:
    """Cierre de la historia: el lema manda, el precio acompaña.

    Aquí la tarjeta no es una lista de precios con un logo encima: es la frase que cierra
    el relato («que no falte») y, debajo, el cómo. Fondo rojo de marca porque es el único
    momento del vídeo en que habla la empresa y no la historia.
    """
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(BUILD, exist_ok=True)
    rojo = (189, 45, 66)
    crema = (255, 250, 243)
    miel = (244, 215, 134)
    verde = (23, 63, 48)

    def fuente(px):
        return ImageFont.truetype(FUENTE, int(px))

    if formato == "9x16":
        W, H = 1080, 1920
        im = Image.new("RGB", (W, H), rojo)
        d = ImageDraw.Draw(im)
        d.text((80, 210), "FRESAS DE COSTA RICA", font=fuente(38), fill=miel)
        d.text((80, 620), "QUE NO", font=fuente(168), fill=crema)
        d.text((80, 800), "FALTE.", font=fuente(168), fill=crema)
        d.text((80, 1010), "fresa congelada · pulpa · mermelada", font=fuente(42), fill=miel)
        d.rectangle([0, 1210, W, H], fill=crema)
        d.text((80, 1290), "WHATSAPP", font=fuente(36), fill=(88, 111, 98))
        d.text((80, 1340), "6065 1612", font=fuente(108), fill=verde)
        d.rectangle([80, 1500, W - 80, 1503], fill=(233, 222, 207))
        filas = [("pack 5 kg", "₡14.500 base"), ("pulpa 1 kg", "₡13.000 base"),
                 ("mermelada 2 kg", "₡7.800 base")]
        y = 1548
        for a, b in filas:
            d.text((80, y), a, font=fuente(36), fill=(88, 111, 98))
            d.text((W - 80, y), b, font=fuente(38), fill=rojo, anchor="ra")
            y += 62
        d.text((80, 1780), "precios base + IVA · se pide por WhatsApp · sin checkout",
               font=fuente(28), fill=(88, 111, 98))
    else:
        W, H = 1280, 720
        im = Image.new("RGB", (W, H), rojo)
        d = ImageDraw.Draw(im)
        d.text((72, 74), "FRESAS DE COSTA RICA", font=fuente(30), fill=miel)
        d.text((72, 190), "QUE NO", font=fuente(112), fill=crema)
        d.text((72, 300), "FALTE.", font=fuente(112), fill=crema)
        d.text((72, 450), "fresa congelada · pulpa · mermelada", font=fuente(30), fill=miel)
        d.text((72, 520), "WhatsApp 6065 1612", font=fuente(40), fill=crema)
        d.rectangle([700, 74, 1210, H - 74], fill=crema)
        d.text((740, 110), "PEDIDOS", font=fuente(24), fill=(88, 111, 98))
        filas = [("pack 5 kg", "₡14.500"), ("pulpa 1 kg", "₡13.000"),
                 ("mermelada 2 kg", "₡7.800")]
        y = 180
        for a, b in filas:
            d.text((740, y), a, font=fuente(26), fill=(88, 111, 98))
            d.text((1170, y - 12), b, font=fuente(44), fill=rojo, anchor="ra")
            y += 86
        d.text((740, 470), "precios base + IVA", font=fuente(22), fill=(88, 111, 98))
        d.text((740, 502), "sin checkout · atención humana", font=fuente(22), fill=(88, 111, 98))

    out = f"{BUILD}/tarjeta_historia_{formato}.png"
    im.save(out)
    return out


def tarjeta(formato: str, tipo: str = "precios") -> str:
    """Carta de cierre con la paleta del sitio: crema, banda roja, precios base y teléfono.

    Dos maquetas, no una escalada: el 9:16 es una pieza vertical (banda, tres precios a lo
    ancho, teléfono grande) y el 16:9 una tarjeta apaisada a dos columnas. Escalar la misma
    maqueta es lo que deja media pantalla vacía.
    """
    if tipo == "historia":
        return tarjeta_historia(formato)
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(BUILD, exist_ok=True)
    items = [("FRESA CONGELADA", "pack 5 kg", "\u20a114.500 base"),
             ("PULPA 100% NATURAL", "bolsa 1 kg", "\u20a113.000 base"),
             ("MERMELADA CON TROZOS", "cubeta 2 kg", "\u20a17.800 base")]

    def fuente(px):
        return ImageFont.truetype(FUENTE, int(px))

    if formato == "9x16":
        W, H = 1080, 1920
        im = Image.new("RGB", (W, H), (255, 250, 243))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 470], fill=(189, 45, 66))
        d.text((72, 84), "FRESAS", font=fuente(112), fill=(255, 250, 243))
        d.text((76, 210), "DE COSTA RICA", font=fuente(62), fill=(244, 215, 134))
        d.text((76, 300), "fresa congelada \u00b7 pulpa \u00b7 mermelada",
               font=fuente(38), fill=(255, 250, 243))
        d.text((76, 372), "DEL CAMPO A SU COCINA", font=fuente(34), fill=(233, 222, 207))
        y = 560
        for titulo, pres, precio in items:
            d.text((72, y), titulo, font=fuente(46), fill=(23, 63, 48))
            d.text((72, y + 58), pres, font=fuente(34), fill=(88, 111, 98))
            d.text((72, y + 106), precio, font=fuente(76), fill=(189, 45, 66))
            y += 208
            d.rectangle([72, y - 34, W - 72, y - 31], fill=(233, 222, 207))
        d.rectangle([0, 1290, W, 1700], fill=(40, 100, 68))
        d.text((72, 1348), "WHATSAPP", font=fuente(40), fill=(244, 215, 134))
        d.text((72, 1410), "6065 1612", font=fuente(122), fill=(255, 250, 243))
        d.text((72, 1560), "Atenci\u00f3n humana \u00b7 ruta desde Po\u00e1s",
               font=fuente(38), fill=(220, 231, 223))
        d.text((72, 1610), "pedido m\u00ednimo 5 kg en Po\u00e1s", 
               font=fuente(38), fill=(220, 231, 223))
        # el pie se mide: si no cabe en el margen, se parte. Un texto que se sale del
        # cuadro es el error más barato de cometer y el más visible.
        pie = ["Precios base + IVA", "seg\u00fan factura electr\u00f3nica",
               "tarifa plana por zona \u00b7 sin checkout"]
        yy = 1748
        for ln in pie:
            d.text((72, yy), ln, font=fuente(30), fill=(88, 111, 98))
            yy += 44
    else:
        W, H = 1280, 720
        im = Image.new("RGB", (W, H), (255, 250, 243))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 470, H], fill=(189, 45, 66))
        d.text((54, 64), "FRESAS", font=fuente(84), fill=(255, 250, 243))
        d.text((56, 158), "DE COSTA RICA", font=fuente(44), fill=(244, 215, 134))
        d.text((56, 226), "fresa congelada", font=fuente(32), fill=(255, 250, 243))
        d.text((56, 266), "pulpa \u00b7 mermelada", font=fuente(32), fill=(255, 250, 243))
        d.rectangle([54, 340, 414, 344], fill=(255, 250, 243))
        d.text((56, 380), "WHATSAPP", font=fuente(30), fill=(244, 215, 134))
        d.text((56, 424), "6065 1612", font=fuente(62), fill=(255, 250, 243))
        d.text((56, 520), "Atenci\u00f3n humana", font=fuente(28), fill=(220, 231, 223))
        d.text((56, 556), "ruta desde Po\u00e1s", font=fuente(28), fill=(220, 231, 223))
        y = 96
        for titulo, pres, precio in items:
            d.text((520, y), titulo, font=fuente(40), fill=(23, 63, 48))
            d.text((520, y + 48), pres, font=fuente(28), fill=(88, 111, 98))
            d.text((520, y + 84), precio, font=fuente(56), fill=(189, 45, 66))
            y += 168
            d.rectangle([520, y - 26, 1220, y - 23], fill=(233, 222, 207))
        d.text((520, 620), "Precios base + IVA \u00b7 sin checkout en l\u00ednea",
               font=fuente(26), fill=(88, 111, 98))
        d.text((520, 656), "tarifa plana por zona \u00b7 atenci\u00f3n por WhatsApp",
               font=fuente(26), fill=(88, 111, 98))

    out = f"{BUILD}/tarjeta_{formato}.png"
    im.save(out)
    return out


def tarjeta_feed(W: int, H: int, dur: float = 4.0) -> str:
    """Tarjeta de cierre para feed (1:1 y 4:5): misma paleta, misma jerarquía.

    El pie de la tarjeta repite lo que la pieza no dice: cómo se pide. Nada más.
    """
    from PIL import Image, ImageDraw, ImageFont
    VERDE, CREMA, MIEL = (23, 63, 48), (255, 250, 243), (244, 215, 134)
    im = Image.new("RGB", (W, H), VERDE)
    d = ImageDraw.Draw(im)
    ft = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    # todo por fracción del alto: la primera versión dejaba el 40 % inferior vacío y la
    # tarjeta parecía un banner sin terminar
    esc = W / 1080.0
    x = int(88 * esc)
    def T(txt, px, col, yfrac):
        d.text((x, int(H * yfrac)), txt, font=ImageFont.truetype(ft, int(px * esc)), fill=col)
    T("FRESAS DE COSTA RICA · POÁS", 26, MIEL, 0.115)
    T("GUARDÁ", 116, CREMA, 0.175)
    T("ESTE VIDEO", 116, CREMA, 0.175 + 0.112)
    yr = 0.505
    d.line([x, int(H * yr), W - x, int(H * yr)], fill=MIEL, width=max(3, int(4 * esc)))
    T("PEDIDOS POR WHATSAPP · SIN CHECKOUT", 24, CREMA, yr + 0.035)
    T("6065 1612", 92, MIEL, yr + 0.085)
    T("fresas-costa-rica.vercel.app", 26, (207, 224, 216), yr + 0.235)
    T("precios base + IVA · factura electrónica · atención humana", 21,
      (175, 196, 186), yr + 0.285)
    out = f"{BUILD}/tarjeta_feed_{W}x{H}.png"
    im.save(out)
    return out


def clip_tarjeta(formato: str, dur: float, tipo: str = "precios") -> str:
    TAM = {"9x16": (1080, 1920), "16x9": (1280, 720),
           "1x1": (1080, 1080), "4x5": (1080, 1350), "2x3": (1080, 1620)}
    W, H = TAM[formato]
    # la tarjeta de cierre se maqueta por proporción: 1:1, 4:5 y 2:3 comparten la de feed
    png = (tarjeta_feed(W, H) if formato in ("1x1", "4x5", "2x3") else tarjeta(formato, tipo))
    out = f"{BUILD}/tarjeta_{tipo}_{formato}.mp4"
    # push-in lentísimo sobre la tarjeta: una foto fija es lo más falso que hay
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-loop", "1", "-t", str(dur),
                    "-i", png, "-vf",
                    f"scale={W}:{H},setsar=1,zoompan=z='1+0.02*on/{int(dur * 24)}':d=1:"
                    f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=24,"
                    "format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", out], check=True)
    return out


# ─────────────────────────────────────────────────────────── montaje
def _corte(plano: str, entrada: float, dur: float, formato: str, idx: int) -> str:
    out = f"{BUILD}/corte_{idx:02d}_{formato}.mp4"
    # si el plano pedido es más largo que el rodaje de 4 s, se usa la versión larga
    src = f"{BUILD}/shot_{plano}_largo.mp4"
    if dur > 7.05:                       # cortes de 8 a 12 s: el plano largo de 12,5 s
        seg = f"{BUILD}/shot_{plano}_seg.mp4"
        if os.path.exists(seg):
            src = seg
    if not (dur > 4.05 and os.path.exists(src)):
        src = f"{BUILD}/shot_{plano}.mp4"
    if formato == "9x16":
        recortes = {}
        if os.path.exists(f"{BUILD}/recortes.json"):
            for ln in open(f"{BUILD}/recortes.json"):
                try:
                    d = json.loads(ln)
                    recortes[d["nombre"]] = d["x"]
                except Exception:
                    pass
        x = recortes.get(os.path.basename(src).replace("shot_", "").replace(".mp4", ""),
                         recortes.get(plano, 437))
        vf = (f"crop=405:720:{x}:0,scale=1080:1920:flags=lanczos,setsar=1,"
              "fps=24,format=yuv420p")
    elif formato == "1x1":
        # del máster 1280x720 se recorta el centro a cuadrado y se reescala a 1080
        vf = ("crop=720:720:280:0,scale=1080:1080:flags=lanczos,setsar=1,"
              "fps=24,format=yuv420p")
    elif formato == "4x5":
        vf = ("crop=576:720:352:0,scale=1080:1350:flags=lanczos,setsar=1,"
              "fps=24,format=yuv420p")
    elif formato == "2x3":
        # tablero: 480x720 del centro del máster -> 1080x1620
        vf = ("crop=480:720:400:0,scale=1080:1620:flags=lanczos,setsar=1,"
              "fps=24,format=yuv420p")
    else:
        vf = "scale=1280:720,setsar=1,fps=24,format=yuv420p"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-ss", f"{entrada:.2f}",
                    "-t", f"{dur:.2f}", "-i", src, "-vf", vf,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out],
                   check=True)
    return out


def partir_rotulo(texto: str, ancho: int) -> str:
    """Corta el rótulo por sus segmentos («·»), no por caracteres.

    `textwrap` dejaba «BASE» solo en la segunda línea de «PACK 5 KG · ₡14.500 BASE»: el
    precio partido del producto. Un rótulo se parte donde tiene sentido, no donde cabe.
    """
    segs = [x.strip() for x in texto.split("·")]
    lineas, act = [], ""
    for seg in segs:
        cand = f"{act} · {seg}" if act else seg
        if act and len(cand) > ancho:
            lineas.append(act)
            act = seg
        else:
            act = cand
    if act:
        lineas.append(act)
    # un segmento solo demasiado largo: se deja tal cual (mejor ancho que cortado)
    return "\n".join(lineas)


def ajustar_mp4(path: str, objetivo: float = -14.0, tp_max: float = -1.4,
                vueltas: int = 5) -> dict:
    """Lazo cerrado sobre el ARCHIVO FINAL: loudness y pico reales, no los del wav.

    El limitador del wav deja el pico de muestra a −1,5 dBFS, pero el AAC y los picos
    inter-muestra lo suben: tres piezas quedaron con true peak +0,2 / +0,7 dBTP, o sea
    clip en el teléfono. Aquí se mide el MP4 ya codificado y se corrige solo el audio,
    con `-c:v copy` (no se vuelve a tocar la imagen).
    """
    import json as _json
    import re
    for n in range(vueltas):
        r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-af",
                            "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True)
        m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
        if not m:
            return dict(ok=False, nota="no se pudo medir")
        d = _json.loads(m.group(0))
        i, tp = float(d["input_i"]), float(d["input_tp"])
        falta = objetivo - i
        if abs(falta) <= 0.3 and tp <= tp_max:
            return dict(ok=True, i=round(i, 2), tp=round(tp, 2), vueltas=n)
        g = max(-3.0, min(falta, 3.0))
        # el limitador trabaja por debajo del techo porque el pico INTER-MUESTRA que crea el
        # AAC sube hasta 1,5 dB por encima del pico de muestra. Con 1,0 dB de margen las
        # piezas de 15 s salieron a −0,86 y −0,81 dBTP (por encima del techo de −1,0): clip
        # en el teléfono. Margen de 2,0 dB y una vuelta más de lazo.
        lim = 10 ** ((tp_max - 2.0) / 20)
        tmp = path.replace(".mp4", "_a.mp4")
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", path, "-c:v", "copy",
                        "-af", f"volume={g:.2f}dB,alimiter=limit={lim:.4f}:"
                               f"attack=3:release=40:level=false,aresample=48000",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, path)
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
    d = _json.loads(m.group(0)) if m else {}
    return dict(ok=False, i=float(d.get("input_i", 0)), tp=float(d.get("input_tp", 0)),
                vueltas=vueltas)


def _duracion(path: str) -> float:
    """Duración en segundos leída de la cabecera (sin ffprobe: no está en esta máquina)."""
    import re
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path],
                       capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r)
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _medir(path: str) -> dict:
    import json as _json
    import re
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path, "-map", "0:a",
                        "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", r.stderr, re.S)
    d = _json.loads(m.group(0))
    return dict(i=float(d["input_i"]), tp=float(d["input_tp"]), lra=float(d["input_lra"]))


def normalizar(origen: str, destino: str, dur: float, objetivo: float = -14.0) -> dict:
    """Loudness a −14 LUFS en dos pasadas.

    En una sola pasada `loudnorm` adivina y se queda corto: las primeras piezas salieron a
    −16,5 y −19,7 LUFS (medido), o sea 2 a 5 dB más bajas que la norma de redes — y en el
    teléfono eso se oye como «este vídeo suena bajito». Primero se mide, después se aplica
    la ganancia con los valores medidos.
    """
    import json as _json
    import re
    med = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", origen, "-af",
                          f"loudnorm=I={objetivo}:TP=-1.5:LRA=11:print_format=json",
                          "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", med.stderr, re.S)
    if not m:
        raise RuntimeError("no se pudo medir el loudness")
    d = _json.loads(m.group(0))
    af = (f"loudnorm=I={objetivo}:TP=-1.5:LRA=11:"
          f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
          f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:"
          f"offset={d['target_offset']}:linear=true,"
          f"aresample=48000,atrim=0:{dur:.2f},asetpts=N/SR/TB")
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", origen,
                    "-af", af, "-ar", "48000", "-ac", "2", destino], check=True)

    # segunda pasada: se vuelve a medir el resultado y se aplica la ganancia que quedó
    # pendiente, sin pasarse del techo de pico. Sin esto las piezas cortas se quedaban
    # 1,5 dB abajo y el juego completo no sonaba parejo.
    for _ in range(3):
        d2 = _medir(destino)
        falta = objetivo - d2["i"]
        if abs(falta) < 0.35:
            break
        # si el pico ya está pegado al techo, NO se renuncia a la ganancia: se limita.
        # Antes se hacía `g = min(falta, margen)` y con la música continua el margen salía
        # negativo, así que la pieza se quedaba 1,5 dB abajo (−15,5 LUFS) sin avisar.
        g = max(-3.0, min(falta, 6.0))
        tmp = destino.replace(".wav", "_tmp.wav")
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", destino,
                        "-af", f"volume={g:.2f}dB,"
                               f"acompressor=threshold=0.25:ratio=3:attack=5:release=120,"
                               f"alimiter=limit=0.841:attack=3:release=40:level=false,"
                               f"aresample=48000",
                        "-ar", "48000", "-ac", "2", tmp], check=True)
        os.replace(tmp, destino)
    return dict(objetivo=objetivo, medido_antes=float(d["input_i"]),
                medido=round(_medir(destino)["i"], 2))


def frames_de(path: str) -> int:
    """Cuenta fotogramas reales del clip (4x4 en gris: 1 byte por píxel y por fotograma).

    Los cortes no duran exactamente lo que se pide: `-ss`/`-t` cortan a fotograma, y el
    concat conserva lo que hay. Ese medio fotograma por corte se acumulaba y los subtítulos
    acababan entrando un plano tarde. La línea de tiempo se arma con lo que el archivo
    tiene, no con lo que se pidió.
    """
    from imageio_ffmpeg import get_ffmpeg_exe
    p = subprocess.run([get_ffmpeg_exe(), "-v", "error", "-i", path, "-f", "rawvideo",
                        "-pix_fmt", "gray", "-s", "4x4", "-"], capture_output=True)
    return len(p.stdout) // 16


def montar(clave: str) -> dict:
    # UN máster, TODOS los formatos: `--formato=16x9|1x1|4x5|2x3` vuelve a montar la misma
    # pieza cambiando sólo el encuadre y la maqueta del rótulo. El audio se re-normaliza en
    # cada formato (el archivo final es el que se mide), y los intermedios llevan el formato
    # en el nombre para no pisarse entre tandas.
    pedido = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--formato=")), None)
    pieza = dict(PIEZAS[clave])
    if pedido:
        pieza["formato"] = pedido
        pieza["nombre"] = f"{PIEZAS[clave]['nombre'].rsplit('_', 1)[0]}_{pedido}"
        clave = f"{clave}_{pedido}"
    formato = pieza["formato"]
    lineas = pieza["lineas"]
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(SALIDAS, exist_ok=True)

    # 1) cortes
    cortes, t, info = [], 0.0, []
    for i, ln in enumerate(lineas):
        plano, ent, dur, rotulo, voz = ln[:5]
        estilo = ln[5] if len(ln) > 5 else pieza.get("estilo", "caja")
        pie = ln[6] if len(ln) > 6 else pieza.get("pie")   # pie de contacto opcional
        clip = _corte(plano, ent, dur, formato, i)
        cortes.append(clip)
        real = frames_de(clip) / 24.0
        info.append(dict(plano=plano, t0=round(t, 3), t1=round(t + real, 3),
                         rotulo=rotulo, voz=voz, estilo=estilo, pie=pie))
        t += real
    dur_total_cuerpo = t
    piezas_finales = list(cortes)
    if not pieza.get("sin_tarjeta"):
        dt = DUR_TARJETA[pieza["tarjeta"]] if pieza.get("tarjeta") else DUR_TARJETA[formato]
        card = clip_tarjeta(formato, dt, pieza.get("tarjeta", "precios"))
        piezas_finales.append(card)
        t += frames_de(card) / 24.0
    else:
        dur_total_cuerpo = t            # sin tarjeta, la pieza es exactamente el cuerpo
    lista = f"{BUILD}/lista_{clave}.txt"
    with open(lista, "w") as f:
        for c in piezas_finales:
            f.write(f"file '{c}'\n")
    mudo = f"{BUILD}/{clave}_mudo.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lista, "-c", "copy", mudo], check=True)

    # 2) voz
    wavs, ajustes = [], []
    for i, ln in enumerate(info):
        if not ln["voz"].strip():
            ajustes.append(dict(linea=i, dur=0.0, slot=round(ln["t1"] - ln["t0"], 2),
                                factor=0.0, cabe=True, sin_voz=True))
            continue
        crudo = f"{BUILD}/vo_{clave}_{i}.wav"
        voz_a_wav(ln["voz"], crudo)
        slot = (ln["t1"] - ln["t0"]) - 0.15
        fin = f"{BUILD}/vo_{clave}_{i}_ok.wav"
        d = ajustar_voz(crudo, fin, slot)
        ajustes.append(dict(linea=i, dur=round(d, 2), slot=round(slot, 2),
                            factor=round(d / max(slot, 1e-6), 3),
                            cabe=d <= slot + 1e-3))
        wavs.append((fin, ln["t0"]))

    # 3) rótulos + marca (PIL por tubería) y mezcla de voz + música
    dur_tarjeta = DUR_TARJETA[pieza["tarjeta"]] if pieza.get("tarjeta") else DUR_TARJETA[formato]
    dur_total = t          # la línea de tiempo real, fotograma contado

    entradas = ["-i", mudo]
    filtros = []
    for i, (w, t0) in enumerate(wavs):
        entradas += ["-i", w]
        ms = int(t0 * 1000)
        filtros.append(f"[{i + 1}:a]aresample=48000,adelay={ms}|{ms},volume=1.0[v{i}]")
    n = len(wavs)
    pista_mus = (f"{BUILD}/musica_historia.wav" if pieza.get("musica") == "historia"
                 else f"{BUILD}/musica.wav")
    # la música tiene que cubrir TODA la pieza. `musica.wav` se generó para 8,4 s (12,5 s de
    # pista) y las piezas de 18 y 26 s se quedaban con 4 s de silencio al final: lo cazó la
    # puerta de dead-air de `fresas/auditar.py`, no el oído.
    if not os.path.exists(pista_mus) or _duracion(pista_mus) < dur_total + 1.0:
        import musica_fresas as _mf
        if pieza.get("musica") == "historia":
            _mf.generar_historia(max(66.0, dur_total + 4), pista_mus)
        else:
            _mf.generar(dur_total + 4, pista_mus)
    entradas += ["-i", pista_mus]
    vol_mus = 0.16 if n else 0.42      # sin locución la música es la única voz: sube
    filtros.append(f"[{n + 1}:a]atrim=0:{dur_total:.2f},volume={vol_mus},"
                   f"afade=t=out:st={dur_total - 1.2:.2f}:d=1.2[m]")
    etiquetas = "".join(f"[v{i}]" for i in range(n))
    if n:
        filtros.append(f"{etiquetas}[m]amix=inputs={n + 1}:normalize=0:duration=longest[mix]")
    else:
        filtros.append("[m]anull[mix]")
    # compresión suave antes de normalizar: sin esto el limitador de pico se come 2-3 dB
    # de la ganancia y las piezas quedaban a −16,8 LUFS en vez de −14.
    filtros.append(f"[mix]acompressor=threshold=0.125:ratio=3:attack=5:release=140:"
                   f"makeup=2,atrim=0:{dur_total:.2f},asetpts=N/SR/TB[a]")
    cruda = f"{BUILD}/{clave}_mix.wav"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", *entradas,
                    "-filter_complex", ";".join(filtros), "-map", "[a]",
                    "-ar", "48000", "-ac", "2", cruda], check=True)
    pista = f"{BUILD}/{clave}_final.wav"
    loud = normalizar(cruda, pista, dur_total)

    import rotular
    final = f"{SALIDAS}/{pieza['nombre']}.mp4"
    rotular.quemar(mudo, final, info, formato, marca_fin=dur_total_cuerpo, audio=pista,
                   geo_out=f"{BUILD}/{clave}_rotulos.json")
    cierre = ajustar_mp4(final)
    d = dict(pieza=clave, archivo=final, formato=formato, audio=cierre,
             duracion=round(dur_total, 2), info=info, voz=ajustes,
             mb=round(os.path.getsize(final) / 1048576, 2))
    print(f"  ✓ {pieza['nombre']}: {dur_total:.1f} s · {formato} · {d['mb']} MB · "
          f"voz cabe: {sum(1 for a in ajustes if a['factor'] <= 1.02)}/"
          f"{len(ajustes)} (máx {max(a['factor'] for a in ajustes):.2f})")
    return d


def main() -> None:
    pedidas = [a for a in sys.argv[1:] if a in PIEZAS]
    os.makedirs(SALIDAS, exist_ok=True)
    # se MERGE con lo ya registrado: montar una pieza suelta no puede borrar el registro de
    # las demás (pasó, y el panel y el QA se quedaron midiendo una sola pieza sin avisar)
    ruta = f"{BUILD}/montaje.json"
    previas = {}
    if os.path.exists(ruta):
        for d in json.load(open(ruta)):
            previas[d["pieza"]] = d
    for k in (pedidas or list(PIEZAS)):
        previas[k] = montar(k)
    orden = {k: i for i, k in enumerate(PIEZAS)}
    res = sorted(previas.values(), key=lambda d: orden.get(d["pieza"], 99))
    json.dump(res, open(ruta, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
