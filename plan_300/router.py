#!/usr/bin/env python3
"""
router.py — Enrutador de trabajos con presupuestos y degradación.
Regla: ningún trabajo depende de una sola plataforma. Cada recurso tiene
cupo diario y un respaldo. Si el cupo se agota, baja de nivel; nunca falla en seco.

Uso:
    python3 router.py --list
    python3 router.py --job lipsync --n 8
    python3 router.py --job chat --n 400
    python3 router.py --usage          # cupos y consumo del estado local
    python3 router.py --consume chat 120
"""
import json, os, argparse, datetime as dt

STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "consumo.json")

# ---------------------------------------------------------------- catálogo
# cupo = unidades/día; unit = unidad de cuenta; coste = unidades por trabajo
PLATAFORMAS = {
    "gh_actions": dict(nombre="GitHub Actions (repo público)", cupo=10**9, unit="jobs",
                       detalle="4 vCPU/16 GB/90 GB · 20 concurrentes · 6 h/job · gratis e ilimitado"),
    "kaggle_gpu": dict(nombre="Kaggle GPU T4 x2", cupo=30*3600, unit="seg GPU",
                       detalle="30 h/semana · 12 h/sesión · 2 sesiones batch"),
    "kaggle_cpu": dict(nombre="Kaggle CPU", cupo=12*3600*3, unit="seg CPU",
                       detalle="4 núcleos/30 GB · 12 h/sesión · sin cuota semanal"),
    "cf_ai":      dict(nombre="Cloudflare Workers AI", cupo=10000, unit="neuronas",
                       detalle="10 000 neuronas/día · 300 req/min texto"),
    "nim":        dict(nombre="NVIDIA NIM", cupo=40*60*8, unit="req",
                       detalle="~40 rpm · SIN tope diario publicado · solo prototipado"),
    "openrouter": dict(nombre="OpenRouter :free", cupo=50, unit="req",
                       detalle="20 rpm · 50/día (1 000 si compras 10 $)"),
    "groq":       dict(nombre="Groq", cupo=100, unit="req",
                       detalle="desde 14-dic-2026: 10 rpm / 100 rpd por modelo"),
    "supabase":   dict(nombre="Supabase", cupo=500*1024*1024, unit="bytes",
                       detalle="500 MB DB + 1 GB storage + 500k edge invocations"),
    "oracle":     dict(nombre="Oracle A1", cupo=24*3600, unit="seg",
                       detalle="2 OCPU/12 GB ARM · recuperan si <20 % de uso 7 días"),
    "telegram":   dict(nombre="Telegram Bot API", cupo=10**9, unit="mensajes",
                       detalle="0 $ · ~30 msg/s"),
}

# ---------------------------------------------------------------- trabajos
# cadena ordenada: (plataforma, coste por unidad de trabajo)
TRABAJOS = {
    "render_cpu":  [("gh_actions", 1), ("kaggle_cpu", 240)],
    "ensamblado":  [("kaggle_cpu", 900), ("gh_actions", 1)],
    "lipsync":     [("kaggle_gpu", 180), ("kaggle_gpu", 420)],   # 1.5 rápido / 1.6 lento
    "imagen":      [("cf_ai", 43), ("nim", 1), ("openrouter", 1)],
    "stt":         [("cf_ai", 41), ("groq", 1)],
    "tts":         [("cf_ai", 19), ("groq", 1)],
    "chat":        [("cf_ai", 26), ("nim", 1), ("openrouter", 1)],
    "razonar":     [("nim", 1), ("openrouter", 1), ("cf_ai", 88)],
    "vehiculo":    [("telegram", 1)],
    "estado":      [("supabase", 4096)],
    "daemon":      [("oracle", 1)],
}


def _today():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def cargar():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE))
        except Exception:
            pass
    return {"fecha": _today(), "uso": {}}


def guardar(est):
    if est.get("fecha") != _today():
        est = {"fecha": _today(), "uso": {}}
    json.dump(est, open(STATE, "w"), indent=2, ensure_ascii=False)


def disponible(est, plat):
    cap = PLATAFORMAS[plat]["cupo"]
    return cap - est["uso"].get(plat, 0)


def plan(job, n=1):
    if job not in TRABAJOS:
        raise SystemExit(f"trabajo desconocido: {job}. Opciones: {', '.join(TRABAJOS)}")
    est = cargar()
    pendiente = n
    reparto = []
    for plat, coste in TRABAJOS[job]:
        if pendiente <= 0:
            break
        cabe = int(disponible(est, plat) // max(coste, 1))
        asignar = min(pendiente, cabe)
        if asignar > 0:
            reparto.append((plat, asignar, asignar * coste))
            pendiente -= asignar
    return est, reparto, pendiente


def cmd_plan(job, n):
    est, reparto, pendiente = plan(job, n)
    print(f"\n■ Trabajo «{job}» × {n}   ({_today()} UTC)\n")
    for plat, k, gasto in reparto:
        p = PLATAFORMAS[plat]
        antes = est["uso"].get(plat, 0)
        pct = 100 * (antes + gasto) / p["cupo"] if p["cupo"] else 0
        print(f"  → {k:>4} en {p['nombre']:<30} +{gasto:>9} {p['unit']:<10} "
              f"(quedaría al {pct:5.1f} % del cupo)")
        print(f"      {p['detalle']}")
    if pendiente:
        print(f"\n  ⚠ {pendiente} unidad(es) SIN hueco hoy. Opciones: esperar al reset "
              f"00:00 UTC, trocear el lote, o activar una plataforma nueva.")
    else:
        print("\n  ✓ Todo cabe en los cupos de hoy.")
    # aviso de guardia de GPU para batching
    if job == "lipsync" and n > 1:
        ahorro = n - 1
        print(f"  ℹ Batching: {n} clips en UNA sesión ahorra ~{ahorro*30} s de arranque "
              f"(carga de pesos) frente a {n} sesiones.")
    print()


def cmd_consume(job, n):
    est, reparto, pendiente = plan(job, n)
    for plat, k, gasto in reparto:
        est["uso"][plat] = est["uso"].get(plat, 0) + gasto
    guardar(est)
    print(f"consumido: {job} × {n}  (pendiente sin hueco: {pendiente})")


def cmd_usage():
    est = cargar()
    print(f"\nConsumo {est['fecha']} UTC\n")
    for plat, p in PLATAFORMAS.items():
        u = est["uso"].get(plat, 0)
        pct = 100 * u / p["cupo"] if p["cupo"] else 0
        barra = "█" * int(pct / 5) + "·" * (20 - int(pct / 5))
        print(f"  {p['nombre']:<30} {barra} {pct:5.1f} %  ({u}/{p['cupo']} {p['unit']})")
    print()


def cmd_list():
    print("\nTrabajos y su cadena de recursos:\n")
    for j, cadena in TRABAJOS.items():
        ruta = " → ".join(PLATAFORMAS[p]["nombre"] for p, _ in cadena)
        print(f"  {j:<12} {ruta}")
    print()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Enrutador 300 %")
    ap.add_argument("--job"); ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--consume", nargs=2, metavar=("JOB", "N"))
    ap.add_argument("--usage", action="store_true"); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list: cmd_list()
    elif a.usage: cmd_usage()
    elif a.consume: cmd_consume(a.consume[0], int(a.consume[1]))
    elif a.job: cmd_plan(a.job, a.n)
    else: ap.print_help()
