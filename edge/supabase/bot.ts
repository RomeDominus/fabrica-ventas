// Fábrica de Ventas — puerta viva (Supabase Edge Function, Deno)
// Desplegada como `bot` (proyecto kxmmxatmbruutheyuelm), verify_jwt: false.
//
// Rutas:
//   GET  /            landing HTML
//   GET  /salud       estado + qué secretos están presentes (nunca valores)
//   GET  /leads       últimos 20 leads (cabecera x-api-secret = API_SECRET)
//   POST /cotizar     {mensaje, canal?, contacto?, nombre?}
//   POST /telegram    update de Telegram (responde si TELEGRAM_BOT_TOKEN existe)
//
// Reglas de negocio IDÉNTICAS a nucleo/cotizador.py: nunca cierra precio,
// devuelve rango ±12 % y ofrece llamada. La IA solo reescribe la redacción;
// jamás calcula importes (si el texto generado no contiene cifras, se descarta).

const CATALOGO = [
  { id: "spot_publicitario", nombre: "Spot publicitario", base: 320, seg: 18, dias: 10 },
  { id: "video_institucional", nombre: "Video institucional", base: 680, seg: 12, dias: 14 },
  { id: "reel_vertical", nombre: "Reel / TikTok vertical", base: 140, seg: 22, dias: 4 },
  { id: "lip_sync_avatar", nombre: "Lip-sync sobre material existente", base: 180, seg: 30, dias: 5 },
  { id: "podcast_audio", nombre: "Podcast (solo audio)", base: 95, seg: 0.35, dias: 3 },
  { id: "foto_producto", nombre: "Fotografía de producto", base: 260, seg: 0, dias: 5 },
  { id: "animacion_stopmotion", nombre: "Animación stop-motion", base: 420, seg: 26, dias: 12 },
  { id: "paquete_mensual", nombre: "Paquete mensual de contenido", base: 900, seg: 0, dias: 30 },
];

const EXTRAS = {
  subtitulos: [0.05, 1], locucion_ia: [0.08, 1], locucion_humana: [0.18, 2],
  musica_licenciada: [0.06, 0], versiones_verticales: [0.12, 1], drone: [0.15, 2],
  actor_o_modelo: [0.25, 3], retoque_avanzado: [0.10, 2],
};
const RECARGO_PLAZO = [[3, 0.60], [5, 0.40], [7, 0.25], [10, 0.10]];
const DESCUENTO_VOLUMEN = [[6, 0.15], [3, 0.10], [2, 0.05]];
const MARGEN = 0.12;

const norm = (t) => (t || "").toLowerCase().normalize("NFKD")
  .replace(/[\u0300-\u036f]/g, "").replace(/[-_/]/g, " ").replace(/\s+/g, " ").trim();

const SIN = {
  spot_publicitario: ["spot", "comercial", "anuncio", "publicidad"],
  video_institucional: ["institucional", "corporativo", "empresa", "entrevista"],
  reel_vertical: ["reel", "tiktok", "vertical", "instagram", "shorts"],
  lip_sync_avatar: ["lip sync", "lipsync", "sincroniz", "boca", "avatar"],
  podcast_audio: ["podcast", "episodio", "locucion"],
  foto_producto: ["foto", "fotografia", "producto", "catalogo", "sesion"],
  animacion_stopmotion: ["stop motion", "stopmotion", "animacion", "motion", "cuadro a cuadro"],
  paquete_mensual: ["paquete", "mensual", "mensualidad", "retainer"],
};
const SIN_E = {
  subtitulos: ["subtitulo", "subtitulado"], locucion_ia: ["voz ia", "tts"],
  locucion_humana: ["locucion", "voz humana", "narrador"], musica_licenciada: ["musica"],
  versiones_verticales: ["version vertical", "adaptacion"], drone: ["drone", "aereo"],
  actor_o_modelo: ["actor", "actriz", "modelo", "talento"], retoque_avanzado: ["retoque", "vfx"],
};

function detectarServicio(t) {
  const n = norm(t); let m = null, p = 0;
  for (const [id, ws] of Object.entries(SIN)) {
    const k = ws.filter((w) => n.includes(w)).length;
    if (k > p) { p = k; m = id; }
  }
  return m;
}
function detectarExtras(t) {
  const n = norm(t);
  return Object.entries(SIN_E).filter(([, ws]) => ws.some((w) => n.includes(w))).map(([k]) => k);
}
function detectarNumeros(t) {
  const n = norm(t);
  const d = n.match(/(\d+(?:[.,]\d+)?)\s*(seg|segundo|min|minuto)/);
  let s = 0;
  if (d) { const v = parseFloat(d[1].replace(",", ".")); s = /min/.test(d[2]) ? v * 60 : v; }
  const pl = n.match(/(\d+)\s*(dias|dia)/);
  const c = n.match(/(\d+)\s*(piezas|videos|reels|spots|episodios)/);
  return { duracion_s: s, plazo: pl ? parseInt(pl[1], 10) : null, cantidad: c ? parseInt(c[1], 10) : 1 };
}

function cotizar(sv, o) {
  const cantidad = Math.max(1, parseInt(o.cantidad, 10) || 1);
  const duracion_s = Number(o.duracion_s) || 0;
  const extras = o.extras || [];
  const plazo = o.plazo_dias === undefined ? null : o.plazo_dias;
  const desc = extras.filter((e) => !(e in EXTRAS));
  const subtotal = +((sv.base + sv.seg * Math.max(duracion_s, 0)) * cantidad).toFixed(2);
  const recargos = {}, descuentos = {};
  let dias = 0;
  for (const e of extras) {
    if (e in EXTRAS) { const [f, d] = EXTRAS[e]; recargos[e] = +(subtotal * f).toFixed(2); dias += d; }
  }
  if (plazo !== null) {
    for (const [lim, f] of RECARGO_PLAZO) {
      if (plazo < lim) { recargos[`urgencia ${plazo}d`] = +(subtotal * f).toFixed(2); break; }
    }
  }
  let fv = 0, mv = "";
  for (const [min, f] of DESCUENTO_VOLUMEN) if (cantidad >= min) { fv = f; mv = `volumen ${cantidad} piezas`; break; }
  const bd = subtotal + Object.values(recargos).reduce((a, b) => a + b, 0);
  if (fv) descuentos[mv] = +(bd * fv).toFixed(2);
  const total = +(bd - Object.values(descuentos).reduce((a, b) => a + b, 0)).toFixed(2);
  dias += sv.dias;
  const supuestos = [], avisos = [];
  if (duracion_s <= 0 && sv.seg > 0) supuestos.push("duración no indicada: se cotizó solo la base");
  if (sv.id === "paquete_mensual") supuestos.push("precio mensual, sin permanencia");
  if (desc.length) avisos.push(`extras no reconocidos: ${desc.join(", ")}`);
  if (total < 150) avisos.push("ticket bajo: valorar si compensa producción");
  if (plazo !== null && plazo < sv.dias) avisos.push(`plazo pedido (${plazo}d) menor que producción (${sv.dias}d): requiere aprobación`);
  return {
    servicio: sv.nombre, servicio_id: sv.id, cantidad, duracion_s, extras, subtotal, recargos, descuentos,
    total_usd: total,
    rango_usd: [Math.round(total * (1 - MARGEN)), Math.round(total * (1 + MARGEN))],
    dias_estimados: dias, supuestos, avisos,
  };
}

function redactar(c) {
  const l = [`${c.cantidad} x ${c.servicio}: ${c.subtotal.toFixed(0)} USD`];
  for (const [k, v] of Object.entries(c.recargos)) l.push(`  + ${k}: +${Number(v).toFixed(0)} USD`);
  for (const [k, v] of Object.entries(c.descuentos)) l.push(`  - ${k}: -${Number(v).toFixed(0)} USD`);
  l.push(`TOTAL estimado: ${c.total_usd.toFixed(0)} USD (rango ${c.rango_usd[0]}-${c.rango_usd[1]})`);
  l.push(`Entrega estimada: ${c.dias_estimados} dias`);
  return l.join("\n");
}

const QUEJA = ["queja", "reclamo", "pesimo", "horrible", "estafa", "demora", "no funciona", "devolucion", "cancelar"];
const SYS = "Eres el asistente comercial de una productora audiovisual en Costa Rica. Reescribe el borrador en espanol neutro, calido y breve (maximo 90 palabras). REGLAS: nunca cambies las cifras ni el rango de precio; nunca cierres un precio; termina ofreciendo una llamada de 15 minutos.";

/** La IA solo reescribe. Si no devuelve cifras, se descarta y queda la plantilla. */
async function redactarConIA(borrador, texto) {
  const user = `Mensaje del cliente: ${texto}\n\nBorrador con las cifras correctas:\n${borrador}`;
  const cfa = Deno.env.get("CF_ACCOUNT_ID"), cft = Deno.env.get("CF_API_TOKEN");
  if (cfa && cft) {
    try {
      const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${cfa}/ai/run/@cf/meta/llama-3.1-8b-instruct`, {
        method: "POST",
        headers: { Authorization: `Bearer ${cft}`, "Content-Type": "application/json" },
        body: JSON.stringify({ messages: [{ role: "system", content: SYS }, { role: "user", content: user }], max_tokens: 300, temperature: 0.4 }),
      });
      if (r.ok) {
        const j = await r.json();
        const t = j?.result?.response;
        if (t && /\d/.test(t)) return { texto: t.trim(), fuente: "cf-workers-ai:llama-3.1-8b" };
      }
    } catch (_e) { /* sigue al siguiente proveedor */ }
  }
  const nv = Deno.env.get("NVIDIA_API_KEY");
  if (nv) {
    try {
      const r = await fetch("https://integrate.api.nvidia.com/v1/chat/completions", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${nv}` },
        body: JSON.stringify({ model: "meta/llama-3.1-8b-instruct", temperature: 0.4, max_tokens: 300, messages: [{ role: "system", content: SYS }, { role: "user", content: user }] }),
      });
      if (r.ok) {
        const j = await r.json();
        const t = j?.choices?.[0]?.message?.content;
        if (t && /\d/.test(t)) return { texto: t.trim(), fuente: "nim:llama-3.1-8b" };
      }
    } catch (_e) { /* sigue */ }
  }
  return { texto: borrador, fuente: "plantilla" };
}

async function interpretar(texto) {
  const t = norm(texto);
  if (QUEJA.some((w) => t.includes(w))) {
    return { accion: "escalar", motivo: "queja/riesgo", borrador: null, cotizacion: null, fuente: "regla" };
  }
  const id = detectarServicio(texto);
  if (!id) {
    return {
      accion: "pedir_info", motivo: "sin servicio detectado", cotizacion: null, fuente: "regla",
      borrador: "Con gusto. ¿Qué necesitas: spot, reel vertical, video institucional, podcast, foto de producto, stop-motion o lip-sync? Indícame duración y fecha ideal.",
    };
  }
  const sv = CATALOGO.find((s) => s.id === id);
  const { duracion_s, plazo, cantidad } = detectarNumeros(texto);
  const c = cotizar(sv, { cantidad, duracion_s, extras: detectarExtras(texto), plazo_dias: plazo });
  const base = `${redactar(c)}\n\nEl rango depende del alcance final; no es un precio cerrado. ¿Te va bien una llamada de 15 min para cerrarlo y ver referencias?`;
  const r = await redactarConIA(base, texto);
  return { accion: "cotizar", motivo: `servicio: ${sv.id}`, borrador: r.texto, cotizacion: c, fuente: r.fuente };
}

const SB_URL = Deno.env.get("SUPABASE_URL") || "";
const SB_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || "";

async function guardarLead(f) {
  if (!SB_URL || !SB_KEY) return { ok: false, motivo: "sin service role" };
  try {
    const r = await fetch(`${SB_URL}/rest/v1/leads`, {
      method: "POST",
      headers: { "Content-Type": "application/json", apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}`, Prefer: "return=minimal" },
      body: JSON.stringify(f),
    });
    return { ok: r.ok, status: r.status, detalle: r.ok ? "insertado" : (await r.text()).slice(0, 300) };
  } catch (e) { return { ok: false, motivo: String(e).slice(0, 200) }; }
}

async function procesar(mensaje, canal, extra = {}) {
  const r = await interpretar(mensaje), c = r.cotizacion;
  const lead = await guardarLead({
    canal, mensaje, contacto: extra.contacto || null, nombre: extra.nombre || null,
    servicio: c ? c.servicio_id : null, accion: r.accion,
    total_usd: c ? c.total_usd : null,
    rango_min: c ? c.rango_usd[0] : null, rango_max: c ? c.rango_usd[1] : null,
    extra: extra.raw || null,
  });
  return { r, lead };
}

const LANDING = (base) => `<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Fábrica de Ventas</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0b0d10;color:#e8eaed;font:16px/1.55 system-ui,sans-serif}
.w{max-width:900px;margin:0 auto;padding:32px 20px 60px}h1{font-size:31px;margin:8px 0}
.k{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:#7c8794}h1 em{color:#f0b429;font-style:normal}
.s{color:#9aa5b1;max-width:60ch}.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:22px 0}
.c{background:#12161b;border:1px solid #1e242b;border-radius:12px;padding:14px}
.c b{display:block;font-size:12px;color:#f0b429;text-transform:uppercase;margin-bottom:6px}.c span{font-size:14px;color:#c3cad2}
form{background:#12161b;border:1px solid #1e242b;border-radius:14px;padding:18px}
label{display:block;font-size:13px;color:#9aa5b1;margin:0 0 6px}
textarea,input{width:100%;background:#0b0d10;border:1px solid #2a323b;border-radius:9px;color:#e8eaed;padding:11px;font:inherit}
textarea{min-height:90px}button{margin-top:14px;background:#f0b429;color:#161a1f;border:0;border-radius:9px;padding:12px 20px;font-weight:700;cursor:pointer}
pre{white-space:pre-wrap;background:#0b0d10;border:1px solid #2a323b;border-radius:10px;padding:14px;margin-top:16px;font-size:13.5px;display:none}
.m{font-size:12.5px;color:#7c8794;margin-top:10px}a{color:#f0b429}
</style></head><body><div class="w">
<div class="k">Fábrica de ventas · Costa Rica</div>
<h1>Vídeo que vende, <em>producido en la nube</em></h1>
<p class="s">Spots, reels verticales, institucionales, stop-motion y lip-sync. Cotización con rango real en segundos y una llamada de 15 minutos para cerrarlo con una persona.</p>
<div class="g">
<div class="c"><b>1 · Cotiza</b><span>Base, urgencia, extras y volumen. Nunca inventa cifras.</span></div>
<div class="c"><b>2 · Rango</b><span>±12 % y fecha de entrega.</span></div>
<div class="c"><b>3 · Llamada</b><span>15 minutos, referencias y alcance.</span></div>
<div class="c"><b>4 · Entrega</b><span>Master 1080p, verticales, subtítulos.</span></div>
</div>
<form id="f"><label for="m">¿Qué necesitas producir?</label>
<textarea id="m" placeholder="Ej: 5 reels verticales de 30 segundos para TikTok con subtítulos, en 6 días"></textarea>
<label for="c" style="margin-top:12px">Contacto (WhatsApp o email)</label><input id="c" placeholder="opcional">
<button id="b" type="submit">Cotizar</button><pre id="o"></pre><div class="m" id="mt"></div></form>
<p class="m">API: <code>${base}/cotizar</code> · estado: <a href="${base}/salud">salud</a><br>Precios estimados, no ofertas vinculantes.</p>
</div><script>
const f=document.getElementById('f'),o=document.getElementById('o'),mt=document.getElementById('mt'),b=document.getElementById('b');
f.addEventListener('submit',async(e)=>{e.preventDefault();const m=document.getElementById('m').value.trim();
if(!m){o.style.display='block';o.textContent='Escribe qué necesitas.';return}
b.disabled=true;o.style.display='block';o.textContent='Calculando...';mt.textContent='';
try{const r=await fetch('${base}/cotizar',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({mensaje:m,contacto:document.getElementById('c').value||null,canal:'web'})});
const j=await r.json();if(!r.ok){o.textContent='Error: '+(j.error||r.status);return}
o.textContent=j.respuesta||'(sin respuesta)';
mt.textContent='Acción: '+j.accion+' · redacción: '+j.fuente_redaccion+' · lead: '+(j.lead_guardado&&j.lead_guardado.ok?'guardado':'no guardado');
}catch(err){o.textContent='Error de red: '+err}finally{b.disabled=false}});
</script></body></html>`;

const json = (o, st) => new Response(JSON.stringify(o, null, 2), {
  status: st || 200,
  headers: { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" },
});

Deno.serve(async (req) => {
  const url = new URL(req.url);
  const segs = url.pathname.split("/").filter(Boolean);
  const tail = segs.length ? segs[segs.length - 1] : "";
  const esRaiz = url.pathname === "/" || url.pathname.endsWith("/bot") || url.pathname.endsWith("/bot/");
  const base = esRaiz ? url.pathname.replace(/\/$/, "") : url.pathname.replace(/\/[^/]+$/, "");
  if (req.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" } });
  }
  try {
    if (esRaiz) return new Response(LANDING(base), { headers: { "Content-Type": "text/html; charset=utf-8" } });

    if (tail === "salud") {
      return json({
        ok: true, servicio: "fabrica-ventas / puerta viva", version: "2026-12-14-r3",
        secretos: {
          CF_ACCOUNT_ID: !!Deno.env.get("CF_ACCOUNT_ID"), CF_API_TOKEN: !!Deno.env.get("CF_API_TOKEN"),
          NVIDIA_API_KEY: !!Deno.env.get("NVIDIA_API_KEY"), SERVICE_ROLE: !!SB_KEY,
          TELEGRAM_BOT_TOKEN: !!Deno.env.get("TELEGRAM_BOT_TOKEN"),
          TELEGRAM_SECRET: !!Deno.env.get("TELEGRAM_SECRET"), API_SECRET: !!Deno.env.get("API_SECRET"),
        },
        puertas: {
          web: "viva",
          telegram: Deno.env.get("TELEGRAM_BOT_TOKEN") ? "viva" : "armada, falta token de BotFather",
          whatsapp: "lista, falta token de Meta",
          email: "vía conector Gmail",
        },
        redactor: Deno.env.get("CF_API_TOKEN") ? "cloudflare-workers-ai" : (Deno.env.get("NVIDIA_API_KEY") ? "nvidia-nim" : "plantilla"),
        catalogo: CATALOGO.map((c) => ({ id: c.id, nombre: c.nombre, desde_usd: c.base, dias: c.dias })),
        ts: new Date().toISOString(),
      });
    }

    if (tail === "leads") {
      const sec = Deno.env.get("API_SECRET") || "";
      if (!sec || req.headers.get("x-api-secret") !== sec) return json({ error: "no autorizado" }, 401);
      const r = await fetch(`${SB_URL}/rest/v1/leads?select=*&order=creado.desc&limit=20`, {
        headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}` },
      });
      return json(await r.json(), r.status);
    }

    if (tail === "cotizar") {
      if (req.method !== "POST") return json({ error: "usa POST" }, 405);
      let body = {};
      try { body = await req.json(); } catch (_e) { body = {}; }
      const mensaje = (body.mensaje || body.message || body.text || "").toString();
      if (!mensaje.trim()) return json({ error: "falta mensaje" }, 400);
      const out = await procesar(mensaje, body.canal || "web", { contacto: body.contacto, nombre: body.nombre });
      return json({
        ok: true, accion: out.r.accion, motivo: out.r.motivo, respuesta: out.r.borrador,
        cotizacion: out.r.cotizacion, fuente_redaccion: out.r.fuente, lead_guardado: out.lead,
        ts: new Date().toISOString(),
      });
    }

    if (tail === "telegram") {
      if (req.method !== "POST") return json({ ok: true, info: "webhook Telegram (POST)" });
      const sec = Deno.env.get("TELEGRAM_SECRET");
      if (sec && req.headers.get("x-telegram-bot-api-secret-token") !== sec) return json({ error: "secret inválido" }, 401);
      let upd = {};
      try { upd = await req.json(); } catch (_e) { upd = {}; }
      const msg = upd.message || upd.edited_message;
      if (!msg || !msg.text) return json({ ok: true, ignorado: "sin texto" });
      const chatId = msg.chat && msg.chat.id;
      const out = await procesar(msg.text, "telegram", {
        contacto: String(chatId),
        nombre: (msg.from && (msg.from.first_name || msg.from.username)) || null,
        raw: { update_id: upd.update_id },
      });
      let respuesta = out.r.borrador || "Recibido. Te contacta una persona del equipo en breve.";
      if (out.r.accion === "escalar") respuesta = "Siento el problema. Ya lo escalé a una persona del equipo; te escribimos hoy mismo.";
      const sobre = { chat_id: chatId, text: respuesta, disable_web_page_preview: true };
      let envio = { enviado: false, motivo: "falta TELEGRAM_BOT_TOKEN" };
      const tok = Deno.env.get("TELEGRAM_BOT_TOKEN");
      if (tok) {
        try {
          const t = await fetch(`https://api.telegram.org/bot${tok}/sendMessage`, {
            method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(sobre),
          });
          const j = await t.json();
          envio = { enviado: !!j.ok, status: t.status, detalle: j.ok ? "ok" : JSON.stringify(j).slice(0, 300) };
        } catch (e) { envio = { enviado: false, motivo: String(e).slice(0, 200) }; }
      }
      return json({ ok: true, accion: out.r.accion, chat_id: chatId, respuesta, envio, lead_guardado: out.lead });
    }

    return json({ error: "ruta no encontrada", path: url.pathname, tail, rutas: ["/", "/salud", "/cotizar", "/telegram", "/leads"] }, 404);
  } catch (e) {
    return json({ error: String(e) }, 500);
  }
});
