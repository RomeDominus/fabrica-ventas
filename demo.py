#!/usr/bin/env python3
"""Demo de la fábrica de ventas: simula una conversación real por los 4 canales.

    python3 demo.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from canales import adaptadores  # noqa: E402

AZUL, VERDE, GRIS, AMAR, FIN = "\033[94m", "\033[92m", "\033[90m", "\033[93m", "\033[0m"


def muestra(titulo: str, entrante: str, salida: dict) -> None:
    meta = salida.get("meta", {})
    print(f"\n{AZUL}┌ {titulo}{FIN}")
    print(f"{GRIS}│ cliente:{FIN} {entrante}")
    print(f"{VERDE}│ bot:{FIN}     {salida['texto']}")
    extra = {k: meta.get(k) for k in ("estado", "score", "accion", "intenciones")}
    print(f"{AMAR}│ meta:{FIN}    {json.dumps(extra, ensure_ascii=False)}")
    if meta.get("cotizacion"):
        c = meta["cotizacion"]
        print(f"{AMAR}│ cotiza:{FIN}  total {c['total']:,.0f} USD · rango "
              f"{c['rango'][0]:,.0f}–{c['rango'][1]:,.0f} · {c['dias']} días")
        for s in c["supuestos"]:
            print(f"{GRIS}│           supuesto: {s}{FIN}")
        for a in c["avisos"]:
            print(f"{AMAR}│           aviso: {a}{FIN}")
    print(f"{AZUL}└{'─' * 60}{FIN}")


def main() -> None:
    print("=" * 62)
    print(" FÁBRICA DE VENTAS · demo de las 4 puertas (sin red, sin claves)")
    print("=" * 62)

    # ---------------- 1. Telegram: conversación completa
    def tg(texto, chat=101, nombre="Ana"):
        return adaptadores.telegram(
            {"message": {"chat": {"id": chat, "first_name": nombre}, "text": texto}}
        )

    muestra("TELEGRAM · 1/3 saludo", "hola, buenas", tg("hola, buenas"))
    muestra("TELEGRAM · 2/3 concreta",
            "quiero un reel de 30 segundos para 10 dias",
            tg("quiero un reel de 30 segundos para 10 dias"))
    muestra("TELEGRAM · 3/3 presupuesto",
            "tengo 400 dolares, cuanto cuesta?",
            tg("tengo 400 dolares, cuanto cuesta?"))

    # ---------------- 2. WhatsApp
    muestra("WHATSAPP · una sola pregunta",
            "precio de un spot de 30 segundos",
            adaptadores.whatsapp({"entry": [{"changes": [{"value": {
                "messages": [{"from": "50255123456",
                              "text": {"body": "precio de un spot de 30 segundos"}}],
                "contacts": [{"profile": {"name": "Luis"}}]}}]}]}))

    # ---------------- 3. Web (landing en Vercel)
    muestra("WEB · formulario de la landing",
            "necesito podcast de 40 minutos, corporativo",
            adaptadores.web({"email": "carla@acme.com", "nombre": "Carla",
                             "empresa": "ACME", "mensaje": "necesito podcast de 40 minutos",
                             "plazo_dias": 5, "presupuesto_usd": 300}))

    # ---------------- 4. Email (Gmail)
    muestra("EMAIL · consulta entrante",
            "consulta video institucional, para dentro de 3 semanas",
            adaptadores.email({"from": "gerencia@ejemplo.com",
                               "subject": "consulta video institucional",
                               "body": "para dentro de 3 semanas"}))

    # ---------------- 5. Caso de escalado
    muestra("TELEGRAM · queja (siempre a humano)",
            "esto no funciona, estoy molesto",
            tg("esto no funciona, estoy molesto", chat=202, nombre="Molesto"))

    # ---------------- resumen del estado interno
    print(f"\n{VERDE}Estado de los leads en memoria{FIN}")
    for k, lead in adaptadores.SESIONES.items():
        print(f"  {k:<22} {lead.estado.value:<16} score {lead.score():>3}  "
              f"servicio={lead.servicio or '—'}")


if __name__ == "__main__":
    main()
