// ============================================================================
// ORQUESTADOR — Supabase Edge Function (Deno)
// Sustituye a cloudflare_worker.js para el plan $0: misma lógica, misma cola
// atómica, pero SIN una cuenta más (Cloudflare) ni tokens extra.
//
// URL base: https://<PROJECT_REF>.supabase.co/functions/v1/orquestador
// Rutas:    POST /pedir-tarea · POST /completar-tarea · POST /error-tarea
//           GET  /estado · GET /salud (para UptimeRobot; también hace keep-alive)
//
// Secretos que usa (Supabase → Edge Functions → Secrets):
//   SB_URL            = https://<PROJECT_REF>.supabase.co
//   SB_SERVICE_KEY    = service_role key
//   API_SECRET        = secreto compartido con los workers (Bearer)
// Nota: Supabase PROHÍBE secretos que empiecen por "SUPABASE_", de ahí SB_*.
// ============================================================================

const json = (obj: unknown, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json" },
  });

Deno.serve(async (req: Request) => {
  const url = new URL(req.url);
  // url.pathname = "/orquestador/pedir-tarea"
  const ruta = url.pathname.replace(/^\/orquestador/, "") || "/";

  const SB_URL = Deno.env.get("SB_URL")!;
  const SB_KEY = Deno.env.get("SB_SERVICE_KEY")!;
  const API_SECRET = Deno.env.get("API_SECRET")!;

  // Keep-alive público: no toca datos, pero SÍ hace una petición a la BD.
  // Útil para UptimeRobot (gratis) y para que Supabase no pause a los 7 días.
  if (ruta === "/salud" && req.method === "GET") {
    const r = await fetch(`${SB_URL}/rest/v1/fotogramas?select=id&limit=1`, {
      headers: { apikey: SB_KEY, Authorization: `Bearer ${SB_KEY}` },
    });
    return json({ ok: r.ok, servicio: "fabrica-stopmotion", ts: new Date().toISOString() });
  }

  // Auth Bearer para todo lo demás
  const auth = req.headers.get("Authorization");
  if (auth !== `Bearer ${API_SECRET}`) return new Response("No autorizado", { status: 401 });

  const headers = {
    apikey: SB_KEY,
    Authorization: `Bearer ${SB_KEY}`,
    "Content-Type": "application/json",
    Prefer: "return=representation",
  };

  // 1) Pedir el siguiente fotograma -----------------------------------------
  if (ruta === "/pedir-tarea" && req.method === "POST") {
    const { worker_id } = await req.json();
    if (!worker_id) return json({ error: "worker_id requerido" }, 400);

    const res = await fetch(`${SB_URL}/rest/v1/rpc/asignar_siguiente_cuadro`, {
      method: "POST",
      headers,
      body: JSON.stringify({ p_worker_id: worker_id }),
    });
    if (!res.ok) return json({ error: await res.text() }, 502);

    const data = await res.json();
    return json(data[0] || null);
  }

  // 2) Reportar fotograma terminado ------------------------------------------
  if (ruta === "/completar-tarea" && req.method === "POST") {
    const { id, url_imagen, worker_id, duracion_seg } = await req.json();
    if (!id || !url_imagen) return json({ error: "id y url_imagen requeridos" }, 400);

    const res = await fetch(`${SB_URL}/rest/v1/fotogramas?id=eq.${id}&estado=eq.procesando`, {
      method: "PATCH",
      headers,
      body: JSON.stringify({ estado: "listo", url_imagen, worker_id, duracion_seg }),
    });
    if (!res.ok) return json({ error: await res.text() }, 502);
    const rows = await res.json();
    return json({ ok: rows.length > 0, actualizados: rows.length });
  }

  // 3) Reportar fotograma fallido --------------------------------------------
  if (ruta === "/error-tarea" && req.method === "POST") {
    const { id, error } = await req.json();
    if (!id) return json({ error: "id requerido" }, 400);

    const res = await fetch(`${SB_URL}/rest/v1/rpc/reportar_error`, {
      method: "POST",
      headers,
      body: JSON.stringify({ p_id: id, p_error: String(error).slice(0, 500) }),
    });
    if (!res.ok) return json({ error: await res.text() }, 502);
    return json({ ok: true });
  }

  // 4) Estado de la fábrica --------------------------------------------------
  if (ruta === "/estado" && req.method === "GET") {
    const res = await fetch(`${SB_URL}/rest/v1/progreso?select=*`, { headers });
    if (!res.ok) return json({ error: await res.text() }, 502);
    return json(await res.json());
  }

  return json({
    servicio: "Orquestador Stop-Motion",
    rutas: ["POST /pedir-tarea", "POST /completar-tarea", "POST /error-tarea", "GET /estado", "GET /salud"],
  });
});
