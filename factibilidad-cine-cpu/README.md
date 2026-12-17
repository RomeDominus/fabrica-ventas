# Fábrica Stop-Motion en CPU — Kit «gratis de verdad» (v2, dic-2026)

Esta carpeta se reescribió tras corregir un dato crítico: **Oracle recortó su
free tier en junio de 2026** (4 OCPU/24 GB → **2 OCPU/12 GB**). El plan
"gratis" que funcionaba en 2024 ya no funciona igual. El rediseño está en
`plan_gratis_2026.html` (el entregable principal).

## Qué contiene

| Archivo | Para qué |
|---|---|
| `plan_gratis_2026.html` | **Informe principal.** Arquitectura $0, reglas reales 2026, capacidad, riesgos |
| `informe_factibilidad.html` | Auditoría del plano original (qué estaba roto y por qué) |
| `codigo/worker.py` | Worker con 3 motores (`sd-turbo`/`flux`) y 3 almacenamientos (Drive/R2/HF) |
| `codigo/setup_and_run.sh` | Instalador `lite` (1.7 GB) o `flux` (12 GB), con guards de disco/RAM |
| `codigo/bootstrap_oracle.sh` | Deja la VM Oracle A1 listo en 5 pasos (swap, tmux, .env) |
| `codigo/kaggle_cell.py` | Celda lista para Kaggle GPU T4 (FLUX para keyframes) |
| `codigo/Dockerfile` | Nodo extra en HF Spaces (lite, efímero) |
| `codigo/supabase_schema.sql` | Tabla + RPC atómico + trigger (idempotente) |
| `codigo/migracion_20261214_rekeyframe.sql` | Re-engancha intermedios huérfanos a su keyframe |
| `codigo/cron_despertador.sh` | Keepalive de respaldo (por si el nodo está vivo); el principal ya es `pg_cron` interno |
| `codigo/vercel_ticker/` | Ticker alternativo en Vercel (Hobby solo permite cron diario) |
| `codigo/guardia_disco.sh` | Detecta cuadros renderizados pero nunca subidos |
| `codigo/.env.example` | Todas las variables en un solo sitio |

## Orden de montaje (5 pasos, $0)

> **Estado real a 14-dic-2026:** pasos 1 y 2 **ya hechos** (proyecto Supabase
> `kxmmxatmbruutheyuelm` + esquema + Edge Function `orquestador`, probados de punta a punta).
> Faltan: nodo de cómputo (Oracle o tu PC), rclone de Drive y subir el repo a GitHub.

1. ~~Supabase free → ejecuta `supabase_schema.sql`~~ ✅ aplicado como migración.
2. ~~Despliega el orquestador~~ ✅ desplegado como Supabase Edge Function (`supabase_edge_orquestador.ts`).
3. **Nodo de cómputo: GitHub Actions** (repo público = 4 vCPU/16 GB gratis e ilimitado) →
   `codigo/worker_cloud.py` + `codigo/github_actions_render.yml` → guía: `GITHUB_PASO_A_PASO.md`.
   Turnos de 330 min, cron cada 6 h, secreto cero en el repo.
4. **Almacenamiento: Supabase Storage** (bucket público `cuadros`, ya creado y probado). Sin rclone,
   sin Drive, sin OAuth.
5. Kaggle (opcional, GPU con cola) → `codigo/kaggle/worker_kaggle.py`. Oracle y HF Spaces: **fuera**
   (tarjeta / de pago).

## Regla de oro del plan

- **SD-Turbo 512×288** en Oracle = toda la animación (los 8 de cada 8 cuadros).
- **FLUX** solo en el keyframe (el 1 de cada 8) y solo cuando haya GPU prestada.
- Sin RIFE: el stop-motion real es 12 fps. FFmpeg duplica cuadros y ya.

Ver `plan_gratis_2026.html` §5 para el cálculo de capacidad y §7 para los
ladrones de cuota que hay que respetar.
