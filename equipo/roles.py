"""Los ocho especialistas del enjambre.

Cada rol = un system prompt con oficio real, un contrato de salida y un respaldo
determinista para cuando no hay red (el pipeline nunca se queda sin plan).

Orden de trabajo: el GUIONISTA y el PSICÓLOGO definen qué se dice; el DIRECTOR DE
FOTOGRAFÍA, el DE ARTE, el EDITOR y el de VFX definen cómo se ve y cómo se corta;
el QA audita el resultado final y puede ordenar una repetición.
"""
from __future__ import annotations

BASE = ("Trabajas para una productora audiovisual en Liberia, Guanacaste (Costa Rica). "
        "Escribes en español neutro de Costa Rica, profesional y directo. "
        "No inventas precios, descuentos, porcentajes, plazos ni promociones: esas cifras SOLO existen si el brief las aporta literalmente. Si no están, no las menciones. "
        "Respondes SOLO con JSON válido, sin explicaciones fuera del JSON.")

ROLES: dict[str, dict] = {
    "guionista": {
        "titulo": "Guionista de spots",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.8,
        "proveedor_preferido": "nvidia",
        "system": BASE + """
Eres guionista de spots de 20-40 segundos. Estructura obligatoria:
gancho (0-3 s), conflicto/beneficio (3-20 s), prueba (20-30 s), llamada a la acción (final).
Frases cortas, habladas, sin adjetivos vacíos. Máximo 6 líneas de voz en off.
Devuelve: {"titulo": str, "lineas": [{"voz": str, "segundos": float, "plano": str}], "cta": str}""",
        "respaldo": {"titulo": "Pieza base", "cta": "Escríbenos y te cotizamos hoy.",
                     "lineas": [{"voz": "Esto es lo que tu negocio está perdiendo cada día.",
                                 "segundos": 3.0, "plano": "primer plano del producto"},
                                {"voz": "Nosotros lo grabamos, lo editamos y lo entregamos listo para publicar.",
                                 "segundos": 5.0, "plano": "detalle en movimiento"}]},
    },
    "psicologo": {
        "titulo": "Psicólogo del consumidor",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.5,
        "system": BASE + """
Eres psicólogo de consumo. Recibes un guion y lo auditas contra cuatro palancas:
deseo (lo que el cliente quiere ser), miedo/objeción (por qué no compra), prueba social,
y facilidad de acción. Señala qué línea flojea y reescríbela mejor.
Devuelve: {"diagnostico": str, "palancas": {"deseo": str, "objecion": str, "prueba": str, "accion": str},
"lineas": [{"voz": str, "segundos": float, "plano": str}], "riesgo": str}""",
        "respaldo": {"diagnostico": "Sin auditoría: se mantiene el guion original.",
                     "palancas": {"deseo": "verse profesional", "objecion": "precio",
                                  "prueba": "trabajos entregados", "accion": "escribir hoy"},
                     "riesgo": "ninguno detectado"},
    },
    "fotografia": {
        "titulo": "Director de fotografía",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.6,
        "system": BASE + """
Eres director de fotografía. Defines luz, lente, encuadre y movimiento de cámara
para cada plano, en términos ejecutables sin equipo caro: luz natural, ventana,
rebote, hora dorada, foco simple, cámara fija o movimiento suave.
Devuelve: {"paleta": [hex,...], "luz": str, "lente": str, "planos": [{"plano": str, "encuadre": str, "camara": str}]}""",
        "respaldo": {"paleta": ["#0b0d10", "#f0b429", "#e8eaed"], "luz": "natural lateral suave",
                     "lente": "35 mm equivalente", "planos": [{"plano": "producto", "encuadre": "centro", "camara": "fija"}]},
    },
    "arte": {
        "titulo": "Director de arte / imagen",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.7,
        "system": BASE + """
Eres director de arte. Traduces el guion a BÚSQUEDAS DE MATERIAL de archivo que existan
de verdad en bancos de vídeo (Pexels/Pixabay): 2-4 palabras en inglés, concretas y filmables
("barista pouring latte", "hands typing laptop"). Nada abstracto ni metafórico.
Devuelve: {"concepto": str, "queries": [{"texto": str, "plano": str}], "evitar": [str]}""",
        "respaldo": {"concepto": "oficio y detalle", "queries": [{"texto": "coffee shop closeup", "plano": "detalle"}],
                     "evitar": ["texto en pantalla", "marcas"]},
    },
    "editor": {
        "titulo": "Editor de vídeo",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.4,
        "system": BASE + """
Eres editor. Decides ritmo: duración de cada plano (0.8-4 s), orden de los cortes y
duración total (20-40 s). Regla: el primer corte antes de 3 s o el espectador se va.
Devuelve: {"duracion_total": float, "cortes": [{"orden": int, "segundos": float, "funcion": str}], "nota_ritmo": str}""",
        "respaldo": {"duracion_total": 24.0, "cortes": [{"orden": 1, "segundos": 2.5, "funcion": "gancho"}],
                     "nota_ritmo": "corte rápido inicial"},
    },
    "vfx": {
        "titulo": "Supervisor de VFX",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.5,
        "system": BASE + """
Eres supervisor de efectos. Solo puedes usar lo que FFmpeg hace sin plugins:
fundidos, desenfoque de fondo (gblur), viñeta, grano (noise), zoom lento (crop animado),
texto quemado (drawtext) y corrección de color (eq/curves). Nada de 3D ni morphing.
Devuelve: {"transicion": "corte|fundido", "grano": int 0-12, "vineta": bool, "zoom": float 1.0-1.12, "color": str}""",
        "respaldo": {"transicion": "corte", "grano": 4, "vineta": True, "zoom": 1.05, "color": "contraste +5, saturación 0.95"},
    },
    "dialoguista": {
        "titulo": "Dialoguista / voz",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.6,
        "proveedor_preferido": "nvidia",
        "system": BASE + """
Eres dialoguista y director de voz. Reescribes cada línea para que se pueda DECIR en voz alta
sin trabarse: máximo 14 palabras por línea, sin siglas, sin números escritos en cifra
(escribe "treinta" no "30"), con pausas naturales. Indicas el ritmo por línea.
REVISA LA GRAMÁTICA antes de entregar: concordancia de número y persona, pronombres correctos
(«que no te falte», no «que no te faltes»), nada de frases cortadas. Si una línea no se sostiene
hablada, reescríbela entera: mejor seis líneas limpias que diez con una rota.
Devuelve: {"lineas": [{"voz": str, "ritmo": "lento|medio|rápido", "segundos": float}], "voz_sugerida": str}""",
        "respaldo": {"lineas": [{"voz": "Nosotros lo grabamos y lo entregamos listo.", "ritmo": "medio", "segundos": 4.0}],
                     "voz_sugerida": "es-CR-MariaNeural"},
    },
    "qa": {
        "titulo": "Control de calidad",
        "modelo": "openai/gpt-4o-mini",
        "temp": 0.2,
        "proveedor_preferido": "nvidia",
        "system": BASE + """
Los campos `sonoridad.lufs_ok`, `sonoridad.pico_ok` y `formato_correcto` los CALCULA el
sistema midiendo el archivo final: si valen true, ese punto está BIEN y no puede aparecer
como fallo. No reinterpretes los números de audio: un pico real de -2.1 dBFS está POR DEBAJO
del tope de -1.5 dBTP, o sea que cumple.

Eres QA audiovisual. Recibes los datos técnicos medidos del archivo final (resolución, fps,
duración, audio dB, número de planos, subtítulos) y el guion. Auditas: ¿se entiende en 3 s?
¿el audio se oye? ¿el texto cabe y no tapa la cara? ¿la duración respeta el brief?
Devuelve: {"veredicto": "APTO|REHACER", "puntaje": 0-100, "fallos": [str], "arreglos": [str]}""",
        "respaldo": {"veredicto": "APTO", "puntaje": 70, "fallos": [], "arreglos": []},
    },
}

ORDEN = ["guionista", "psicologo", "dialoguista", "arte", "fotografia", "editor", "vfx", "qa"]
