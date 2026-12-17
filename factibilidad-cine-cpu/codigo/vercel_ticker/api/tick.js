// api/tick.js — Ticker de la fábrica + keep-alive de Supabase
//
// Qué hace cada ejecución:
//   1) GET a Supabase (tabla `fotogramas`) → mantiene el proyecto despierto.
//      Un request al día es suficiente: la pausa salta a los 7 días sin actividad.
//   2) Lee la vista `progreso` y deja un resumen en el log de Vercel.
//   3) Si faltan cuadros y estás en modo "worker in-process", opcionalmente
//      dispara tu PC (no configurado por defecto).
//
// Retención del log en Hobby: 1 hora. Para histórico, la fuente de verdad es
// la fila `latido` de Supabase (tabla creada por ticker_schema.sql).
//
// Plan Hobby: solo cron DIARIO (`0 8 * * *`). Cada 5 min requiere Pro o la
// beta "Schedules" (cada 15 min en Hobby, 5 000 ejecuciones/mes).

const SB_URL = process.env.SB_URL;
const SB_KEY = process.env.SB_KEY;
const SB_TABLE = process.env.SB_TABLE || "fotogramas";

export default async function handler(req, res) {
  if (!SB_URL || !SB_KEY) {
    return res.status(500).json({ error: "Faltan SB_URL / SB_KEY en el proyecto" });
  }

  const headers = {
    apikey: SB_KEY,
    Authorization: `Bearer ${SB_KEY}`,
    "Content-Type": "application/json",
    Prefer: "return=minimal",
  };

  const t0 = Date.now();
  const out = { ok: true, ts: new Date().toISOString(), pasos: [] };

  try {
    // 1) Latido: un SELECT barato = actividad real en la BD
    const rPing = await fetch(`${SB_URL}/rest/v1/${SB_TABLE}?select=id&limit=1`, { headers });
    out.pasos.push({ paso: "ping", status: rPing.status, ok: rPing.ok });

    // 2) Progreso
    const rProg = await fetch(`${SB_URL}/rest/v1/progreso?select=*`, { headers });
    if (rProg.ok) out.progreso = await rProg.json();
    out.pasos.push({ paso: "progreso", status: rProg.status, ok: rProg.ok });

    // 3) Registrar el latido en Supabase (histórico del ticker)
    const rLog = await fetch(`${SB_URL}/rest/v1/latido`, {
      method: "POST",
      headers,
      body: JSON.stringify({ fuente: "vercel-cron", detalle: JSON.stringify(out.progreso || []) }),
    });
    out.pasos.push({ paso: "log", status: rLog.status, ok: rLog.ok });

    out.ms = Date.now() - t0;
    console.log("[tick]", JSON.stringify(out));
    return res.status(200).json(out);
  } catch (e) {
    console.error("[tick] error", e);
    return res.status(502).json({ ok: false, error: String(e), ts: out.ts });
  }
}
