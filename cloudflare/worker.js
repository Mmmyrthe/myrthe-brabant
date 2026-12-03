// Cloudflare Worker "huurscan": start de volledige huurhuis-scan (geplande Claude-taak)
// vanaf de knop op https://myrthe.fereale.nl, zonder dat er een sleutel in de pagina staat.
//
// Instellingen in Cloudflare (Settings → Variables and Secrets):
//   FIRE_URL      (tekst)   de "Fire URL" van de geplande taak
//   ROUTINE_TOKEN (secret)  het token van de geplande taak (sk-ant-oat01-…)
// Binding (Settings → Bindings → KV namespace):
//   SCAN_KV                 een KV-namespace, bv. "huurscan"
//
// Beveiliging: alleen aanroepen vanaf myrthe.fereale.nl, hooguit één scan per 30 minuten
// en maximaal 10 per dag (de taak zelf mag 30 per uur).

const ORIGIN = "https://myrthe.fereale.nl";
const COOLDOWN_MIN = 30;
const MAX_PER_DAG = 10;
const SCAN_DUUR_MIN = 12;

function cors(extra = {}) {
  return { "Access-Control-Allow-Origin": ORIGIN, "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
           "Access-Control-Allow-Headers": "Content-Type", "Vary": "Origin", "Content-Type": "application/json", ...extra };
}
const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: cors() });

async function status(env) {
  const last = Number(await env.SCAN_KV.get("last") || 0);
  const now = Date.now();
  return { last, klaarRond: last ? last + SCAN_DUUR_MIN * 60000 : 0,
           bezig: last && now - last < SCAN_DUUR_MIN * 60000,
           volgendeMogelijk: last ? last + COOLDOWN_MIN * 60000 : 0 };
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, { headers: cors() });
    const origin = req.headers.get("Origin") || "";
    if (origin !== ORIGIN) return json({ ok: false, fout: "niet toegestaan" }, 403);

    if (req.method === "GET") return json({ ok: true, ...(await status(env)) });
    if (req.method !== "POST") return json({ ok: false, fout: "methode" }, 405);

    const now = Date.now();
    const st = await status(env);
    if (st.last && now < st.volgendeMogelijk) {
      return json({ ok: false, reden: "cooldown", ...st }, 429);
    }
    const dag = new Date(now).toISOString().slice(0, 10);
    const teller = Number(await env.SCAN_KV.get("dag:" + dag) || 0);
    if (teller >= MAX_PER_DAG) return json({ ok: false, reden: "dagmax", ...st }, 429);

    const r = await fetch(env.FIRE_URL, {
      method: "POST",
      headers: { "Authorization": "Bearer " + env.ROUTINE_TOKEN, "anthropic-beta": "experimental-cc-routine-2026-04-01",
                 "anthropic-version": "2023-06-01", "Content-Type": "application/json" },
      body: JSON.stringify({ text: "Gestart via de knop Aanbod verversen op de site." }),
    });
    if (!r.ok) return json({ ok: false, reden: "taak", code: r.status }, 502);

    await env.SCAN_KV.put("last", String(now));
    await env.SCAN_KV.put("dag:" + dag, String(teller + 1), { expirationTtl: 172800 });
    return json({ ok: true, gestart: now, klaarRond: now + SCAN_DUUR_MIN * 60000 });
  },
};
