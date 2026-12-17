# Credenciales pendientes — qué me das exactamente

**Fecha:** 14-dic-2026 · **Proyecto:** El Evangelio de la Carne Vacía (Expediente A-14)

---

## 0. CORRECCIÓN IMPORTANTE (me equivoqué ayer)

Dije: *"con 4 OCPU/24 GB sí corre FLUX; ahí montamos el nodo 24/7"*.

**Eso es falso por dos motivos:**

| Lo que dije | La realidad verificada |
|---|---|
| Oracle Always Free = 4 OCPU / 24 GB | **2 OCPU / 12 GB** desde el **15-jun-2026** (Oracle lo recortó a la mitad sin avisar) → 1.500 OCPU-h y 9.000 GB-h/mes |
| "Ahí corre FLUX" | **Imposible.** No hay GPU en Always Free, nunca la ha habido. Y FLUX en ARM con 12 GB no entra: el modelo cuantizado Q4 necesita ~16-24 GB solo para caber en RAM |

**Traducción:** Oracle gratis **no sirve para difusión**. Ni FLUX ni SDXL realista.
Lo que sí es (y es mucho) → sección 2.

---

## 1. Las 4 plataformas: qué son realmente capaces de hacer

| Plataforma | Difusión real | Límite duro | Veredicto para A-14 |
|---|---|---|---|
| **Oracle Cloud** | ❌ ninguna | 2 OCPU/12 GB ARM, 200 GB disco | ✅ **Orquestador 24/7 + FFmpeg + bodega** |
| **Cloudflare Workers AI** | ✅ FLUX.1 schnell | **~57 img/día** 1024² (10.000 neuronas/día = 57,6 c/u medido) | ⚠️ Solo keyframes **nuevos**; **no tiene img2img útil** |
| **NVIDIA NIM** | ✅ FLUX.1-dev + **FLUX.1-Kontext (img2img)** | Créditos gratis al registrarse, luego rate-limit | ✅ **El único gratis con img2img de verdad** |
| **Google Cloud Shell** | ⚠️ muere a los 50 min de inactividad | 5 GB disco, sin GPU, ~2 vCPU | ✅ Solo para **lanzar** comandos, no como nodo fijo |

### Reparto final del trabajo

```
105 keyframes PNG (YA EXISTEN en Drive)
        │
        ├─► img2img intermedios (420 cuadros)  →  GitHub Actions + Kaggle CPU  [medido: 17-24 s/cuadro]
        │                                        = ~2 h para 66 s de película
        ├─► Oracle A1 (2 OCPU/12 GB)           →  FFmpeg master + tblend + almacén 200 GB
        │                                        + orquestador que no duerme
        └─► NVIDIA NIM (opcional)              →  Real-ESRGAN / CodeFormer si falta nitidez
```

**Lo importante:** Cloudflare y NVIDIA **no son nodos de render**. Son支援 puntual. El render lo hacen GitHub + Kaggle, que ya están medidos y funcionando.

---

## 2. Oracle Cloud — para qué lo quiero REALMENTE

No para FLUX. Para estas 5 cosas, donde vale oro:

1. **Orquestador 24/7.** Hoy dependes de un cron horario de GitHub. Oracle no se duerme, no tiene límite de minutos y puede hacer polling a Supabase cada 5 s.
2. **Bodega de 200 GB.** Almacena los 105 PNG + 420 intermedios + masters. Sustituye al Drive (que no tiene API de escritura limpia gratis).
3. **Máster FFmpeg.** H.264 1080p, LUT Kodak 2383, letterbox 2.39:1, tblend. Corre nativo en ARM.
4. **Webhook / API.** Recibe el callback de cada nodo y marca progreso en Supabase.
5. **Respaldo.** Si GitHub Actions se cae o Kaggle muere a las 12 h, Oracle sigue.

### ⚠️ Dos trampas que debes conocer antes
- **Reclamación por inactividad:** si en 7 días la CPU, red y RAM están bajo 20% al percentil 95, Oracle **te puede borrar la VM**. Solución: dejarle trabajo real (el orquestador ya la mantiene ocupada) o un `stress` de fondo suave.
- **"Out of host capacity":** es normal no encontrar hueco para A1 gratis. Solución: probar otro availability domain, o reintentar en otro momento. No hace falta pagar.

### 📋 Lo que necesito de ti (6 datos)

Crea un **usuario IAM dedicado** (NO uses el admin de la tenancy). Su clave solo puede tocar un compartment.

```
1. Tenancy OCID          → ocid1.tenancy.oc1..aaaa...
2. User OCID             → ocid1.user.oc1..aaaa...      (el usuario nuevo, no el tuyo)
3. Fingerprint           → aa:bb:cc:dd:ee:ff:00:11:22:33:44:...   (32 pares hex)
4. Clave privada         → -----BEGIN PRIVATE KEY----- ... (archivo .pem completo)
5. Región                → ej. sa-saopaulo-1  (tu *home region*, no otra)
6. Compartment OCID      → ocid1.compartment.oc1..aaaa...
```

**Cómo se saca (Consola OCI):**
1. `Identity & Security` → `Domains` → `Default` → `Users` → **Create user** → nombre `fabrica-nodo`
2. Entra al usuario → pestaña **API keys** → `Add API key` → **Generate API key pair** → `Download private key` (se descarga UNA sola vez, no la pierdas) → `Add`
3. La pantalla te muestra el **fingerprint**, el **tenancy OCID** y el **user OCID** — cópialos ahí mismo
4. `Identity` → `Compartments` → **Create compartment** → `fabrica-stopmotion` → copia su OCID
5. La región está arriba a la derecha de la consola

**Opcional pero útil** (Object Storage, 20 GB gratis):
```
7. Namespace            → el código corto de tu tenancy
8. Access Key + Secret  → Customer Secret Keys (compatibles S3)
```

> 🔒 Van a `factibilidad-cine-cpu/.privado/` con permisos 600. **No borro nada**, como me pediste.

---

## 3. NVIDIA NIM — el que sí hace img2img gratis

| Dato | Detalle |
|---|---|
| Web | `build.nvidia.com` |
| Lo que doy | **1 API key** → `nvapi-` + 40+ caracteres |
| Modelos clave | `flux.1-dev` (txt2img), **`flux.1-kontext-dev`** (img2img / edición), `sdxl`, `sd3.5` |
| Coste | Gratis. Créditos al registrarte + rate limit (~40 req/min) |
| Cómo se saca | Login (email o Google) → cualquier modelo → botón **"Get API Key"** → `Generate Key` → copiar |

**Por qué me interesa:** es el **único servicio gratis con img2img real de FLUX**. Si los intermedios de GitHub salen con artefactos, aquí los rehago mejor.

---

## 4. Cloudflare Workers AI

| Dato | Detalle |
|---|---|
| Lo que doy | **Account ID** (32 hex) + **API Token** |
| Cómo se saca | `dash.cloudflare.com` → menú **AI → Workers AI** → `Use REST API` → `Create a Workers AI API Token` (ya viene con el permiso justo) → copiar. El **Account ID** está en el mismo panel |
| Límite | 10.000 neuronas/día. FLUX.1 schnell 1024² = **57,6 neuronas** → **~57 imágenes/día** (verificado por terceros: 4 casillas × (4,8 + 9,6 × 4 pasos)) |
| ⚠️ Límite real | Es **solo texto→imagen**. Para editar una imagen existente necesitarías `flux-2-klein-9b`, que cuesta **~1.364 neuronas** por imagen → **6 imágenes al día**. Inútil a esa escala |

**Conclusión:** úsalo para **generar keyframes nuevos** que falten (p. ej. los 25 que se descartaron, o planos extra para alargar a 60 s), no para interpolar.

---

## 5. Google Cloud Shell — no necesito nada tuyo

Aquí me corrijo otra vez: **no puedo entrar a tu Cloud Shell.** Tu login de gcloud vive en tu navegador; yo no tengo sesión ahí. Y no quiero pedirte una service account key completa (es la llave de todo tu proyecto GCP).

**La vía limpia:** te doy **un solo comando** para pegar en Cloud Shell que clona el repo, se autentica con Supabase (credenciales que ya tengo) y arranca el worker. Tú lo pegas, yo monitorizo por Supabase. Cero credenciales nuevas.

> Cuenta con que Cloud Shell **se apaga a los 50 minutos de inactividad** → sirve para un empujón, no como nodo permanente. Para eso está Oracle.

---

## 6. Resumen: el formulario mínimo

| # | Plataforma | Qué pego | Sensibilidad |
|---|---|---|---|
| 1 | Oracle — Tenancy OCID | `ocid1.tenancy...` | media |
| 2 | Oracle — User OCID | `ocid1.user...` | media |
| 3 | Oracle — Fingerprint | 32 pares hex | baja |
| 4 | Oracle — Clave privada `.pem` | `BEGIN PRIVATE KEY` | 🔴 **alta** |
| 5 | Oracle — Región | `xx-xxxx-x` | baja |
| 6 | Oracle — Compartment OCID | `ocid1.compartment...` | media |
| 7 | NVIDIA — API key | `nvapi-...` | 🔴 alta |
| 8 | Cloudflare — Account ID | 32 hex | media |
| 9 | Cloudflare — API Token | cadena larga | 🔴 alta |
| 10 | Google Cloud Shell | **nada** | — |

**Puedes empezar por las 7-9 sin bloqueo:** el render de los 420 intermedios ya está corriendo en GitHub + Kaggle con lo que tengo. Oracle solo mejora la orquestación y el almacenamiento.
