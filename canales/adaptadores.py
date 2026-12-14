"""Las 4 puertas de entrada, reducidas a lo mínimo: normalizar → Lead → responder.

Cada adaptador recibe un payload crudo del canal y devuelve un mensaje de salida
listo para enviar. El envío real se delega a `nucleo/router_llm` (texto) y a la
API del canal (Telegram / WhatsApp Cloud / Gmail / Supabase Edge).
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from nucleo import catalogo, cotizador, flujo
from nucleo.flujo import Accion, Estado, Lead


@dataclass
class Entrada:
    canal: str
    usuario_id: str
    texto: str
    nombre: str = ""


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


# ------------------------------------------------------------------ sesiones
# En producción esto vive en Supabase; aquí basta un dict para probar el flujo.
SESIONES: dict[str, Lead] = {}


def _lead(entrada: Entrada) -> Lead:
    clave = f"{entrada.canal}:{entrada.usuario_id}"
    lead = SESIONES.get(clave)
    if lead is None:
        lead = Lead(id=clave, canal=entrada.canal, nombre=entrada.nombre)
        SESIONES[clave] = lead
    return lead


# ------------------------------------------------------------------ redacción
PLANTILLAS = {
    "pedir_dato": {
        "servicio": "¿Qué tipo de pieza necesitas? Tenemos spot, video institucional, "
                    "reel vertical, lip-sync, podcast, foto de producto y stop-motion.",
        "duracion": "¿De cuántos segundos o minutos hablamos? Con eso te doy un número real.",
        "plazo": "¿Para cuándo la necesitas? Cambia el precio si es urgente.",
    },
    "enviar_portafolio": "Te paso el portafolio y dos casos parecidos al tuyo. "
                         "¿Prefieres verlo en PDF o en enlace?",
    "agendar_demo": "Te propongo dos huecos para una llamada de 15 minutos y lo cerramos en ella.",
    "escalar": "Te paso con una persona del equipo ahora mismo.",
    "cerrar": "¡Perfecto! Te envío el contrato y arrancamos producción.",
}


def componer_texto(accion: Accion, lead: Lead, cot: cotizador.Cotizacion | None = None) -> str:
    if accion.tipo == "cotizar" and cot is not None:
        return ("Te adelanto un rango para que no pierdas tiempo:\n\n"
                f"{cot.desglose()}\n\n"
                "El número exacto lo cierra una persona en la llamada, "
                "porque depende de rodaje y versiones.")
    if accion.tipo == "pedir_dato":
        base = PLANTILLAS["pedir_dato"].get(accion.dato, PLANTILLAS["pedir_dato"]["plazo"])
        if cot is not None and cot.total_usd > 0:
            base += (f"\n\nComo referencia, esa pieza arranca en "
                     f"{cot.rango_usd[0]:,.0f} USD.")
        return base
    return PLANTILLAS.get(accion.tipo, "Cuéntame un poco más y te oriento.")


# ------------------------------------------------------------------ núcleo
UMBRAL_PRESUPUESTO = 0.70   # por debajo del 70 % del precio, hay que recortar


def _ajustar_alcance(lead: Lead, cot: cotizador.Cotizacion):
    """Propone una versión reducida cuando el presupuesto no llega."""
    s = catalogo.buscar(lead.servicio)
    if not s:
        return None
    recorte = cotizador.cotizar(
        s,
        cantidad=max(1, lead.cantidad // 2) if lead.cantidad > 1 else 1,
        duracion_s=round(lead.duracion_s * 0.5) if lead.duracion_s else 0,
        extras=[e for e in lead.extras if e in ("subtitulos",)],
        plazo_dias=lead.plazo_dias,
    )
    return recorte


def procesar(entrada: Entrada) -> dict:
    """Devuelve el plan completo: acción, texto, cotización y estado nuevo."""
    lead = _lead(entrada)

    # 1. ¿el texto nombra un servicio del catálogo?
    for palabra in _norm(entrada.texto).split():
        if len(palabra) < 4:
            continue
        s = catalogo.buscar(palabra)
        if s:
            lead.servicio = s.id
            break

    # 2. máquina de estados
    lead, intenciones, accion = flujo.aplicar_mensaje(lead, entrada.texto)

    # 3. cotización: de referencia siempre que haya servicio; formal si toca
    cot = None
    serv = catalogo.buscar(lead.servicio) if lead.servicio else None
    if serv is not None and (lead.duracion_s > 0 or lead.presupuesto_usd is not None):
        ref = cotizador.cotizar(serv, cantidad=lead.cantidad, duracion_s=lead.duracion_s,
                                extras=lead.extras, plazo_dias=lead.plazo_dias)
        cot = ref                                  # cotización de referencia
        if accion.tipo == "cotizar" and lead.estado == Estado.CALIFICADO:
            lead.mover(Estado.COTIZADO)
    if cot is None and accion.tipo == "pedir_dato" and serv is not None and lead.duracion_s > 0:
        cot = cotizador.cotizar(serv, cantidad=lead.cantidad, duracion_s=lead.duracion_s,
                                extras=lead.extras, plazo_dias=lead.plazo_dias)

    # 4. presupuesto insuficiente → ajustar alcance en vez de perder el lead
    ajustada = None
    if lead.presupuesto_usd and cot is not None and \
            lead.presupuesto_usd < cot.total_usd * UMBRAL_PRESUPUESTO:
        ajustada = _ajustar_alcance(lead, cot)
        if ajustada is not None:
            accion = Accion("ajustar_alcance",
                            f"presupuesto {lead.presupuesto_usd:.0f} < "
                            f"{cot.total_usd * UMBRAL_PRESUPUESTO:.0f}")

    texto = componer_texto(accion, lead, cot)
    if accion.tipo == "ajustar_alcance" and ajustada is not None:
        texto = (f"Con {lead.presupuesto_usd:,.0f} USD no llegamos a esa versión, "
                 f"pero sí a esta, que es la misma idea con menos metraje:\n\n"
                 f"{ajustada.desglose()}\n\n"
                 "Si te encaja, la cerramos en una llamada corta.")

    return {
        "lead_id": lead.id,
        "estado": lead.estado.value,
        "score": lead.score(),
        "intenciones": intenciones,
        "accion": accion.tipo,
        "motivo": accion.motivo,
        "texto": texto,
        "cotizacion": None if cot is None else {
            "total": cot.total_usd,
            "rango": cot.rango_usd,
            "dias": cot.dias_estimados,
            "supuestos": cot.supuestos,
            "avisos": cot.avisos,
        },
        "cotizacion_ajustada": None if ajustada is None else {
            "total": ajustada.total_usd, "rango": ajustada.rango_usd,
            "dias": ajustada.dias_estimados,
        },
        "siguiente_dato": accion.dato,
    }


# ------------------------------------------------------------------ canales
def telegram(payload: dict) -> dict:
    msg = (payload.get("message") or payload.get("edited_message") or {})
    chat = msg.get("chat", {})
    entrada = Entrada(
        canal="telegram",
        usuario_id=str(chat.get("id", "")),
        texto=msg.get("text") or msg.get("caption") or "",
        nombre=" ".join(filter(None, [chat.get("first_name"), chat.get("last_name")])),
    )
    salida = procesar(entrada)
    return {
        "chat_id": chat.get("id"),
        "metodo": "sendMessage",
        "texto": salida["texto"],
        "meta": salida,
    }


def whatsapp(payload: dict) -> dict:
    """Payload de WhatsApp Cloud API (entry[0].changes[0].value.messages[0])."""
    try:
        valor = payload["entry"][0]["changes"][0]["value"]
        m = valor["messages"][0]
        de = m["from"]
        texto = (m.get("text") or {}).get("body", "")
        nombre = (valor.get("contacts") or [{}])[0].get("profile", {}).get("name", "")
    except (KeyError, IndexError, TypeError):
        return {"error": "payload_no_reconocido"}
    salida = procesar(Entrada(canal="whatsapp", usuario_id=de, texto=texto, nombre=nombre))
    return {
        "to": de,
        "metodo": "POST /messages",
        "texto": salida["texto"],
        "meta": salida,
        # contador: 1 000 mensajes de servicio gratis al mes y luego se paga
        "consumo_servicio": 1,
    }


def web(payload: dict) -> dict:
    """Formulario de la landing (Vercel) → Supabase Edge Function."""
    entrada = Entrada(
        canal="web",
        usuario_id=payload.get("email", "anon"),
        texto=" ".join(filter(None, [payload.get("mensaje", ""),
                                     payload.get("servicio", ""),
                                     (f"para {payload['plazo_dias']} dias"
                                      if payload.get("plazo_dias") else "")])),
        nombre=payload.get("nombre", ""),
    )
    salida = procesar(entrada)
    lead = SESIONES[entrada.canal + ":" + entrada.usuario_id]
    lead.empresa = payload.get("empresa", "") or lead.empresa
    if payload.get("presupuesto_usd"):
        try:
            lead.presupuesto_usd = float(payload["presupuesto_usd"])
        except (TypeError, ValueError):
            pass
    return {"texto": salida["texto"], "respuesta": salida["texto"],
            "meta": salida, "email": payload.get("email")}


def email(payload: dict) -> dict:
    entrada = Entrada(
        canal="email",
        usuario_id=payload.get("from", "anon"),
        texto=" ".join(filter(None, [payload.get("subject", ""), payload.get("body", "")])),
        nombre=payload.get("nombre", ""),
    )
    salida = procesar(entrada)
    return {"to": payload.get("from"), "asunto": "Re: " + payload.get("subject", ""),
            "texto": salida["texto"], "meta": salida}
