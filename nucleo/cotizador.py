"""Cotizador determinista.

Regla de negocio: el bot NUNCA cierra un precio, siempre da un RANGO y ofrece
una llamada. Esto evita negociar contra el bot y deja el cierre en manos humanas.

El cálculo es puro (sin red, sin LLM) para que sea auditable y repetible.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .catalogo import Servicio

# --- extras: (nombre, multiplicador sobre el subtotal, días que suma)
EXTRAS = {
    "subtitulos": (0.05, 1),
    "locucion_ia": (0.08, 1),
    "locucion_humana": (0.18, 2),
    "musica_licenciada": (0.06, 0),
    "versiones_verticales": (0.12, 1),
    "drone": (0.15, 2),
    "actor_o_modelo": (0.25, 3),
    "retoque_avanzado": (0.10, 2),
}

# --- recargos por plazo (sobre el subtotal)
RECARGO_PLAZO = [(3, 0.60), (5, 0.40), (7, 0.25), (10, 0.10)]

# --- descuentos por volumen
DESCUENTO_VOLUMEN = [(6, 0.15), (3, 0.10), (2, 0.05)]

MARGEN_RANGO = 0.12  # ±12 % alrededor del centro


@dataclass
class Cotizacion:
    servicio: Servicio
    cantidad: int
    duracion_s: float
    extras: list[str]
    plazo_dias: int | None
    subtotal: float = 0.0
    recargos: dict = field(default_factory=dict)
    descuentos: dict = field(default_factory=dict)
    total_usd: float = 0.0
    rango_usd: tuple[float, float] = (0.0, 0.0)
    dias_estimados: int = 0
    supuestos: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    def desglose(self) -> str:
        lineas = [f"{self.cantidad} × {self.servicio.nombre}: {self.subtotal:,.0f} USD"]
        for k, v in self.recargos.items():
            lineas.append(f"  + {k}: +{v:,.0f} USD")
        for k, v in self.descuentos.items():
            lineas.append(f"  − {k}: −{v:,.0f} USD")
        lineas.append(f"TOTAL estimado: {self.total_usd:,.0f} USD "
                      f"(rango {self.rango_usd[0]:,.0f}–{self.rango_usd[1]:,.0f})")
        lineas.append(f"Entrega estimada: {self.dias_estimados} días")
        return "\n".join(lineas)


def _recargo_plazo(plazo: int | None) -> tuple[float, str]:
    if plazo is None:
        return 0.0, ""
    for limite, factor in RECARGO_PLAZO:
        if plazo < limite:
            return factor, f"urgencia {plazo}d"
    return 0.0, ""


def _descuento_volumen(cantidad: int) -> tuple[float, str]:
    for minimo, factor in DESCUENTO_VOLUMEN:
        if cantidad >= minimo:
            return factor, f"volumen {cantidad} piezas"
    return 0.0, ""


def cotizar(
    servicio: Servicio,
    cantidad: int = 1,
    duracion_s: float = 0.0,
    extras: list[str] | None = None,
    plazo_dias: int | None = None,
) -> Cotizacion:
    cantidad = max(1, int(cantidad))
    extras = [e for e in (extras or []) if e]
    desconocidos = [e for e in extras if e not in EXTRAS]

    subtotal = servicio.precio_lineal(duracion_s) * cantidad
    c = Cotizacion(servicio=servicio, cantidad=cantidad, duracion_s=duracion_s,
                   extras=extras, plazo_dias=plazo_dias, subtotal=round(subtotal, 2))

    for e in extras:
        if e in EXTRAS:
            factor, dias = EXTRAS[e]
            c.recargos[e] = round(subtotal * factor, 2)
            c.dias_estimados += dias

    factor_plazo, motivo = _recargo_plazo(plazo_dias)
    if factor_plazo:
        c.recargos[motivo] = round(subtotal * factor_plazo, 2)

    factor_vol, motivo_vol = _descuento_volumen(cantidad)
    base_descuento = subtotal + sum(c.recargos.values())
    if factor_vol:
        c.descuentos[motivo_vol] = round(base_descuento * factor_vol, 2)

    c.total_usd = round(base_descuento - sum(c.descuentos.values()), 2)
    c.rango_usd = (round(c.total_usd * (1 - MARGEN_RANGO), 0),
                   round(c.total_usd * (1 + MARGEN_RANGO), 0))
    c.dias_estimados += servicio.dias_entrega

    # supuestos y avisos: lo que el humano debe confirmar
    if duracion_s <= 0 and servicio.por_segundo_usd > 0:
        c.supuestos.append("duración no indicada: se cotizó solo la base")
    if servicio.unidad == "mes":
        c.supuestos.append("precio mensual, sin permanencia")
    if desconocidos:
        c.avisos.append(f"extras no reconocidos: {', '.join(desconocidos)}")
    if c.total_usd < 150:
        c.avisos.append("ticket bajo: valorar si compensa producción")
    if plazo_dias is not None and plazo_dias < servicio.dias_entrega:
        c.avisos.append(
            f"plazo pedido ({plazo_dias}d) es menor que el de producción "
            f"({servicio.dias_entrega}d): requiere aprobación de producción"
        )
    return c
