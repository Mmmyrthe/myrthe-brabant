// Firebase-functie "huurscan": start de volledige huurhuis-scan (geplande Claude-taak)
// vanaf de knop op https://myrthe.fereale.nl. Het token staat als geheim in Firebase,
// nooit in de pagina. Alleen vanaf myrthe.fereale.nl, hooguit één scan per 30 minuten
// en maximaal 10 per dag. Instellen:
//   firebase functions:secrets:set ROUTINE_TOKEN   (token van de geplande taak)
//   firebase functions:secrets:set FIRE_URL        (Fire URL van de geplande taak)
const { onRequest } = require("firebase-functions/v2/https");
const { defineSecret } = require("firebase-functions/params");
const admin = require("firebase-admin");

admin.initializeApp();
const ROUTINE_TOKEN = defineSecret("ROUTINE_TOKEN");
const FIRE_URL = defineSecret("FIRE_URL");

const ORIGIN = "https://myrthe.fereale.nl";
const COOLDOWN_MIN = 30, MAX_PER_DAG = 10, SCAN_DUUR_MIN = 12;

function statusVan(last) {
  const now = Date.now();
  return { last, klaarRond: last ? last + SCAN_DUUR_MIN * 60000 : 0,
           bezig: !!last && now - last < SCAN_DUUR_MIN * 60000,
           volgendeMogelijk: last ? last + COOLDOWN_MIN * 60000 : 0 };
}

exports.huurscan = onRequest(
  { region: "europe-west1", secrets: [ROUTINE_TOKEN, FIRE_URL], maxInstances: 2, cors: false },
  async (req, res) => {
    res.set("Access-Control-Allow-Origin", ORIGIN);
    res.set("Vary", "Origin");
    res.set("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
    res.set("Access-Control-Allow-Headers", "Content-Type");
    if (req.method === "OPTIONS") return res.status(204).send("");
    if ((req.get("Origin") || "") !== ORIGIN) return res.status(403).json({ ok: false, fout: "niet toegestaan" });

    const ref = admin.firestore().doc("huurscan/status");
    if (req.method === "GET") {
      const snap = await ref.get();
      return res.json({ ok: true, ...statusVan(snap.exists ? snap.get("last") || 0 : 0) });
    }
    if (req.method !== "POST") return res.status(405).json({ ok: false });

    const dag = new Date().toISOString().slice(0, 10);
    let weiger = null, st;
    await admin.firestore().runTransaction(async (tx) => {
      const snap = await tx.get(ref);
      const last = snap.exists ? snap.get("last") || 0 : 0;
      const teller = snap.exists && snap.get("dag") === dag ? snap.get("aantal") || 0 : 0;
      st = statusVan(last);
      if (last && Date.now() < st.volgendeMogelijk) { weiger = "cooldown"; return; }
      if (teller >= MAX_PER_DAG) { weiger = "dagmax"; return; }
      const now = Date.now();
      tx.set(ref, { last: now, dag, aantal: teller + 1 });
      st = statusVan(now);
    });
    if (weiger) return res.status(429).json({ ok: false, reden: weiger, ...st });

    const r = await fetch(FIRE_URL.value().trim(), {
      method: "POST",
      headers: { "Authorization": "Bearer " + ROUTINE_TOKEN.value().trim(),
                 "anthropic-beta": "experimental-cc-routine-2026-04-01",
                 "anthropic-version": "2023-06-01", "Content-Type": "application/json" },
      body: JSON.stringify({ text: "Gestart via de knop Aanbod verversen op de site." }),
    });
    if (!r.ok) { await ref.set({ last: 0 }, { merge: true }); return res.status(502).json({ ok: false, reden: "taak", code: r.status }); }
    return res.json({ ok: true, gestart: st.last, klaarRond: st.klaarRond });
  }
);
