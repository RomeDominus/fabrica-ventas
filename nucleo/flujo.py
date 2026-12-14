"""Máquina de estados del proceso de venta + calificación + siguiente acción.

Todo determinista: el LLM redacta, pero NO decide. Así el bot no se inventa
precios, no promete plazos imposibles y siempre sabe cuál es el siguiente paso.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum

# ------------------------------------------------------------------ estados
class Estado(str, Enum):
    NUEVO = "nuevo"
    CALIFICADO = "calificado"
    COTIZADO = "cotizado"
    DEMO_AGENDADA = "demo_agendada"
    PROPUESTA_ENVIADA = "propuesta_enviada"
    GANADO = "ganado"
    PERDIDO = "perdido"


TRANSICIONES = {
    Estado.NUEVO: {Estado.CALIFICADO, Estado.PERDIDO},
    Estado.CALIFICADO: {Estado.COTIZADO, Estado.DEMO_AGENDADA, Estado.PERDIDO},
    Estado.COTIZADO: {Estado.DEMO_AGENDADA, Estado.PROPUESTA_ENVIADA, Estado.PERDIDO},
    Estado.DEMO_AGENDADA: {Estado.PROPUESTA_ENVIADA, Estado.PERDIDO},
    Estado.PROPUESTA_ENVIADA: {Estado.GANADO, Estado.PERDIDO},
    Estado.GANADO: set(),
    Estado.PERDIDO: {Estado.CALIFICADO},   # reapertura
}


@dataclass
class Lead:
    id: str
    canal: str                      # telegram | whatsapp | web | email
    nombre: str = ""
    empresa: str = ""
    servicio: str = ""              # id del catálogo
    cantidad: int = 1
    duracion_s: float = 0.0
    plazo_dias: int | None = None
    presupuesto_usd: float | None = None
    estado: Estado = Estado.NUEVO
    mensajes: int = 0
    extras: list[str] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)

    # -------------------------------------------------------------- datos
    def falta(self) -> list[str]:
        """Qué datos imprescindibles faltan para cotizar."""
        faltan = []
        if not self.servicio:
            faltan.append("servicio")
        if self.duracion_s <= 0 and self.presupuesto_usd is None:
            faltan.append("duracion")
        if self.plazo_dias is None:
            faltan.append("plazo")
        return faltan

    # -------------------------------------------------------------- score
    def score(self) -> int:
        """0-100. Sirve para decidir si se escala a humano o se automatiza."""
        p = 0
        if self.presupuesto_usd:
            if self.presupuesto_usd >= 800:
                p += 35
            elif self.presupuesto_usd >= 300:
                p += 25
            elif self.presupuesto_usd >= 120:
                p += 12
        if self.servicio:
            p += 10
        if self.plazo_dias is not None:
            p += 15 if self.plazo_dias <= 14 else 5
        if self.empresa:
            p += 10
        if self.mensajes >= 3:
            p += 10
        if self.mensajes >= 6:
            p += 5
        if self.estado in (Estado.DEMO_AGENDADA, Estado.PROPUESTA_ENVIADA):
            p += 15
        return min(p, 100)

    # ------------------------------------------------------------- cambio
    def mover(self, nuevo: Estado) -> None:
        if nuevo not in TRANSICIONES[self.estado]:
            raise ValueError(f"transición inválida {self.estado.value} → {nuevo.value}")
        self.notas.append(f"{self.estado.value} → {nuevo.value}")
        self.estado = nuevo


# ------------------------------------------------------------------ intención
_INTENCIONES = [
    ("humano", ["hablar con una persona", "humano", "agente real", "llamame", "llámame"]),
    ("precio", ["precio", "cuanto", "cuánto", "cuesta", "tarifa", "cotiza", "presupuesto"]),
    ("portafolio", ["portafolio", "ejemplo", "trabajos", "muestra", "catalogo", "catálogo"]),
    ("plazo", ["cuando", "cuándo", "plazo", "entrega", "urge", "para el"]),
    ("queja", ["no funciona", "reclamo", "molesto", "devolucion", "devolución", "mal servicio"]),
    ("cierre", ["lo quiero", "contratar", "adelante", "acepto", "firmemos", "pago"]),
    ("saludo", ["hola", "buenas", "buenos dias", "buenas tardes", "que tal", "qué tal"]),
]

_NUM = re.compile(r"\$\s?([\d\.,]+)|(\d[\d\.,]*)\s?(usd|dolares|dólares|k)\b", re.I)
_DIAS = re.compile(r"(\d+)\s*(d[ií]as?|semanas?)", re.I)
_SEG = re.compile(r"(\d+)\s*(seg|segundos?|s\b|min|minutos?)", re.I)


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def detectar_intencion(texto: str) -> list[str]:
    t = _norm(texto)
    halladas = [nombre for nombre, claves in _INTENCIONES if any(k in t for k in claves)]
    return halladas or ["general"]


def extraer_datos(texto: str, lead: Lead | None = None) -> Lead:
    """Rellena lo que se pueda del lead a partir del texto libre."""
    lead = lead or Lead(id="", canal="")
    t = _norm(texto)

    for m in _NUM.finditer(texto):
        bruto = m.group(1) or m.group(2)
        try:
            v = float(bruto.replace(".", "").replace(",", ".").rstrip("k"))
            if (bruto or "").lower().endswith("k") or (m.group(3) or "").lower() == "k":
                v *= 1000
            if v >= 40:                       # descarta números que no son dinero
                lead.presupuesto_usd = v
        except ValueError:
            pass
        break

    md = _DIAS.search(texto)
    if md:
        n = int(md.group(1))
        lead.plazo_dias = n * 7 if md.group(2).lower().startswith("semana") else n

    ms = _SEG.search(t)
    if ms:
        n = int(ms.group(1))
        unidad = ms.group(2)
        lead.duracion_s = float(n * 60 if unidad.startswith("min") else n)

    # servicio: se resuelve aparte con el catálogo (evita acoplar aquí el CSV)
    return lead


# ------------------------------------------------------------------ acción
@dataclass
class Accion:
    tipo: str            # pedir_dato | enviar_portafolio | cotizar | agendar_demo | escalar | cerrar | responder
    motivo: str
    dato: str = ""
    urgencia: int = 0    # 0 normal, 1 alto


def siguiente_accion(lead: Lead) -> Accion:
    """La única función que decide qué hacer. Reglas duras, sin LLM."""
    falta = lead.falta()

    if lead.estado == Estado.PERDIDO:
        return Accion("responder", "lead perdido: solo reactivar con motivo nuevo")

    if lead.estado == Estado.PROPUESTA_ENVIADA:
        return Accion("escalar", "propuesta enviada: seguimiento humano", urgencia=1)

    if lead.estado == Estado.DEMO_AGENDADA:
        return Accion("responder", "confirmar y preparar la demo (portafolio + 2 casos)")

    if lead.estado == Estado.GANADO:
        return Accion("cerrar", "ganado: disparar producción en la fábrica")

    if falta:
        return Accion("pedir_dato", f"faltan datos: {', '.join(falta)}", dato=falta[0])

    if lead.estado == Estado.NUEVO:
        # con datos completos y buen score, se va a demo; si no, se cotiza
        if lead.score() >= 60:
            return Accion("agendar_demo", f"score {lead.score()}: caliente", urgencia=1)
        return Accion("enviar_portafolio", f"score {lead.score()}: nutrir antes de cotizar")

    if lead.estado == Estado.CALIFICADO:
        if lead.score() >= 70:
            return Accion("agendar_demo", f"score {lead.score()}", urgencia=1)
        return Accion("cotizar", "datos completos: pasar rango de precio")

    if lead.estado == Estado.COTIZADO:
        if lead.score() >= 55:
            return Accion("agendar_demo", "tras cotizar, la demo es el mejor siguiente paso")
        return Accion("escalar", "cotizado y frío: revisión humana", urgencia=1)

    return Accion("responder", "sin regla específica: responder y registrar")


def aplicar_mensaje(lead: Lead, texto: str) -> tuple[Lead, list[str], Accion]:
    """Bucle principal: entra texto, sale lead actualizado + intenciones + acción."""
    lead.mensajes += 1
    intenciones = detectar_intencion(texto)
    lead = extraer_datos(texto, lead)

    if "queja" in intenciones:
        lead.notas.append("queja detectada")
        return lead, intenciones, Accion("escalar", "queja: siempre humano", urgencia=1)

    # avance de estado cuando ya hay datos
    if lead.estado == Estado.NUEVO and not lead.falta():
        try:
            lead.mover(Estado.CALIFICADO)
        except ValueError:
            pass

    return lead, intenciones, siguiente_accion(lead)
