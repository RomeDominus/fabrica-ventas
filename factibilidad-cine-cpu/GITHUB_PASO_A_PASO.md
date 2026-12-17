# GitHub Actions como nodo de cómputo — 4 vCPU / 16 GB, $0, sin cola

**Regla de oro: el repo debe ser PÚBLICO.** En público los runners estándar son gratis e
ilimitados y te dan 4 vCPU/16 GB; en privado dan 2 vCPU/8 GB y solo 2.000 min/mes.
No hay secretos en el repo: las claves van en *Settings → Secrets*, que GitHub cifra.

---

## 1. Crear el repositorio (2 min)

1. https://github.com/new → nombre: `fabrica-stopmotion` → **Public** → *Create repository*.
2. Sube estos archivos (arrastra en la web o `git push`):

```
codigo/worker_cloud.py
.github/workflows/render.yml      ← contenido de github_actions_render.yml
```

(Opcional, para el guion: `codigo/guionista.py`, `codigo/supabase_schema.sql`, `README.md`.)

## 2. Crear los 4 secretos (2 min)

Repo → **Settings → Secrets and variables → Actions → New repository secret**

| Nombre | Valor |
|---|---|
| `ORCHESTRATOR_URL` | `https://kxmmxatmbruutheyuelm.supabase.co/functions/v1/orquestador` |
| `API_SECRET` | `7c207043aac504629aa85880f80b5347ddb9ed38bdd4082e` |
| `SUPABASE_URL` | `https://kxmmxatmbruutheyuelm.supabase.co` |
| `SUPABASE_SERVICE_KEY` | la clave `service_role` (está en tu archivo de credenciales) |

## 3. Lanzar el primer turno (30 s)

Pestaña **Actions** → `render-stopmotion` → **Run workflow** → *Run*.

A los ~90 s verás en el log:

```
[worker] engine=diffusers 512x288 steps=4 ventana=330 min
✓ esc 001 cu 0000 KEY 8.3s (1)
✓ esc 001 cu 0001 int 6.1s (2)
```

Esos cuadros ya están en `https://kxmmxatmbruutheyuelm.supabase.co/storage/v1/object/public/cuadros/...`

## 4. Que corra solo

El workflow ya trae `schedule: cron "0 */6 * * *"` → **4 turnos diarios sin que toques nada**.
Cada turno trabaja hasta 330 min (tope del job: 350 < 6 h máximo de GitHub). Cuando la cola
está vacía, el worker sale en el acto y no gasta un minuto de más.

---

## Rendimiento esperado (4 vCPU dedicados)

| Configuración | Por cuadro | 240 cuadros (1 min de peli) |
|---|---|---|
| diffusers + SD-Turbo 512×288, 4 pasos | 6–12 s | 25–50 min → **1 turno** |
| stable-diffusion.cpp + SD-Turbo Q8, 4 pasos | 4–8 s | 16–32 min → **1 turno** |
| Kaggle GPU T4 (cuando no haya cola) | 2–4 s | 8–16 min |

El primer turno tarda ~2 min más porque descarga los pesos (luego quedan en caché).

---

## Si algún día quieres GPU sin cola

Kaggle sigue disponible como acelerador **opcional**: mismo worker, mismas claves, solo
cambia `ENGINE` y el acelerador del notebook (`codigo/kaggle/worker_kaggle.py`). GitHub Actions
es la ruta instantánea; Kaggle es el extra cuando hay hueco.
