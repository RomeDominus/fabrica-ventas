#!/usr/bin/env python3
"""Constructor del checkpoint v2 · el motor y sus clientes, restaurables.

Por qué existe: el v1 guardó el taller de fresas (checkpoint_v1/). Después del 18-dic el
sistema cambió de forma —dejó de ser white label y pasó a ser motor + carpeta por cliente—,
así que el estado restaurable también cambió. Este script arma esa foto y además comprueba
que la versión pública no arrastra ni un id de Drive.

Qué hace, en orden:
  1. copia el motor, los clientes y la entrega generada a checkpoint_v2/
  2. escribe manifiesto.json (ruta, bytes, sha256) y manifiesto_sha256.txt
  3. arma CHECKPOINT_v2_PRIVADO.zip (todo) y CHECKPOINT_v2_PUBLICO.zip (sin ids)
  4. prueba 12 ids reales al azar contra el zip público: deben salir 0

Los secretos NO se copian aquí: viven en checkpoint_v1/boveda/ y se referencian.
"""
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import zipfile

RAIZ = "/home/user"
DESTINO = os.path.join(RAIZ, "checkpoint_v2")
ID33 = re.compile(r"\b[A-Za-z0-9_-]{33}\b")
TEXTO = (".md", ".py", ".json", ".txt", ".html", ".xml", ".css", ".js", ".sh", ".env")
BASURA = {"__pycache__", ".git", ".cache", ".venv"}

# qué entra al checkpoint: fuente del motor, datos de clientes, entrega publicada
ENTRA = [
    ("motor", "motor"),
    ("clientes", "clientes"),
    ("salidas/altura_motor", "salidas/altura_motor"),
    ("salidas/altura_motor.zip", "salidas/altura_motor.zip"),
]


def sha256(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def copiar() -> list:
    """Copia a checkpoint_v2 y devuelve la lista de rutas relativas copiadas."""
    if os.path.isdir(DESTINO):
        shutil.rmtree(DESTINO)          # el checkpoint se reconstruye entero, no se parchea
    os.makedirs(DESTINO)
    copiados = []
    for origen, rel in ENTRA:
        src = os.path.join(RAIZ, origen)
        dst = os.path.join(DESTINO, rel)
        if os.path.isdir(src):
            for base, dirs, files in os.walk(src):
                dirs[:] = [d for d in dirs if d not in BASURA]
                for f in files:
                    if f.endswith(".pyc"):
                        continue
                    p = os.path.join(base, f)
                    q = os.path.join(dst, os.path.relpath(p, src))
                    os.makedirs(os.path.dirname(q), exist_ok=True)
                    shutil.copy2(p, q)
                    copiados.append(os.path.join(rel, os.path.relpath(p, src)))
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copiados.append(rel)
    return sorted(copiados)


def inventariar(rutas: list) -> dict:
    archivos = []
    for rel in rutas:                    # manifiesto.json primero; se regenera al final
        p = os.path.join(DESTINO, rel)
        archivos.append({"ruta": rel, "bytes": os.path.getsize(p), "sha256": sha256(p)})
    datos = {"checkpoint": "v2", "fecha": "2026-12-18", "archivos": len(archivos),
             "bytes": sum(a["bytes"] for a in archivos), "detalle": archivos}
    with open(os.path.join(DESTINO, "manifiesto.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    with open(os.path.join(DESTINO, "manifiesto_sha256.txt"), "w", encoding="utf-8") as f:
        for a in archivos:
            f.write(f"{a['sha256']}  {a['ruta']}\n")
    return datos


def zip_privado(rutas: list) -> str:
    salida = os.path.join(RAIZ, "CHECKPOINT_v2_PRIVADO.zip")
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in rutas + ["manifiesto.json", "manifiesto_sha256.txt", "README.md"]:
            p = os.path.join(DESTINO, rel)
            if os.path.exists(p):
                z.write(p, os.path.join("checkpoint_v2", rel))
        # el v1 entra por referencia: la bóveda con las llaves no se duplica, se apunta
        for rel in ("boveda/manifiesto_sha256.txt",):
            p = os.path.join(RAIZ, "checkpoint_v1", rel)
            if os.path.exists(p):
                z.write(p, os.path.join("checkpoint_v1", rel))
    return salida


def redactar(texto: str) -> str:
    """Los ids de Drive se cambian por <ID>: el código queda legible y sin la llave."""
    return ID33.sub("<ID>", texto)


# el zip público es la HERRAMIENTA, no el cliente: sin datos ni entrega de fresas
PUBLICO = ("motor/", "clientes/_plantilla/", "clientes/README.md", "manifiesto_sha256.txt", "README.md")


def zip_publico(rutas: list) -> str:
    """El zip público no lleva ids ni datos del cliente: se redacta el texto y se filtra."""
    salida = os.path.join(RAIZ, "CHECKPOINT_v2_PUBLICO.zip")
    publicas = [r for r in rutas if r.startswith(PUBLICO)]
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in publicas + ["manifiesto_sha256.txt", "README.md"]:
            p = os.path.join(DESTINO, rel)
            # el historial guarda rutas absolutas de esta máquina: no viaja en el público
            if not os.path.exists(p) or rel.endswith("historial.json"):
                continue
            if rel.lower().endswith(TEXTO):
                with open(p, encoding="utf-8", errors="replace") as f:
                    z.writestr(os.path.join("checkpoint_v2", rel), redactar(f.read()))
            else:
                z.write(p, os.path.join("checkpoint_v2", rel))
    return salida


def probar_publico(n: int = 12) -> tuple:
    """Coge ids reales del archivo de Drive y los busca dentro del zip público."""
    fuente = os.path.join(RAIZ, "fresas", "build", "archivo_drive.json")
    crudo = open(fuente, encoding="utf-8").read()
    ids = sorted(set(ID33.findall(crudo)))
    if not ids:
        return 0, []
    muestra = random.sample(ids, min(n, len(ids)))
    dentro = []
    with zipfile.ZipFile(os.path.join(RAIZ, "CHECKPOINT_v2_PUBLICO.zip")) as z:
        for nombre in z.namelist():
            if nombre.lower().endswith(TEXTO):
                cuerpo = z.read(nombre).decode("utf-8", "replace")
                dentro += [i for i in muestra if i in cuerpo]
    return len(muestra), dentro


def main() -> None:
    print("  copiando…")
    rutas = copiar()
    datos = inventariar(rutas)
    print(f"  ✓ {datos['archivos']} archivos · {datos['bytes'] / 1e6:.1f} MB")
    # README.md va dentro del checkpoint: es lo primero que se lee al restaurar
    shutil.copy2(os.path.join(RAIZ, "checkpoint_v2_README.md"), os.path.join(DESTINO, "README.md"))
    priv = zip_privado(rutas)
    pub = zip_publico(rutas)
    print(f"  ✓ {os.path.basename(priv)} · {os.path.getsize(priv) / 1e6:.1f} MB")
    print(f"  ✓ {os.path.basename(pub)} · {os.path.getsize(pub) / 1e6:.1f} MB")

    # la prueba de siempre: si un id real aparece en el zip público, esto no sale
    r = subprocess.run(["sha256sum", "-c", "manifiesto_sha256.txt"], cwd=DESTINO,
                       capture_output=True, text=True)
    ok = r.stdout.count("OK")
    print(f"  {'✓' if r.returncode == 0 else '✗'} manifiesto sha256: {ok}/{len(rutas)} OK")
    n, hallados = probar_publico()
    print(f"  {'✓' if not hallados else '✗'} {n} ids reales probados en el zip público → {len(hallados)} encontrados")
    if r.returncode != 0 or hallados:
        sys.exit(1)


if __name__ == "__main__":
    main()
