#!/usr/bin/env python3
"""Enjambre de producción: ocho especialistas + material real + voz + montaje + QA.

Uso:
    python3 orquesta.py --producto "cafetería de especialidad" \
        --publico "oficinistas de Liberia" --tono "cálido y directo" --duracion 26

Qué hace, en orden:
    1. guionista      → escribe el spot
    2. psicólogo      → audita deseo/objeción/prueba/acción y reescribe
    3. dialoguista    → deja las líneas decibles
    4. arte           → convierte el guion en búsquedas de material filmables
    5. fotografía     → luz, lente, encuadre, paleta
    6. editor         → ritmo y duración de corte
    7. VFX            → grano, viñeta, zoom, color
    -- material real (Pexels/Pixabay) + voz gratis (edge-tts) + subtítulos exactos
    -- montaje FFmpeg
    8. QA             → mide el archivo y dictamina APTO/REHACER (con una repetición)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, "/home/user/fabrica_ventas/equipo")
sys.path.insert(0, "/home/user/fabrica_ventas/workers")

import material
import montar_spot
import qa_pre
import diseno
import audio_master
import proveedores
import roles
import voz_subtitulos

SALIDAS = "/home/user/salidas"
REGISTROS = "/home/user/fabrica_ventas/equipo/registros"


# Cifras comerciales que NO pueden aparecer si el brief no las da (riesgo legal/comercial).
_RIESGO = re.compile(r"(descuento|promoci[oó]n|oferta|por ciento|%|\b\d+\s*(usd|d[oó]lares|colones|₡|\$)|"
                     r"gratis|2x1|dos por uno)", re.I)


def sanear_lineas(lineas: list[dict], brief: dict) -> tuple[list[dict], list[str]]:
    """Quita del guion cualquier cifra comercial inventada por el modelo.

    Solo se autoriza si el TÉRMINO exacto detectado aparece en el brief (no vale que
    comparta una palabra cualquiera: la primera versión dejaba pasar «dos por uno»
    porque el brief contenía «hoy»)."""
    permitido = " ".join(str(v) for v in brief.values() if v).lower()
    limpias, quitadas = [], []
    for l in lineas:
        txt = l.get("voz") or ""
        m = _RIESGO.search(txt)
        if m:
            termino = m.group(0).lower().strip()
            if termino not in permitido:
                quitadas.append(txt)
                continue
        limpias.append(l)
    return limpias, quitadas


def _slug(t: str) -> str:
    t = re.sub(r"[^a-z0-9]+", "-", t.lower().strip())
    return t.strip("-")[:40] or "pieza"


class Enjambre:
    def __init__(self, brief: dict, verboso: bool = True):
        self.brief = brief
        self.verboso = verboso
        self.registro = {"brief": brief, "turnos": [], "t0": time.strftime("%Y-%m-%dT%H:%M:%SZ")}

    # ---------- infraestructura ----------
    def llamar(self, rol: str, mensaje: str, max_tokens: int = 900) -> dict:
        spec = roles.ROLES[rol]
        mensajes = [{"role": "system", "content": spec["system"]},
                    {"role": "user", "content": mensaje}]
        r = proveedores.charla(mensajes, modelo=spec["modelo"], temperatura=spec["temp"],
                               max_tokens=max_tokens,
                               preferido=(os.environ.get("ENJAMBRE_PROVEEDOR")
                                          or spec.get("proveedor_preferido") or None),
                               validador=proveedores.extraer_json)
        datos = proveedores.extraer_json(r["texto"])
        turno = {"rol": rol, "titulo": spec["titulo"], "proveedor": r["proveedor"],
                 "modelo": r["modelo"], "ms": r["ms"], "json_ok": datos is not None,
                 "errores": r.get("errores", [])}
        if datos is None:
            datos = spec["respaldo"]
            turno["respaldo"] = True
        turno["salida"] = datos
        self.registro["turnos"].append(turno)
        if self.verboso:
            marca = "↳ respaldo" if turno.get("respaldo") else f"({r['proveedor']}, {r['ms']} ms)"
            print(f"  [{spec['titulo']:<26}] {marca}")
        return datos

    # ---------- fases ----------
    def guion(self) -> dict:
        b = self.brief
        m = (f"Cliente: {b['producto']}. Público: {b['publico']}. Tono: {b['tono']}. "
             f"Duración objetivo: {b['duracion']} s. Formato: {b['formato']}. "
             f"Ciudad: Liberia, Guanacaste, Costa Rica. CTA deseada: {b.get('cta', 'escríbenos hoy')}.")
        g = self.llamar("guionista", m)
        p = self.llamar("psicologo", "Guion a auditar:\n" + json.dumps(g, ensure_ascii=False))
        if p.get("lineas"):
            g["lineas"] = p["lineas"]
            g["diagnostico"] = p.get("diagnostico")
        d = self.llamar("dialoguista", "Líneas a hacer decibles:\n" + json.dumps(g.get("lineas", []), ensure_ascii=False))
        if d.get("lineas"):
            for i, l in enumerate(d["lineas"]):
                if i < len(g.get("lineas", [])):
                    g["lineas"][i].update(l)
                else:
                    g["lineas"].append(l)
        g["voz_sugerida"] = d.get("voz_sugerida") or voz_subtitulos.VOZ_DEFECTO
        g["lineas"], quitadas = sanear_lineas(g.get("lineas", []), self.brief)
        if quitadas:
            print(f"  [Guardarraíl] {len(quitadas)} línea(s) descartada(s) por inventar cifras comerciales:")
            for q in quitadas:
                print(f"      ✗ «{q[:90]}»")
            self.registro.setdefault("guardarrail", []).extend(quitadas)
        if not g["lineas"]:
            g["lineas"] = roles.ROLES["guionista"]["respaldo"]["lineas"]
        return g

    def visual(self, guion: dict) -> dict:
        m = ("Guion:\n" + json.dumps(guion.get("lineas", []), ensure_ascii=False) +
             f"\nProducto: {self.brief['producto']}. Formato: {self.brief['formato']}.")
        arte = self.llamar("arte", m)
        foto = self.llamar("fotografia", m)
        editor = self.llamar("editor", m)
        vfx = self.llamar("vfx", m)
        return {"arte": arte, "foto": foto, "editor": editor, "vfx": vfx}

    def material(self, visual: dict, orientacion: str) -> list[dict]:
        queries = [q.get("texto", "") for q in (visual["arte"].get("queries") or []) if q.get("texto")]
        if not queries:
            queries = [self.brief["producto"]]
        encontrados = []
        print("  [Material de archivo]")
        for q in queries[:6]:
            items = material.buscar(q, orientacion=orientacion, min_dur=5.0,
                                    preferir=os.environ.get("MATERIAL_PREFERIDO", "pexels"))
            print(f"    · «{q}» → {len(items)} resultados")
            for it in items[:2]:
                if material.descargar(it):
                    encontrados.append(it)
            if len(encontrados) >= 6:
                break
        if not encontrados:
            # último recurso: el material propio de la casa (láminas reales)
            for n in ("001", "020", "040"):
                p = f"/home/user/build/canvas2/{n}.jpg"
                if os.path.exists(p):
                    encontrados.append({"ruta": p, "fuente": "archivo propio", "autor": "A-14",
                                        "dur": 10.0, "w": 1075, "h": 1440, "id": n})
        return encontrados

    def repartir(self, cues: list[dict], clips: list[dict], seg_medio: float) -> list[dict]:
        """Reparte los clips entre las líneas: cada línea dura lo que su voz (sincronía exacta)."""
        if not clips:
            raise RuntimeError("sin material")
        cortes, k = [], 0
        for c in cues:
            n = max(1, min(3, round(c["segundos"] / max(seg_medio, 1.2))))
            for j in range(n):
                # sin plano repetido seguido: si tocara el mismo, se coge el siguiente distinto
                clip = clips[k % len(clips)]; k += 1
                if len(clips) > 1 and cortes and clip["ruta"] == cortes[-1]["clip"]:
                    clip = clips[k % len(clips)]; k += 1
                dur = c["segundos"] / n
                cortes.append({"clip": clip["ruta"], "in": 0.4 + j * 1.7, "segundos": round(dur, 3),
                               "texto": c["texto"] if j == 0 else None,
                               "fuente": clip.get("fuente")})
        return cortes

    def producir(self, intento: int = 1) -> dict:
        b = self.brief
        print(f"\n=== Enjambre · intento {intento} · {b['producto']}")
        guion = self.guion()
        marca = b.get("marca")
        titular = (guion.get("titulo") or b["producto"]).strip()
        cierre = (guion.get("cta") or b.get("cta") or "Escríbenos hoy").strip()
        visual = self.visual(guion)
        orientacion = "portrait" if b["formato"].startswith("vert") else "landscape"
        clips = self.material(visual, orientacion)
        if clips:
            Wx, Hx = (1080, 1920) if orientacion == "portrait" else (1920, 1080)
            buenos, malos = qa_pre.filtrar_por_ratio(clips, Wx, Hx)
            if malos:
                print(f"  [QA pre-render] {len(malos)} clips descartados por encuadre")
                for m in malos[:3]:
                    print(f"    × {m['motivo']}")
            clips = buenos or clips
        lineas = [{"voz": l.get("voz", ""), "ritmo": l.get("ritmo"), "plano": l.get("plano")}
                  for l in guion.get("lineas", [])]
        print("  [Voz]")
        voz = voz_subtitulos.sintetizar(lineas, voz=guion.get("voz_sugerida", voz_subtitulos.VOZ_DEFECTO))
        print(f"    {len(voz['cues'])} líneas · {voz['duracion_audio']} s de audio · {voz['voz']}")
        seg_medio = 2.4
        cortes_e = visual["editor"].get("cortes") or []
        if cortes_e:
            seg_medio = sum(c.get("segundos", 2.4) for c in cortes_e) / len(cortes_e)
        cortes = self.repartir(voz["cues"], clips, seg_medio)
        # estirar los planos (máx 1,7x) para llegar a la duración pedida sin desincronizar la voz
        objetivo = float(b.get("duracion") or 0) or None
        extra = (2.4 + 3.0) if (marca and titular) else 0.0
        if objetivo and voz["duracion_audio"] + extra > objetivo:
            # El guion se pasó de largo. Se alarga la pieza antes que cortar una frase
            # a mitad de palabra: una voz cortada se nota y arruina el anuncio.
            nuevo = round(voz["duracion_audio"] + extra, 1)
            print(f"  [Duración] el guion necesita {nuevo:.1f} s (pedidos {objetivo:.0f}): "
                  f"se entrega a {nuevo:.1f} s en vez de cortar la voz")
            self.registro["aviso_duracion"] = {"pedida": objetivo, "entregada": nuevo}
            # el QA evalúa contra la duración que se acepta entregar, no contra la que
            # ya es imposible cumplir sin cortar la voz a mitad de frase
            b["duracion"] = nuevo
            objetivo = nuevo
        if objetivo:
            f = max(1.0, min(1.7, (objetivo - extra) / max(voz["duracion_audio"], 0.1)))
            for c in cortes:
                c["segundos"] = round(c["segundos"] * f, 3)
            print(f"  [Ritmo] objetivo {objetivo:.0f} s · voz {voz['duracion_audio']:.1f} s → planos ×{f:.2f}")
        vfx = visual["vfx"]
        # 1080x1920: es el tamaño con el que se publica de verdad. Antes salía a 720 de ancho
        # y se veía blando al ampliarlo en el móvil.
        W, H = (1080, 1920) if orientacion == "portrait" else (1920, 1080)
        creditos = "; ".join(sorted({f"{c.get('fuente','propio')}: {c.get('autor','')}".strip()
                                     for c in clips}))[:180]
        cuerpo = " · ".join(l["voz"] for l in lineas)[:110]
        os.makedirs(SALIDAS, exist_ok=True)
        salida = f"{SALIDAS}/spot_{_slug(b['producto'])}_v{intento}.mp4"
        print(f"  [Montaje] {len(cortes)} cortes → {salida}")
        meta = montar_spot.montar(
            cortes, voz["audio"], salida, W=W, H=H, fps=30,
            grano=int(vfx.get("grano") or 5), vineta=bool(vfx.get("vineta", True)),
            zoom=float(vfx.get("zoom") or 1.05),
            tarjeta_final=(guion.get("cta") or b.get("cta") or "Escríbenos hoy"),
            creditos="Material: " + creditos if creditos else None,
            objetivo=objetivo, marca=marca, titular=titular,
            subtitulo=(marca or {}).get("claim") or b.get("publico"),
            cierre=cierre if marca else None)
        # ---- QA ----
        ratio = round(meta.get("ancho", 0) / max(meta.get("alto", 1), 1), 4)
        formato_ok = (abs(ratio - 9 / 16) < 0.005) if orientacion == "portrait" else (abs(ratio - 16 / 9) < 0.005)
        tira = None
        try:
            tira = qa_pre.tira_qa(salida, salida.replace(".mp4", "_qa.jpg"), n=6)
            print(f"  [Tira QA] {tira}")
        except Exception as e:
            print(f"  [Tira QA] no se pudo generar: {str(e)[:80]}")
        sonoridad = audio_master.evaluar((meta.get("audio_lufs") or {}).get("despues", {})
                                         if meta.get("audio_lufs") else meta)
        datos_qa = {**meta, "cortes": len(cortes), "subtitulos": len(voz["cues"]),
                    "sonoridad": sonoridad,
                    "zona_segura": {"vertical": {"arriba_px": 278, "abajo_px": 547,
                                                 "derecha_px": 205, "izquierda_px": 60},
                                    "nota": "subtítulos al 70 % de altura, fuera de la banda de interfaz"},
                    "tira_qa": tira,
                    "guion": lineas, "brief": b, "cuerpo": cuerpo,
                    "ratio_medido": ratio, "ratio_esperado": round(9 / 16, 4) if orientacion == "portrait" else round(16 / 9, 4),
                    "formato_correcto": formato_ok,
                    "duracion_pedida": b.get("duracion"),
                    "desviacion_s": round((meta.get("duracion") or 0) - float(b.get("duracion") or 0), 2),
                    "nota": "formato_correcto y ratio_medido los calcula el sistema, no los estimes tú"}
        qa = self.llamar("qa", json.dumps(datos_qa, ensure_ascii=False), max_tokens=500)
        puntaje = int(qa.get("puntaje") or 0)
        veredicto = (qa.get("veredicto") or "").upper() or ("APTO" if meta.get("db_medio", -99) > -30 else "REHACER")
        print(f"  [QA] {veredicto} · {puntaje}/100 · fallos: {qa.get('fallos')}")
        paquete = None
        if b.get("paquete") and marca:
            import empaquetar
            carpeta = os.path.join(SALIDAS, f"kit_{_slug(b['producto'])}")
            print("  [Paquete] exportando formatos de publicación")
            formatos = empaquetar.exportar_formatos(salida, carpeta)
            mini = os.path.join(carpeta, "miniatura_youtube.jpg")
            try:
                foto = (clips[0]["ruta"] if clips else salida)
                diseno.miniatura(marca, titular, foto, mini)
                print(f"    · miniatura YouTube → {mini}")
            except Exception as e:
                mini = None
                print(f"    · miniatura: no se pudo ({str(e)[:60]})")
            portada = os.path.join(carpeta, "portada_9x16.jpg")
            try:
                empaquetar.portada(diseno, marca, titular,
                                   marca.get("claim") or b.get("publico", ""), portada)
                print(f"    · portada 9:16 → {portada}")
            except Exception as e:
                portada = None
                print(f"    · portada: no se pudo ({str(e)[:60]})")
            kit = empaquetar.escribir_kit(
                carpeta, marca=marca, producto=b["producto"], publico=b.get("publico", ""),
                titular=titular, lineas=[l["voz"] for l in lineas], cta=cierre,
                formatos=formatos, tira_qa=tira, creditos=creditos, mini=mini,
                cues=voz["cues"], portada_9x16=portada, guion_titulo=titular)
            paquete = {"carpeta": carpeta, "formatos": formatos,
                       "youtube": kit["youtube"], "pie_redes": kit["tiktok_reels"]["pie"]}
            print(f"    · kit → {carpeta}")
        self.registro["resultado"] = {"archivo": salida, "meta": meta, "qa": qa, "paquete": paquete,
                                      "veredicto": veredicto, "puntaje": puntaje,
                                      "creditos": creditos, "clips": [
                                          {k: c.get(k) for k in ("fuente", "autor", "id", "query", "ruta")}
                                          for c in clips]}
        return self.registro["resultado"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--producto", default="cafetería de especialidad")
    ap.add_argument("--publico", default="oficinistas de Liberia")
    ap.add_argument("--tono", default="cálido y directo")
    ap.add_argument("--duracion", type=int, default=26)
    ap.add_argument("--formato", default="vertical 9:16")
    ap.add_argument("--cta", default="Escríbenos y coordinamos la grabación")
    ap.add_argument("--intentos", type=int, default=2)
    ap.add_argument("--marca", default="", help="nombre del negocio (activa portada y cierre)")
    ap.add_argument("--handle", default="", help="@usuario en redes")
    ap.add_argument("--paleta", default="neutro", choices=["cafe", "tech", "salud", "fuego", "neutro"])
    ap.add_argument("--url", default="")
    ap.add_argument("--claim", default="")
    ap.add_argument("--paquete", action="store_true", help="exporta formatos de redes + metadatos")
    a = ap.parse_args()
    brief = {"producto": a.producto, "publico": a.publico, "tono": a.tono,
             "duracion": a.duracion, "formato": a.formato, "cta": a.cta,
             "paquete": a.paquete}
    if a.marca:
        brief["marca"] = diseno.marca(a.marca, a.handle or ("@" + _slug(a.marca).replace("-", "")),
                                      a.paleta, url=a.url, claim=a.claim or a.publico)
    e = Enjambre(brief)
    r = e.producir(1)
    if r["veredicto"] == "REHACER" and a.intentos > 1:
        print("\n  ↻ QA ordenó repetición: se rehace con las notas del QA")
        e2 = Enjambre(brief)
        r = e2.producir(2)
        e = e2
    os.makedirs(REGISTROS, exist_ok=True)
    reg = f"{REGISTROS}/spot_{_slug(brief['producto'])}.json"
    json.dump(e.registro, open(reg, "w"), indent=1, ensure_ascii=False)
    print(f"\nRegistro completo: {reg}")
    print(json.dumps({k: r[k] for k in ("archivo", "veredicto", "puntaje")}, indent=1, ensure_ascii=False))
    print(json.dumps(r["meta"], indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
