# -*- coding: utf-8 -*-
"""
Huurhuis-tracker West-Brabant. Bouwt ../index.html (= brabant/index.html)
uit listings.json + template.html en houdt state.json bij.
Gebruik: python3 _build/render.py 2026-12-03 "03-12-2026 09:10"

Elk object in listings.json:
  url, adres, plaats, prijs (kale huur p/mnd), sk (slaapkamers), woon (m2),
  soort ("huis"/"appartement"), label, bouwjaar, foto, bronnen [..],
  beschikbaar (tekst, bv. "1 januari 2027"), beschikbaar_iso ("2027-01-01"),
  deadline (tekst), deadline_iso, service (servicekosten, getal),
  inkomen (tekst), sociaal (true/false), buiten (tuin/balkon tekst, mag leeg),
  note (korte opmerking), pin (favoriet),
  tijdelijk (true/false), tijdelijk_maanden (getal of null),
  aangeboden_sinds (YYYY-MM-DD: sinds wanneer de aanbieder hem aanbiedt; leeg = onbekend,
  dan toont de site de datum waarop wij hem voor het eerst vonden)
"""
import json, statistics, sys, os, html

MAX_HUUR = 1750  # maximum huur (Myrthe, 03-12-2026)
MIN_SK = 3
# Alles tot MAX_BIJNA staat in één lijst "Aangeboden huizen" (geen splitsing op prijs, Myrthe 03-12-2026): 3+ slaapkamers, huur tussen MAX_HUUR en MAX_BIJNA — apart getoond.
# Minder dan 3 slaapkamers wordt NOOIT getoond (Myrthe, 03-12-2026).
MAX_BIJNA = 1750
# Tijdelijke huur: korter dan 12 maanden niet tonen; 12+ maanden onderaan.
# Antikraak en ad-hoc-verhuur nooit tonen.
# Nooit seniorenwoningen (Myrthe, 03-12-2026)
SENIOR = ("senior", "55+", "55-plus", "50+", "60+", "65+", "ouderen", "leeftijdsgrens", "minimumleeftijd")
# Alleen deze plaatsen (Myrthe, 03-12-2026). Omliggende dorpen niet.
PLAATSEN = {"breda", "roosendaal", "etten-leur", "oudenbosch", "zevenbergen"}
VERBODEN = ("antikraak", "anti-kraak", "anti kraak", "ad hoc", "ad-hoc", "adhoc")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCAN_DATE = sys.argv[1] if len(sys.argv) > 1 else "onbekend"
def _nl(d):
    try: y, m, day = d.split("-"); return "%s-%s-%s" % (day, m, y)
    except Exception: return d
UPDATED = sys.argv[2] if len(sys.argv) > 2 else _nl(SCAN_DATE)

def rd(p, default):
    try: return json.load(open(os.path.join(HERE, p)))
    except FileNotFoundError: return default

listings = rd("listings.json", [])
# Sites die oplichting zijn: woningen met zo'n url of bron worden nooit getoond
BLACKLIST = [s.lower() for s in rd("blacklist.json", [])]
state = rd("state.json", {})
def fid(url): return url.rstrip("/").split("/")[-1] or url
def esc(v): return html.escape(str(v), quote=True) if v not in (None, "") else ""

def label_pts(l):
    if not l: return 4
    if l.startswith("A"): return 8
    return {"B":6,"C":4,"D":2,"E":1}.get(l, 0)

CONTROLE_DAGEN = 3  # zonder controle bij de aanbieder in de laatste 3 dagen: niet tonen
def _recent(iso):
    from datetime import date
    try:
        ref = date.fromisoformat(SCAN_DATE) if len(SCAN_DATE) == 10 else date.today()
        return 0 <= (ref - date.fromisoformat(iso[:10])).days <= CONTROLE_DAGEN
    except Exception:
        return False

def is_kvw(w):
    return any("klik voor wonen" in (b or "").lower() for b in (w.get("bronnen") or [])) or "klikvoorwonen" in w["url"]

def score(w):
    s = 35
    if is_kvw(w): s -= 15   # Klik voor Wonen: vaak per direct, zij zoekt vanaf januari
    s += max(0, min(15, round((MAX_HUUR - w["prijs"]) / 1000 * 15)))   # goedkoper = beter
    sk = w["sk"]; s += 0 if sk <= 3 else 5 if sk == 4 else 8
    woon = w.get("woon") or 0; s += 10 if woon >= 120 else 7 if woon >= 100 else 4 if woon >= 85 else 1
    s += label_pts(w.get("label"))
    s += 4 if w.get("buiten") else 0
    b = w.get("beschikbaar_iso") or ""
    if "2026-12-15" <= b <= "2027-02-28": s += 5
    return max(0, min(100, s))

items, seen, new_ids, skipped = [], set(), [], []
for w in listings:
    miss = [k for k in ("url", "adres", "plaats", "prijs", "sk") if w.get(k) in (None, "")]
    if miss: skipped.append((w.get("adres") or "?", miss)); continue
    tekst = (w["url"] + " " + " ".join(w.get("bronnen") or []) + " " + (w.get("note") or "")).lower()
    if any(b in tekst for b in BLACKLIST):
        skipped.append((w["adres"], ["oplichting-site"])); continue
    if w["plaats"].strip().lower().replace("etten leur", "etten-leur") not in PLAATSEN:
        skipped.append((w["adres"], ["buiten zoekgebied: " + w["plaats"]])); continue
    if w["sk"] < MIN_SK or w["prijs"] > MAX_BIJNA:
        skipped.append((w["adres"], ["buiten criteria"])); continue
    alltxt = (tekst + " " + (w.get("soort") or "") + " " + w["adres"]).lower()
    if any(v in alltxt for v in SENIOR) or (w.get("min_leeftijd") or 0) >= 50:
        skipped.append((w["adres"], ["seniorenwoning"])); continue
    if any(v in alltxt for v in VERBODEN):
        skipped.append((w["adres"], ["antikraak/ad hoc"])); continue
    # Alleen woningen die recent bij de echte aanbieder zijn gecontroleerd (Myrthe, 03-12-2026).
    if any(v in alltxt for v in ("onder optie", "verhuurd onder voorbehoud", "niet meer beschikbaar")) or (w.get("status") or "").lower() not in ("", "beschikbaar", "te huur"):
        skipped.append((w["adres"], ["onder optie of verhuurd"])); continue
    gc = w.get("gecontroleerd") or ""
    if not gc or not _recent(gc):
        skipped.append((w["adres"], ["niet recent gecontroleerd bij de aanbieder (%s)" % (gc or "nooit")])); continue
    tijdelijk = bool(w.get("tijdelijk"))
    if tijdelijk and (w.get("tijdelijk_maanden") or 0) < 12:
        skipped.append((w["adres"], ["tijdelijk korter dan 1 jaar of duur onbekend"])); continue
    i = fid(w["url"])
    if i in seen: continue
    seen.add(i)
    first = state.get(i, {}).get("firstSeen")
    if first is None: first = SCAN_DATE; new_ids.append(i)
    items.append({
        "id": i, "adres": esc(w["adres"]), "plaats": esc(w["plaats"]), "prijs": w["prijs"],
        "sk": w["sk"], "woon": w.get("woon") or 0, "soort": esc(w.get("soort") or "woning"),
        "label": esc(w.get("label")) or "–", "bouwjaar": esc(w.get("bouwjaar")), "url": esc(w["url"]),
        "foto": esc(w.get("foto")), "bronnen": [esc(b) for b in (w.get("bronnen") or [])],
        "beschikbaar": esc(w.get("beschikbaar")), "deadline": esc(w.get("deadline")),
        "deadlineIso": esc(w.get("deadline_iso")), "service": w.get("service") or 0,
        "inkomen": esc(w.get("inkomen")), "sociaal": bool(w.get("sociaal")),
        "note": esc(w.get("note") or w.get("buiten")), "pin": bool(w.get("pin")),
        "bijna": w["sk"] < MIN_SK or w["prijs"] > MAX_HUUR, "tijdelijk": tijdelijk, "tijdelijkMnd": w.get("tijdelijk_maanden") or 0,
        "kvw": is_kvw(w), "score": score(w), "gecontroleerd": esc(w.get("gecontroleerd") or ""),
        "firstSeen": first, "status": "nieuw" if i in new_ids else "actueel",
        "aangeboden": esc((w.get("aangeboden_sinds") or "")[:10]),
    })
items.sort(key=lambda x: (not x["pin"], x["tijdelijk"], -x["score"]))

newstate = {i: e for i, e in state.items() if e.get("rejected")}
for it in items: newstate[it["id"]] = {"firstSeen": it["firstSeen"]}
json.dump(newstate, open(os.path.join(HERE, "state.json"), "w"), ensure_ascii=False, indent=1)

binnen = [x for x in items if not x["bijna"]]
data_js = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
out = (open(os.path.join(HERE, "template.html")).read()
       .replace("__NT__", str(len(items))).replace("__UPDATED__", UPDATED)
       .replace("__DATA__", data_js))
open(os.path.join(ROOT, "index.html"), "w").write(out)
print("Gerenderd: %d huurwoningen, %s" % (len(items), "%d nieuw" % len(new_ids) if new_ids else "geen nieuwe"))
for a, m in skipped: print("  OVERGESLAGEN (%s): %s" % (", ".join(m), a))
for it in items:
    if it["id"] in new_ids:
        print("  NIEUW: %s, %s · € %s/mnd · %d slk · score %d · %s" % (it["adres"], it["plaats"], it["prijs"], it["sk"], it["score"], it["url"]))
