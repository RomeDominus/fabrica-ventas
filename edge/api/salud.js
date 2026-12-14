const { CATALOGO } = require('../nucleo.js');

module.exports = (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const flags = {
    NVIDIA_API_KEY: !!process.env.NVIDIA_API_KEY,
    SUPABASE_URL: !!process.env.SUPABASE_URL,
    SUPABASE_SERVICE_KEY: !!process.env.SUPABASE_SERVICE_KEY,
    TELEGRAM_BOT_TOKEN: !!process.env.TELEGRAM_BOT_TOKEN,
    TELEGRAM_SECRET: !!process.env.TELEGRAM_SECRET,
  };
  const puertas = {
    web: true,
    telegram: flags.TELEGRAM_BOT_TOKEN ? 'armada (token puesto)' : 'lista, falta token de BotFather',
    whatsapp: 'lista, falta token de Meta',
    email: 'via conector Gmail',
  };
  return res.status(200).json({
    ok: true,
    servicio: 'fabrica-ventas / puerta viva',
    version: '2026-12-14',
    puertas,
    secretos: flags,
    catalogo: CATALOGO.map((c) => ({ id: c.id, nombre: c.nombre, desde_usd: c.base, dias: c.dias })),
    endpoints: { cotizar: 'POST /api/cotizar', telegram: 'POST /api/telegram', salud: 'GET /api/salud' },
    ts: new Date().toISOString(),
  });
};
