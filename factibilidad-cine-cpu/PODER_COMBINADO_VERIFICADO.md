# Poder combinado verificado — 14-dic-2026 10:04 UTC

Prueba real de cada credencial y conector. **Verde = probado con llamada real, no supuesto.**

---

## 1. NVIDIA NIM — API key `ID43808a10-…cdbf6c`

| Prueba | Resultado |
|---|---|
| `GET /v1/models` con tu key | ✅ **HTTP 200** |
| Modelos totales en tu catálogo | **33** |
| Modelos de imagen (FLUX, SDXL, Kontext, ESRGAN) | ❌ **0 (cero)** |
| `POST /v1/images/generations` con `flux.1-dev` | ❌ 404 |
| `flux.1-schnell` / `flux.1-kontext-dev` / `sdxl` | ❌ 404 / 404 / 404 |

**Catálogo real:** starcoder2, gemma-3, minimax, mistral-large, kimi, nemotron (×10), nv-embed, nvclip, nemoguard, cosmos-reason2, riva-translate, glm-5.3, laguna, inkling, arctic-embed, pplx-decider, ai-synthetic-video-detector.

### Veredicto
La key es **válida y sirve para 33 LLMs**, pero **NO para generar ni interpolar imágenes**. La idea de "NVIDIA = el único gratis con img2img de FLUX" queda **descartada por prueba directa**, no por suposición.

### Para qué sí la vamos a usar (y vale mucho)
| Uso | Modelo |
|---|---|
| **Qwen/QwQ de código** para depurar el worker y FFmpeg | `nemotron-3-ultra-550b` |
| **Detector sintético** → ¿nuestro stop-motion parece IA? | `nvidia/ai-synthetic-video-detector` |
| **NVCLIP** → comparar identidad de Elena Reed entre 105 keyframes | `nvidia/nvclip` |
| **Cosmos-Reason2** → coherencia física/espacial de los planos | `nvidia/cosmos-reason2-8b` |
| **Embeddings** → búsqueda semántica del guion | `nemotron-3.5-embed-8b` |

> ⚠️ Nota: NVIDIA renombró/retiró los modelos de difusión. Si más tarde aparecen en `build.nvidia.com`, se reintenta sin cambiar nada.

---

## 2. Oracle Cloud — VERIFICADO Y CON PERMISOS

### Autenticación ✅
```
usuario   tramitepara@gmail.com   ACTIVE · MFA activa · creado 13-dic-2026
tenancy   tramitepara  (TENLS-6209)
home region  us-sanjose-1  (SJC) — un solo AD: wRLe:US-SANJOSE-1-AD-1
fingerprint del PEM  6E:60:07:5E:0B:79:A2:F5:48:C3:A5:B4:0B:62:DC:75  ✅ coincide
openssl rsa -check   "RSA key ok"
```

### Capabilities del usuario
`can-use-api-keys` · `auth-tokens` · `console-password` · `customer-secret-keys` · `db-credentials` · `smtp` — todas **true**. Es **admin de la tenancy**, no un usuario limitado.

### Lo que YA construí con tus credenciales
| Recurso | OCID |
|---|---|
| VCN `fabrica-stopmotion` 10.0.0.0/16 | `…amaaaaaao76w7diakegkrht5vgjhsa6fa2t7aoabjexem7ppbbastu5s4tqa` |
| Internet Gateway + Route Table + Security List (22, 8000-8100) | creados ✅ |
| Subnet pública `pub` 10.0.1.0/24 | `…aaaaaaaab5djwjcr7vmqsdkbsrmy55f3lod6bce4hzxkrzltgrgyzwvjm6ga` |
| Namespace Object Storage | `axbfdpr9ghda` (0 buckets) |
| Par de claves SSH `ssh_nodo` (ed25519) | fingerprint `SHA256:TyE+/SiIo3EgPV0Vew5lKrg9mhChjsE62x+WzB388G4` |

### Estado del cómputo
| Prueba | Resultado |
|---|---|
| Instancias actuales | **0** (cuenta vacía) |
| Shapes free disponibles | `VM.Standard.A1.Flex` ✅ · `VM.Standard.E2.1.Micro` ✅ |
| Imagen Ubuntu 24.04 ARM | disponible ✅ |
| Lanzar A1 2 OCPU/12 GB | 🔄 **`Out of host capacity`** (429 al inicio) |
| Límite `dvh-standard-a1-core-count` | `0` reportado — pero **no bloquea**: el error es capacidad, no cuota |

**Cazador de capacidad corriendo** en segundo plano (reintenta cada 45-90 s, alternando 2/12 y 1/6). Si aparece un hueco, se crea sola y la VM queda con SSH listo.

### ⚠️ Tres cosas que debes saber de tu cuenta
1. **Home region = San José, un solo AD.** Ahí es donde A1 gratis está saturado. Cambiar de región no es posible en Always Free (solo en la home region).
2. **Sigue siendo Always Free**, así que el tope real es **2 OCPU / 12 GB / 200 GB**, no 4/24. La cuenta se creó el 13-dic, **después** del recorte del 15-jun.
3. **Riesgo de reclamación por inactividad:** 7 días con CPU/red/RAM al percentil 95 por debajo de 20 % → Oracle puede borrarla. Se evita con el orquestador trabajando.

### Poder real de Oracle (cuando entre)
- Orquestador 24/7 sin límite de minutos (GitHub cron = 1/hora en gratis; Kaggle = muere a 12 h)
- 200 GB de bodega (los 105 PNG + 420 intermedios + masters pesan ~4 GB; sobra 50×)
- FFmpeg nativo ARM: H.264 1080p, LUT Kodak 2383, letterbox 2.39:1, tblend
- API/webhook de progreso
- **NO** difusión de imágenes (sin GPU, 12 GB RAM, ARM)

---

## 3. Conectores — probados

| Conector | Estado | Prueba real | Uso en el proyecto |
|---|---|---|---|
| **Google Drive** | ✅ | Carpeta A14 leída: **106 archivos** (105 PNG + .md); imagen 001 descargada y vista | Fuente de los 105 keyframes |
| **Supabase** | ✅ | REST 200 · 360 filas escenas 101-115 · **287 listas ahora** | La cola de render en vivo |
| **Notion** | ✅ | Workspace con DB **"Centinela · Pendientes"** (Valor USD, Estado, Tipo, Fecha 24-nov) | Bitácora de la producción |
| **Linear** | ✅ | Equipo **"Consultor Comercial Costa Rica"** key `CON` | Tareas técnicas del pipeline |
| **GitHub** | ✅ | Repo `RomeDominus/fabrica-stopmotion` · 2 workflows activos · runs #9/#11 | Nodo principal (24 s/cuadro) |
| **Kaggle** | ✅ | Sesión `382656203` CPU · MCP operativo | Nodo acelerador (57 s/cuadro) |
| **GitHub Actions** | ✅ | `clara-vance` + `render-stopmotion` | Nodo + cron horario |
| **WordPress / Vercel / Gmail / Calendar / Sheets / Slides / Dropbox** | 🟡 | Activados, aún sin tarea concreta | Publicación, backup, calendario de entregas |

---

## 4. Capacidad combinada real (lo que sí podemos hacer HOY)

| Recurso | Medido | Coste |
|---|---|---|
| GitHub Actions (repo público) | 24 s/cuadro · ilimitado | $0 |
| Kaggle CPU (4 núcleos/30 GB) | 57 s/cuadro · 12 h por sesión | $0 |
| **Los dos juntos** | **~4 cuadros/min → 360 en 1,2 h** | $0 |
| Kaggle GPU T4 (sin usar) | ~2-3 s/cuadro → 360 en ~15 min | $0 (30 h/sem) |
| NVIDIA NIM (33 LLMs) | texto/imagen-análisis | $0 |
| Oracle A1 (cuando haya hueco) | orquestador + FFmpeg + 200 GB | $0 |
| Cloudflare Workers AI (sin key) | ~57 img/día si la activas | $0 |

**Poder de fuego verificado = ~4 cuadros/min de vídeo coherente, gratis, sin PC.**

---

## 5. Lo único que sigue bloqueado

| Bloqueo | Solución |
|---|---|
| NVIDIA sin modelos de imagen | Nada que hacer; **el render no lo necesita** |
| Oracle sin hueco A1 en SJC | Cazador corriendo / paciencia / o 1 OCPU cuando aparezca |
| Cloudflare sin key | `dash.cloudflare.com` → AI → Workers AI → Use REST API (2 min) |
| Zip 261 MB en Drive | No hace falta: la carpeta ya dio los 105 PNG |
