"""Collecte des événements « listing ailleurs » avec leur heure exacte (API publiques officielles) :
 - OKX : annonces de nouveaux listings (heure de publication), api v5 support/announcements
 - Coinbase : première minute de cotation de chaque paire -USD (api.exchange.coinbase.com)
 - Upbit : première minute de cotation de chaque paire KRW- (api.upbit.com)
On ne garde que les cryptos qui ont DÉJÀ un contrat perpétuel Binance (donc tradables à levier
sur MoonX/BYDFi au moment de l'événement ; vérifié plus tard avec les bougies).
Usage : python collecte.py DOSSIER (perps.txt doit y être)"""
import json, re, sys, time, subprocess, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def get(u):
    for _ in range(4):
        r = subprocess.run(["curl", "-s", "-m", "30", u], capture_output=True, text=True).stdout
        try:
            return json.loads(r)
        except Exception:
            time.sleep(2)
    return None

def perp_de(base, perps):
    for s in (base + "USDT", "1000" + base + "USDT"):
        if s in perps:
            return s
    return None

def okx(perps):
    out = []; page = 1
    while True:
        d = get(f"https://www.okx.com/api/v5/support/announcements?annType=announcements-new-listings&page={page}")
        det = d["data"][0]["details"] if d and d.get("data") else []
        for x in det:
            m = re.search(r"(?:list|launch)\s+([A-Z0-9]{2,12})(?:\s*\(|/|\s)", x["title"])
            if m and "perpetual" not in x["title"].lower() and perp_de(m.group(1), perps):
                out.append(dict(source="okx", base=m.group(1), perp=perp_de(m.group(1), perps), t=int(x["pTime"]) // 1000, titre=x["title"]))
        if not det or page >= int(d["data"][0].get("totalPage") or 0):
            break
        page += 1; time.sleep(0.3)
    return out

def premiere_minute_coinbase(pid):
    # jour : on remonte par fenêtres de 300 jours
    debut = None; fin = dt.datetime(2026, 12, 14)
    while True:
        st = fin - dt.timedelta(days=299)
        c = get(f"https://api.exchange.coinbase.com/products/{pid}/candles?granularity=86400&start={st:%Y-%m-%dT00:00:00Z}&end={fin:%Y-%m-%dT00:00:00Z}")
        time.sleep(0.15)
        if not c or not isinstance(c, list) or len(c) == 0:
            break
        debut = min(x[0] for x in c)
        if len(c) < 280 or st < dt.datetime(2020, 6, 1):
            break
        fin = st
    if debut is None or debut < 1609459200:      # avant 2021 : ignoré
        return None
    j = dt.datetime.utcfromtimestamp(debut)
    for h0 in range(0, 24, 5):
        a = j + dt.timedelta(hours=h0); b = a + dt.timedelta(minutes=299)
        c = get(f"https://api.exchange.coinbase.com/products/{pid}/candles?granularity=60&start={a:%Y-%m-%dT%H:%M:00Z}&end={b:%Y-%m-%dT%H:%M:00Z}")
        time.sleep(0.15)
        if c and isinstance(c, list) and len(c):
            return min(x[0] for x in c)
    return debut

def coinbase(perps):
    prods = get("https://api.exchange.coinbase.com/products")
    cand = [(p, perp_de(p["base_currency"], perps)) for p in prods if p["quote_currency"] == "USD"]
    cand = [(p, pp) for p, pp in cand if pp]
    with ThreadPoolExecutor(4) as ex:
        ts = list(ex.map(lambda x: premiere_minute_coinbase(x[0]["id"]), cand))
    return [dict(source="coinbase", base=p["base_currency"], perp=pp, t=int(t), titre=p["id"]) for (p, pp), t in zip(cand, ts) if t]

def premiere_minute_upbit(m):
    to = ""; premier = None
    for _ in range(15):
        c = get(f"https://api.upbit.com/v1/candles/days?market={m}&count=200" + (f"&to={to}" if to else ""))
        time.sleep(0.12)
        if not c or not isinstance(c, list) or len(c) == 0: break
        premier = c[-1]
        if len(c) < 200: break
        to = premier["candle_date_time_utc"] + "Z"
    if not premier: return None
    j = dt.datetime.fromisoformat(premier["candle_date_time_utc"])
    if j < dt.datetime(2021, 1, 1): return None
    fin = j + dt.timedelta(days=1); best = None
    for _ in range(8):
        c = get(f"https://api.upbit.com/v1/candles/minutes/1?market={m}&count=200&to={fin:%Y-%m-%dT%H:%M:%S}Z")
        time.sleep(0.12)
        if not c or not isinstance(c, list) or len(c) == 0: break
        c = [x for x in c if x["candle_date_time_utc"] >= j.isoformat()]
        if not c: break
        best = c[-1]["candle_date_time_utc"]
        fin = dt.datetime.fromisoformat(best)
        if len(c) < 200: break
    return int(dt.datetime.fromisoformat(best).replace(tzinfo=dt.timezone.utc).timestamp()) if best else None

def upbit(perps):
    cand = [(x["market"], x["market"][4:], perp_de(x["market"][4:], perps)) for x in get("https://api.upbit.com/v1/market/all") if x["market"].startswith("KRW-")]
    cand = [c for c in cand if c[2]]
    with ThreadPoolExecutor(4) as ex:
        ts = list(ex.map(lambda c: premiere_minute_upbit(c[0]), cand))
    return [dict(source="upbit", base=b, perp=pp, t=t, titre=m) for (m, b, pp), t in zip(cand, ts) if t]

if __name__ == "__main__":
    d = Path(sys.argv[1]); perps = set(open(d / "perps.txt").read().split())
    noms = sys.argv[2:] or ["okx", "upbit", "coinbase"]
    for nom, f in (("okx", okx), ("upbit", upbit), ("coinbase", coinbase)):
        if nom not in noms: continue
        ev = f(perps); json.dump(ev, open(d / f"ev_{nom}.json", "w"), indent=0)
        print(nom, len(ev), flush=True)
