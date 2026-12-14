const { interpretar, registrarLead } = require('../nucleo.js');

module.exports = async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') return res.status(204).end();
  if (req.method !== 'POST') return res.status(405).json({ error: 'usa POST' });

  let cuerpo = req.body;
  if (typeof cuerpo === 'string') { try { cuerpo = JSON.parse(cuerpo); } catch (e) { cuerpo = { mensaje: cuerpo }; } }
  const mensaje = (cuerpo && (cuerpo.mensaje || cuerpo.message || cuerpo.text)) || '';
  const canal = (cuerpo && cuerpo.canal) || 'web';
  if (!mensaje.trim()) return res.status(400).json({ error: 'falta "mensaje"' });

  const r = await interpretar(mensaje, process.env);
  const lead = await registrarLead(process.env, {
    canal, mensaje,
    contacto: (cuerpo && cuerpo.contacto) || null,
    servicio: r.cotizacion ? r.cotizacion.servicio_id : null,
    total_usd: r.cotizacion ? r.cotizacion.total_usd : null,
    rango_min: r.cotizacion ? r.cotizacion.rango_usd[0] : null,
    rango_max: r.cotizacion ? r.cotizacion.rango_usd[1] : null,
    accion: r.accion,
  });

  return res.status(200).json({
    ok: true,
    accion: r.accion,
    motivo: r.motivo,
    respuesta: r.borrador,
    cotizacion: r.cotizacion,
    fuente_redaccion: r.fuente,
    lead_guardado: lead,
    ts: new Date().toISOString(),
  });
};
