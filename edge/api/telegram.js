const { interpretar, registrarLead } = require('../nucleo.js');

/**
 * Puerta Telegram. Dos modos:
 *  - Sin TELEGRAM_BOT_TOKEN: valida el webhook y devuelve el sobre exacto que se enviaría (dry-run).
 *  - Con TELEGRAM_BOT_TOKEN: responde de verdad al chat por la Bot API.
 * Seguridad: si TELEGRAM_SECRET está definido, exige la cabecera X-Telegram-Bot-Api-Secret-Token.
 * Registra el chat_id la primera vez para poder avisar de leads sin que el cliente escriba otra vez.
 */
module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(200).json({ ok: true, info: 'webhook Telegram (POST)' });

  if (process.env.TELEGRAM_SECRET) {
    const got = req.headers['x-telegram-bot-api-secret-token'];
    if (got !== process.env.TELEGRAM_SECRET) return res.status(401).json({ error: 'secret inválido' });
  }

  let upd = req.body;
  if (typeof upd === 'string') { try { upd = JSON.parse(upd); } catch (e) { upd = {}; } }
  const msg = (upd && upd.message) || (upd && upd.edited_message) || null;
  if (!msg || !msg.text) return res.status(200).json({ ok: true, ignorado: 'sin texto' });

  const chatId = msg.chat && msg.chat.id;
  const texto = msg.text;
  const nombre = (msg.from && (msg.from.first_name || msg.from.username)) || 'cliente';

  const r = await interpretar(texto, process.env);
  const lead = await registrarLead(process.env, {
    canal: 'telegram', mensaje: texto, contacto: String(chatId), nombre,
    servicio: r.cotizacion ? r.cotizacion.servicio_id : null,
    total_usd: r.cotizacion ? r.cotizacion.total_usd : null,
    rango_min: r.cotizacion ? r.cotizacion.rango_usd[0] : null,
    rango_max: r.cotizacion ? r.cotizacion.rango_usd[1] : null,
    accion: r.accion,
  });

  let respuesta = r.borrador || 'Recibido. Te contacta una persona del equipo en breve.';
  if (r.accion === 'escalar') {
    respuesta = 'Siento el problema. Ya lo escalé a una persona del equipo; te escribimos hoy mismo.';
  }

  const sobre = { chat_id: chatId, text: respuesta, disable_web_page_preview: true };
  let envio = { enviado: false, motivo: 'falta TELEGRAM_BOT_TOKEN' };
  if (process.env.TELEGRAM_BOT_TOKEN) {
    try {
      const t = await fetch(`https://api.telegram.org/bot${process.env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(sobre),
      });
      const j = await t.json();
      envio = { enviado: !!j.ok, status: t.status, detalle: j.ok ? 'ok' : JSON.stringify(j).slice(0, 300) };
    } catch (e) { envio = { enviado: false, motivo: String(e).slice(0, 200) }; }
  }

  return res.status(200).json({ ok: true, accion: r.accion, chat_id: chatId, respuesta, envio, lead_guardado: lead });
};
