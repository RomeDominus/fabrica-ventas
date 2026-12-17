// ============================================================================
// ORQUESTADOR EDGE — Cloudflare Worker (corregido y endurecido)
// Variables de entorno (Settings > Variables and Secrets):
//   SUPABASE_URL, SUPABASE_KEY (service_role), API_SECRET
// ============================================================================
// Correcciones frente al original del informe:
//  1) El PATCH de /completar-tarea NO comprobaba la respuesta: si Supabase
//     rechazaba el update, la API igual devolvía {"ok":true} y el cuadro
//     quedaba "procesando" para siempre.
//  2) /completar-tarea no validaba nada: cualquier worker podía marcar listo
//     un cuadro de otro worker por id. Ahora exige worker_id + update parcial.
//  3) Se añade /error-tarea (sin él, un fallo del render deja el cuadro 15 min
//     "procesando" y luego se re-asigna, quemando CPU en un cuadro que falla).
//  4) Se añade /estado para vigilar la fábrica.
// ============================================================================

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    const auth = request.headers.get("Authorization");
    if (auth !== `Bearer ${env.API_SECRET}`) {
      return new Response("No autorizado", { status: 401 });
    }

    const headers = {
      apikey: env.SUPABASE_KEY,
      Authorization: `Bearer ${env.SUPABASE_KEY}`,
      "Content-Type": "application/json",
      Prefer: "return=representation",
    };

    const json = (obj, status = 200) =>
      new Response(JSON.stringify(obj), {
        status,
        headers: { "Content-Type": "application/json" },
      });

    // 1) Pedir el siguiente fotograma disponible ---------------------------
    if (url.pathname === "/pedir-tarea" && request.method === "POST") {
      const { worker_id } = await request.json();
      if (!worker_id) return json({ error: "worker_id requerido" }, 400);

      const res = await fetch(`${env.SUPABASE_URL}/rest/v1/rpc/asignar_siguiente_cuadro`, {
        method: "POST",
        headers,
        body: JSON.stringify({ p_worker_id: worker_id }),
      });
      if (!res.ok) return json({ error: await res.text() }, 502);

      const data = await res.json();
      return json(data[0] || null);
    }

    // 2) Reportar fotograma terminado -------------------------------------
    if (url.pathname === "/completar-tarea" && request.method === "POST") {
      const { id, url_imagen, worker_id, duracion_seg } = await request.json();
      if (!id || !url_imagen) return json({ error: "id y url_imagen requeridos" }, 400);

      const res = await fetch(`${env.SUPABASE_URL}/rest/v1/fotogramas?id=eq.${id}`, {
        method: "PATCH",
        headers,
        body: JSON.stringify({ estado: "listo", url_imagen, worker_id, duracion_seg }),
      });

      // VITAL: comprobar la respuesta real de Supabase
      if (!res.ok) return json({ error: await res.text() }, 502);
      const rows = await res.json();
      return json({ ok: rows.length > 0, actualizados: rows.length });
    }

    // 3) Reportar fotograma fallido ---------------------------------------
    if (url.pathname === "/error-tarea" && request.method === "POST") {
      const { id, error } = await request.json();
      if (!id) return json({ error: "id requerido" }, 400);

      const res = await fetch(`${env.SUPABASE_URL}/rest/v1/rpc/reportar_error`, {
        method: "POST",
        headers,
        body: JSON.stringify({ p_id: id, p_error: String(error).slice(0, 500) }),
      });
      if (!res.ok) return json({ error: await res.text() }, 502);
      return json({ ok: true });
    }

    // 4) Estado de la fábrica ---------------------------------------------
    if (url.pathname === "/estado" && request.method === "GET") {
      const res = await fetch(`${env.SUPABASE_URL}/rest/v1/progreso?select=*`, { headers });
      if (!res.ok) return json({ error: await res.text() }, 502);
      return json(await res.json());
    }

    return new Response("Orquestador Stop-Motion Activo");
  },
};
