"""Catálogo de servicios: lectura del CSV y búsqueda tolerante.

Es deliberadamente tonto y sin dependencias: el catálogo es la única fuente
de precios, y debe poder editarse desde Google Sheets exportando el CSV.
"""
from __future__ import annotations

import csv
import os
import unicodedata
from dataclasses import dataclass
from typing import Iterable

AQUI = os.path.dirname(os.path.abspath(__file__))
RUTA_CATALOGO = os.environ.get(
    "CATALOGO_CSV", os.path.join(os.path.dirname(AQUI), "catalogo.csv")
)


def _normaliza(t: str) -> str:
    """minúsculas, sin acentos, guiones y guiones bajos como espacios."""
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    for ch in ("-", "_", "/"):
        t = t.replace(ch, " ")
    return " ".join(t.split())


@dataclass(frozen=True)
class Servicio:
    id: str
    nombre: str
    unidad: str
    base_usd: float
    por_segundo_usd: float
    dias_entrega: int
    incluye: str

    def precio_lineal(self, duracion_s: float) -> float:
        return self.base_usd + self.por_segundo_usd * max(duracion_s, 0)


def cargar(ruta: str | None = None) -> list[Servicio]:
    ruta = ruta or RUTA_CATALOGO
    with open(ruta, newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    return [
        Servicio(
            id=f["id"],
            nombre=f["servicio"],
            unidad=f["unidad"],
            base_usd=float(f["precio_base_usd"]),
            por_segundo_usd=float(f["precio_por_segundo_usd"]),
            dias_entrega=int(f["dias_entrega"]),
            incluye=f["incluye"],
        )
        for f in filas
    ]


def buscar(texto: str, servicios: Iterable[Servicio] | None = None) -> Servicio | None:
    """Busca por id, nombre o palabra suelta ('reel', 'podcast', 'lip')."""
    servicios = list(servicios or cargar())
    q = _normaliza(texto)
    if not q:
        return None
    for s in servicios:                       # 1. id o nombre exactos
        if q in (_normaliza(s.id), _normaliza(s.nombre)):
            return s
    for s in servicios:                       # 2. el nombre contiene la consulta
        if q in _normaliza(s.nombre) or q in _normaliza(s.id):
            return s
    for s in servicios:                       # 3. alguna palabra del nombre
        if any(palabra in q for palabra in _normaliza(s.nombre).split()):
            return s
    return None


def todos() -> list[Servicio]:
    return cargar()
