/**
 * Núcleo determinista de la Fábrica de Ventas (puerto 1:1 de nucleo/cotizador.py).
 * Mismas reglas, mismos números: no negocia, siempre da RANGO y ofrece llamada.
 */
const CATALOGO = [
  { id:'spot_publicitario', nombre:'Spot publicitario', unidad:'pieza', base:320, seg:18, dias:10,
    incluye:'guion, storyboard, 1 ronda de cambios, master 1080p, versiones 9:16 y 1:1' },
  { id:'video_institucional', nombre:'Video institucional', unidad:'pieza', base:680, seg:12, dias:14,
    incluye:'entrevistas, b-roll, musica licenciada, subtitulos quemados, master 1080p' },
  { id:'reel_vertical', nombre:'Reel / TikTok vertical', unidad:'pieza', base:140, seg:22, dias:4,
    incluye:'edicion vertical, subtitulos animados, hook en 3 s, 1 ronda' },
  { id:'lip_sync_avatar', nombre:'Lip-sync sobre material existente', unidad:'pieza', base:180, seg:30, dias:5,
    incluye:'sincronizacion de boca, retoque de color, master 1080p' },
  { id:'podcast_audio', nombre:'Podcast (solo audio)', unidad:'episodio', base:95, seg:0.35, dias:3,
    incluye:'mezcla, reduccion de ruido, nivelacion a -16 LUFS' },
  { id:'foto_producto', nombre:'Fotografia de producto', unidad:'sesion', base:260, seg:0, dias:5,
    incluye:'12 fotos retocadas, fondo blanco + ambiente' },
  { id:'animacion_stopmotion', nombre:'Animacion stop-motion / motion graphics', unidad:'pieza', base:420, seg:26, dias:12,
    incluye:'storyboard, animacion, diseno sonoro' },
  { id:'paquete_mensual', nombre:'Paquete mensual de contenido', unidad:'mes', base:900, seg:0, dias:30,
    incluye:'8 piezas, calendario editorial, 2 rondas por pieza' },
];

const EXTRAS = { subtitulos:[0.05,1], locucion_ia:[0.08,1], locucion_humana:[0.18,2],
  musica_licenciada:[0.06,0], versiones_verticales:[0.12,1], drone:[0.15,2],
  actor_o_modelo:[0.25,3], retoque_avanzado:[0.10,2] };
const RECARGO_PLAZO = [[3,0.60],[5,0.40],[7,0.25],[10,0.10]];
const DESCUENTO_VOLUMEN = [[6,0.15],[3,0.10],[2,0.05]];
const MARGEN_RANGO = 0.12;

const norm = (t) => (t||'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'')
  .replace(/[-_/]/g,' ').replace(/\s+/g,' ').trim();

const SINONIMOS = {
  spot_publicitario:['spot','comercial','anuncio','publicidad','tv'],
  video_institucional:['institucional','corporativo','empresa','entrevista'],
  reel_vertical:['reel','tiktok','vertical','instagram','shorts'],
  lip_sync_avatar:['lip sync','lipsync','sincroniz','boca','avatar','hablar'],
  podcast_audio:['podcast','audio','episodio','locucion'],
  foto_producto:['foto','fotografia','producto','catalogo','sesion'],
  animacion_stopmotion:['stop motion','stopmotion','animacion','motion','cuadro a cuadro'],
  paquete_mensual:['paquete','mensual','mensualidad','retainer'],
};
const EXTRA_SINONIMOS = {
  subtitulos:['subtitulo','subtitulado'],
  locucion_ia:['voz ia','voz artificial','tts'],
  locucion_humana:['locucion','voz humana','narrador'],
  musica_licenciada:['musica'],
  versiones_verticales:['version vertical','adaptacion','formatos'],
  drone:['drone','aereo'],
  actor_o_modelo:['actor','actriz','modelo','talento'],
  retoque_avanzado:['retoque','vfx','composicion'],
};

function detectarServicio(texto) {
  const t = norm(texto);
  let mejor = null, puntos = 0;
  for (const [id, palabras] of Object.entries(SINONIMOS)) {
    const p = palabras.filter((w) => t.includes(w)).length;
    if (p > puntos) { puntos = p; mejor = id; }
  }
  return mejor;
}

function detectarExtras(texto) {
  const t = norm(texto);
  return Object.entries(EXTRA_SINONIMOS)
    .filter(([, ws]) => ws.some((w) => t.includes(w))).map(([k]) => k);
}

function detectarNumeros(texto) {
  const t = norm(texto);
  const dur = t.match(/(\d+(?:[.,]\d+)?)\s*(seg|segundo|min|minuto)/);
  let duracion_s = 0;
  if (dur) {
    const v = parseFloat(dur[1].replace(',', '.'));
    duracion_s = /min/.test(dur[2]) ? v * 60 : v;
  }
  const pl = t.match(/(\d+)\s*(dias|dia)/);
  const plazo = pl ? parseInt(pl[1], 10) : null;
  const cant = t.match(/(\d+)\s*(piezas|videos|reels|spots|episodios)/);
  const cantidad = cant ? parseInt(cant[1], 10) : 1;
  return { duracion_s, plazo, cantidad };
}

function cotizar(servicio, { cantidad = 1, duracion_s = 0, extras = [], plazo_dias = null } = {}) {
  cantidad = Math.max(1, parseInt(cantidad, 10) || 1);
  const desconocidos = extras.filter((e) => !(e in EXTRAS));
  const precioLineal = servicio.base + servicio.seg * Math.max(duracion_s, 0);
  const subtotal = +(precioLineal * cantidad).toFixed(2);
  const recargos = {}, descuentos = {};
  let dias = 0;
  for (const e of extras) {
    if (e in EXTRAS) { const [f, d] = EXTRAS[e]; recargos[e] = +(subtotal * f).toFixed(2); dias += d; }
  }
  if (plazo_dias != null) {
    for (const [lim, f] of RECARGO_PLAZO) {
      if (plazo_dias < lim) { recargos[`urgencia ${plazo_dias}d`] = +(subtotal * f).toFixed(2); break; }
    }
  }
  let fv = 0, motivoVol = '';
  for (const [min, f] of DESCUENTO_VOLUMEN) if (cantidad >= min) { fv = f; motivoVol = `volumen ${cantidad} piezas`; break; }
  const baseDesc = subtotal + Object.values(recargos).reduce((a, b) => a + b, 0);
  if (fv) descuentos[motivoVol] = +(baseDesc * fv).toFixed(2);
  const total = +(baseDesc - Object.values(descuentos).reduce((a, b) => a + b, 0)).toFixed(2);
  dias += servicio.dias;
  const supuestos = [], avisos = [];
  if (duracion_s <= 0 && servicio.seg > 0) supuestos.push('duración no indicada: se cotizó solo la base');
  if (servicio.unidad === 'mes') supuestos.push('precio mensual, sin permanencia');
  if (desconocidos.length) avisos.push(`extras no reconocidos: ${desconocidos.join(', ')}`);
  if (total < 150) avisos.push('ticket bajo: valorar si compensa producción');
  if (plazo_dias != null && plazo_dias < servicio.dias)
    avisos.push(`plazo pedido (${plazo_dias}d) es menor que el de producción (${servicio.dias}d): requiere aprobación de producción`);
  return { servicio: servicio.nombre, servicio_id: servicio.id, cantidad, duracion_s, extras,
    subtotal, recargos, descuentos, total_usd: total,
    rango_usd: [Math.round(total * (1 - MARGEN_RANGO)), Math.round(total * (1 + MARGEN_RANGO))],
    dias_estimados: dias, supuestos, avisos };
}

function redactar(c) {
  const lineas = [`${c.cantidad} × ${c.servicio}: ${c.subtotal.toFixed(0)} USD`];
  for (const [k, v] of Object.entries(c.recargos)) lineas.push(`  + ${k}: +${v.toFixed(0)} USD`);
  for (const [k, v] of Object.entries(c.descuentos)) lineas.push(`  − ${k}: −${v.toFixed(0)} USD`);
  lineas.push(`TOTAL estimado: ${c.total_usd.toFixed(0)} USD (rango ${c.rango_usd[0]}–${c.rango_usd[1]})`);
  lineas.push(`Entrega estimada: ${c.dias_estimados} días`);
  return lineas.join('\n');
}

const PLANTILLA = (c) =>
  `${redactar(c)}\n\nEl rango depende del alcance final; no es un precio cerrado. ` +
  `¿Te va bien una llamada de 15 min para cerrarlo y ver referencias?`;

const QUEJA = ['queja','reclamo','pesimo','horrible','estafa','demora','no funciona','devolucion','cancelar'];

async function interpretar(texto, env = {}) {
  const t = norm(texto);
  if (QUEJA.some((w) => t.includes(w))) {
    return { accion: 'escalar', motivo: 'mensaje de queja/riesgo', borrador: null, cotizacion: null, fuente: 'regla' };
  }
  const id = detectarServicio(texto);
  if (!id) {
    return { accion: 'pedir_info', motivo: 'no se detectó servicio',
      borrador: 'Con gusto. ¿Qué necesitas: spot, reel vertical, video institucional, podcast, foto de producto, stop-motion o lip-sync? Y el formato/duración aproximada.',
      cotizacion: null, fuente: 'regla' };
  }
  const servicio = CATALOGO.find((s) => s.id === id);
  const { duracion_s, plazo, cantidad } = detectarNumeros(texto);
  const extras = detectarExtras(texto);
  const c = cotizar(servicio, { cantidad, duracion_s, extras, plazo_dias: plazo });
  let borrador = PLANTILLA(c);
  let fuente = 'plantilla';
  if (env.NVIDIA_API_KEY) {
    try {
      const r = await fetch('https://integrate.api.nvidia.com/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${env.NVIDIA_API_KEY}` },
        body: JSON.stringify({ model: 'meta/llama-3.1-8b-instruct', temperature: 0.4, max_tokens: 260,
          messages: [
            { role: 'system', content: 'Eres el asistente comercial de una productora audiovisual en Costa Rica. Reescribe el borrador en espanol neutro, calido y breve (max 90 palabras). REGLAS: nunca cambies cifras ni el rango; nunca cierres precio; termina ofreciendo una llamada de 15 minutos.' },
            { role: 'user', content: `Mensaje del cliente: ${texto}\n\nBorrador con las cifras correctas:\n${borrador}` },
          ] }),
      });
      if (r.ok) {
        const j = await r.json();
        const txt = j.choices?.[0]?.message?.content;
        if (txt && /\d/.test(txt)) { borrador = txt.trim(); fuente = 'nim:llama-3.1-8b'; }
      }
    } catch (e) { /* silencioso: la plantilla ya es válida */ }
  }
  return { accion: 'cotizar', motivo: `servicio detectado: ${servicio.id}`, borrador, cotizacion: c, fuente };
}

async function registrarLead(env, fila) {
  if (!env.SUPABASE_URL || !env.SUPABASE_SERVICE_KEY) return { ok:false, motivo:'sin credenciales' };
  try {
    const r = await fetch(`${env.SUPABASE_URL}/rest/v1/leads`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', apikey: env.SUPABASE_SERVICE_KEY,
        Authorization: `Bearer ${env.SUPABASE_SERVICE_KEY}`, Prefer: 'return=minimal' },
      body: JSON.stringify(fila),
    });
    return { ok: r.ok, status: r.status, detalle: r.ok ? 'insertado' : (await r.text()).slice(0, 300) };
  } catch (e) { return { ok:false, motivo:String(e).slice(0,200) }; }
}

module.exports = { CATALOGO, EXTRAS, cotizar, redactar, interpretar, registrarLead, norm, detectarServicio, detectarNumeros, detectarExtras };
