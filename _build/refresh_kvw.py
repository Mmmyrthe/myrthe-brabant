# -*- coding: utf-8 -*-
"""Snelle verversing (knop op de site): haalt het actuele Klik voor Wonen-aanbod
direct uit hun API, haalt verlopen/verdwenen KvW-woningen weg en voegt nieuwe toe.
Andere woningen blijven staan (die controleert de volledige scan 's ochtends en 's avonds).
Gebruik: python3 _build/refresh_kvw.py  (daarna render.py)"""
import json, os, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = ZoneInfo("Europe/Amsterdam")
API = "https://klikvoorwonen-aanbodapi.zig365.nl/api/v1/actueel-aanbod?limit=200&locale=nl_NL&page=%d"
PLAATSEN = {"Roosendaal", "Etten-Leur", "Breda", "Oudenbosch", "Zevenbergen"}
MAANDEN = ["januari","februari","maart","april","mei","juni","juli","augustus","september","oktober","november","december"]
SENIOR = ("senior", "ouderen", "55+", "65+", "50+", "60+")

def get(page):
    req = urllib.request.Request(API % page, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))

def dt(s):
    if not s: return None
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TZ)
    except Exception: return None

def tekst(d, tijd=False):
    t = "%d %s %d" % (d.day, MAANDEN[d.month-1], d.year)
    return t + (", %02d:%02d" % (d.hour, d.minute) if tijd else "")

def senior(x):
    if (x.get("minimumAge") or 0) >= 50: return True
    bits = [str((x.get("dwellingType") or {}).get("localizedName") or "")]
    for g in x.get("doelgroepen") or []: bits += [str(g.get("code") or ""), str(g.get("localizedNaam") or "")]
    return any(k in " ".join(bits).lower() for k in SENIOR)

def main():
    data, page = [], 0
    while True:
        d = get(page); data += d.get("data") or []
        page += 1
        if page >= (d.get("_metadata") or {}).get("page_count", 1): break
    if not data: sys.exit("Klik voor Wonen-API gaf niets terug")
    vandaag = datetime.now(TZ).date().isoformat()
    nieuw = {}
    for x in data:
        if x.get("rentBuy") != "Huur" or (x.get("model") or {}).get("code") == "woningruil": continue
        if ((x.get("sleepingRoom") or {}).get("amountOfRooms") or 0) < 3: continue
        if (x.get("netRent") or 99999) > 1750: continue
        if (x.get("dwellingType") or {}).get("categorie") != "woning": continue
        if (x.get("city") or {}).get("name") not in PLAATSEN or senior(x): continue
        key = x["urlKey"]
        av, cl, pub = dt(x.get("availableFromDate")), dt(x.get("closingDate")), dt(x.get("publicationDate"))
        note = ["via %s" % ((x.get("corporation") or {}).get("name") or "corporatie")]
        if x.get("minimumHouseholdSize"): note.append("huishouden van minimaal %s personen" % x["minimumHouseholdSize"])
        if (x.get("model") or {}).get("code") == "lotingmodel": note.append("loting")
        note.append("inschrijving bij Klik voor Wonen nodig")
        pics = x.get("pictures") or []
        nieuw[key] = {
            "url": "https://www.klikvoorwonen.nl/aanbod/nu-te-huur/huurwoningen/details/" + key,
            "adres": " ".join(p for p in [x.get("street"), str(x.get("houseNumber") or ""), x.get("houseNumberAddition") or ""] if p).strip(),
            "plaats": x["city"]["name"], "prijs": round(x["netRent"]),
            "sk": x["sleepingRoom"]["amountOfRooms"], "woon": round(x.get("areaDwelling") or 0),
            "soort": ((x.get("dwellingType") or {}).get("localizedName") or "woning").lower(),
            "label": ((x.get("energyLabel") or {}).get("localizedNaam") or "").replace("Energielabel ", ""),
            "bouwjaar": x.get("constructionYear") or "",
            "foto": ("https://www.klikvoorwonen.nl" + pics[0]["uri"]) if pics else "",
            "bronnen": ["Klik voor Wonen"],
            "beschikbaar": tekst(av) if av else (x.get("availableFrom") or ""),
            "beschikbaar_iso": av.date().isoformat() if av else "",
            "deadline": tekst(cl, True) if cl else "", "deadline_iso": cl.date().isoformat() if cl else "",
            "service": round(x.get("serviceCosts") or 0),
            "inkomen": "inkomensgrens geldt (hangt af van huishouden)", "sociaal": True,
            "buiten": "tuin" if x.get("tuin") == 1 else ("balkon" if x.get("balcony") == 1 else ""),
            "aangeboden_sinds": pub.date().isoformat() if pub else "",
            "tijdelijk": False, "tijdelijk_maanden": None, "min_leeftijd": x.get("minimumAge"),
            "note": "; ".join(note), "gecontroleerd": datetime.now(TZ).date().isoformat(),
        }
    lp, sp = os.path.join(HERE, "listings.json"), os.path.join(HERE, "state.json")
    listings, state = json.load(open(lp)), json.load(open(sp))
    uit, weg, toe = [], 0, 0
    for w in listings:
        if "klikvoorwonen" in w["url"]:
            k = w["url"].rstrip("/").split("/")[-1]
            if k in nieuw:
                n = nieuw.pop(k)
                if w.get("pin"): n["pin"] = True
                uit.append(n)
            else:
                weg += 1
                state[k] = {"firstSeen": state.get(k, {}).get("firstSeen", vandaag), "rejected": "niet meer in aanbod Klik voor Wonen (%s)" % vandaag}
        else:
            uit.append(w)
    for k, n in nieuw.items():
        if state.get(k, {}).get("rejected"): continue
        uit.append(n); toe += 1
    json.dump(uit, open(lp, "w"), ensure_ascii=False, indent=1)
    json.dump(state, open(sp, "w"), ensure_ascii=False, indent=1)
    print("Klik voor Wonen: %d nieuw, %d weggehaald" % (toe, weg))

if __name__ == "__main__":
    main()
