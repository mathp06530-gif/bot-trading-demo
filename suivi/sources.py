"""Prix et ouvertures lus en direct, sur des accès publics. AUCUN ordre n'est envoyé.

Contrats crypto : Bitget, Gate et OKX (Binance refuse les serveurs de GitHub). On prend le contrat le plus échangé.
Indices : prix acheteur/vendeur de Capital.com (lecture seule) ; signal calculé sur les ETF (Yahoo).
"""
import io
import os
import re
import time
import zipfile
from datetime import datetime, timedelta, timezone

import requests

S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0"
MULTIPLES = (("", 1), ("1000", 1000), ("10000", 10000), ("1000000", 1000000), ("1M", 1000000))
BITGET = "https://api.bitget.com/api/v2/mix/market/"
GATE = "https://api.gateio.ws/api/v4/futures/usdt/"
OKX = "https://www.okx.com/api/v5/"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
MIN = 60


class Indisponible(Exception):
    """La source n'a pas répondu correctement : on ne devine jamais un prix."""


def get(url, params=None, essais=3, delai=10):
    for i in range(essais):
        try:
            r = S.get(url, params=params, timeout=delai)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
            if r.status_code in (400, 404):
                break
        except (requests.RequestException, ValueError) as e:
            err = type(e).__name__
        time.sleep(0.5 * (i + 1))
    raise Indisponible(f"{url.split('/')[2]} : {err}")


def _utc(texte):
    return datetime.fromisoformat(texte).replace(tzinfo=timezone.utc).timestamp()


# ---------------------------------------------------------------- marchés ouverts sur les plateformes
def marches(plateforme):
    """Cryptos cotées, même si le premier échange n'a pas encore eu lieu."""
    if plateforme == "Coinbase":
        d = get("https://api.exchange.coinbase.com/products", delai=20)
        r = {x["base_currency"] for x in d if x["quote_currency"] == "USD" and x["status"] != "delisted"}
    else:
        hote = "https://api.upbit.com" if plateforme == "Upbit" else "https://api.bithumb.com"
        r = {x["market"][4:] for x in get(f"{hote}/v1/market/all") if x["market"].startswith("KRW-")}
    if len(r) < 50:  # liste tronquée : tout le reste passerait pour « nouveau » au tour suivant
        raise Indisponible(f"{plateforme} : liste incomplète ({len(r)})")
    return r


def premiere_minute(plateforme, tok):
    """Début (s) de la première minute échangée, None si rien n'a encore été échangé."""
    if plateforme == "Coinbase":
        fin = datetime.now(timezone.utc)
        d = get(f"https://api.exchange.coinbase.com/products/{tok}-USD/candles",
                {"granularity": 60, "start": (fin - timedelta(minutes=290)).isoformat(), "end": fin.isoformat()})
        if not d:
            return None
        t = min(x[0] for x in d)
        vieux = get(f"https://api.exchange.coinbase.com/products/{tok}-USD/candles", {"granularity": 86400})
        jour = min(x[0] for x in vieux) if vieux else t
        return t if t - jour < 86400 else jour
    hote = "https://api.upbit.com" if plateforme == "Upbit" else "https://api.bithumb.com"
    d = get(f"{hote}/v1/candles/minutes/1", {"market": f"KRW-{tok}", "count": 200})
    if not d:
        return None
    t = min(_utc(x["candle_date_time_utc"]) for x in d)
    if len(d) == 200:  # ouvert depuis longtemps : l'heure exacte ne compte plus
        vieux = get(f"{hote}/v1/candles/days", {"market": f"KRW-{tok}", "count": 200})
        t = min([t] + [_utc(x["candle_date_time_utc"]) for x in vieux])
    return t


def sans_echange(plateforme, liste):
    """Au tout premier tour : cryptos déjà affichées mais pas encore échangées, donc encore à surveiller."""
    if plateforme == "Coinbase":
        d = get("https://api.exchange.coinbase.com/products/stats", delai=20)
        actifs = {k[:-4] for k, v in d.items() if k.endswith("-USD") and float((v.get("stats_30day") or v).get("volume_30day") or (v.get("stats_30day") or {}).get("volume") or 0) > 0}
    else:
        hote = "https://api.upbit.com" if plateforme == "Upbit" else "https://api.bithumb.com"
        L, actifs = sorted(liste), set()
        for i in range(0, len(L), 80):
            d = get(f"{hote}/v1/ticker", {"markets": ",".join("KRW-" + x for x in L[i:i + 80])})
            actifs |= {x["market"][4:] for x in d if x.get("acc_trade_price_24h")}
    return {x for x in liste - actifs if premiere_minute(plateforme, x) is None}


def prix_plateforme(plateforme, tok):
    """Dernier prix en dollars, pour vérifier que c'est bien la même crypto que le contrat."""
    if plateforme == "Coinbase":
        return float(get(f"https://api.exchange.coinbase.com/products/{tok}-USD/ticker")["price"])
    hote = "https://api.upbit.com" if plateforme == "Upbit" else "https://api.bithumb.com"
    p = {x["market"]: x["trade_price"] for x in get(f"{hote}/v1/ticker", {"markets": f"KRW-{tok},KRW-USDT"})}
    return p[f"KRW-{tok}"] / p["KRW-USDT"]


# ---------------------------------------------------------------- contrats crypto
_cache = {}


def _garde(cle, duree, f):
    t, v = _cache.get(cle, (0, None))
    if time.time() - t > duree:
        v = f()
        _cache[cle] = (time.time(), v)
    return v


def contrats_binance():
    """Contrats connus de Binance (fichiers publics, un jour de retard) : la règle testée exige ce contrat."""
    def lire():
        r, marque = set(), ""
        while True:
            x = S.get(S3, params={"delimiter": "/", "prefix": "data/futures/um/daily/klines/", "marker": marque}, timeout=30).text
            p = re.findall(r"<CommonPrefixes><Prefix>(.*?)</Prefix>", x)
            r |= {a.rstrip("/").split("/")[-1] for a in p}
            if "<IsTruncated>true" not in x or not p:
                break
            marque = p[-1]
        if len(r) < 300:
            raise Indisponible("Binance : liste des contrats incomplète")
        return r
    return _garde("binance", 3 * 3600, lire)


def symbole_binance(tok):
    c = contrats_binance()
    return next(((p + tok + "USDT", m) for p, m in MULTIPLES if p + tok + "USDT" in c), None)


def _tous():
    r = {}

    def ajoute(base, volume, **k):
        r.setdefault(base, []).append({"volume": volume, **k})
    pannes = []
    try:
        v = {x["symbol"]: float(x["usdtVolume"] or 0) for x in get(BITGET + "tickers", {"productType": "USDT-FUTURES"})["data"]}
        for x in get(BITGET + "contracts", {"productType": "USDT-FUTURES"})["data"]:
            if x["symbolStatus"] == "normal":
                ajoute(x["baseCoin"], v.get(x["symbol"], 0), venue="Bitget", sym=x["symbol"], unite=1.0, depuis=int(x["launchTime"] or 0) / 1000)
    except (Indisponible, KeyError, ValueError) as e:
        pannes.append(f"Bitget {e}")
    try:
        v = {x["contract"]: float(x["volume_24h_settle"] or 0) for x in get(GATE + "tickers")}
        for x in get(GATE + "contracts"):
            if x["status"] == "trading" and not x["in_delisting"]:
                ajoute(x["name"][:-5], v.get(x["name"], 0), venue="Gate", sym=x["name"], unite=float(x["quanto_multiplier"]), depuis=x["create_time"])
    except (Indisponible, KeyError, ValueError) as e:
        pannes.append(f"Gate {e}")
    try:
        v = {x["instId"]: float(x["volCcy24h"] or 0) * float(x["last"] or 0) for x in get(OKX + "market/tickers", {"instType": "SWAP"})["data"]}
        for x in get(OKX + "public/instruments", {"instType": "SWAP"})["data"]:
            if x["instId"].endswith("-USDT-SWAP") and x["state"] == "live":
                ajoute(x["instId"][:-10], v.get(x["instId"], 0), venue="OKX", sym=x["instId"],
                       unite=float(x["ctVal"]) * float(x["ctMult"] or 1), depuis=int(x["listTime"]) / 1000)
    except (Indisponible, KeyError, ValueError) as e:
        pannes.append(f"OKX {e}")
    if len(pannes) == 3:
        raise Indisponible("aucune plateforme de contrats : " + " ; ".join(pannes))
    return r


def contrat(tok, avant):
    """Contrat le plus échangé pour cette crypto, coté depuis au moins 4 h à l'heure `avant`."""
    c = _garde("contrats", 600, _tous)
    choix = [{**x, "mult": m} for p, m in MULTIPLES for x in c.get(p + tok, []) if x["depuis"] <= avant - 4 * 3600]
    return max(choix, key=lambda x: x["volume"]) if choix else None


def carnet(c):
    """(acheteurs, vendeurs) : listes [prix, quantité en cryptos du contrat], meilleur prix en premier."""
    if c["venue"] == "Bitget":
        d = get(BITGET + "merge-depth", {"productType": "USDT-FUTURES", "symbol": c["sym"], "limit": 50})["data"]
        b, a = d["bids"], d["asks"]
    elif c["venue"] == "Gate":
        d = get(GATE + "order_book", {"contract": c["sym"], "limit": 50})
        b, a = [[x["p"], x["s"]] for x in d["bids"]], [[x["p"], x["s"]] for x in d["asks"]]
    else:
        d = get(OKX + "market/books", {"instId": c["sym"], "sz": 50})["data"][0]
        b, a = d["bids"], d["asks"]
    b, a = ([(float(x[0]), float(x[1]) * c["unite"]) for x in y] for y in (b, a))
    if not b or not a or b[0][0] >= a[0][0]:
        raise Indisponible(f"{c['venue']} {c['sym']} : carnet vide ou incohérent")
    return b, a


def bougies(c, debut, fin):
    """Bougies 1 min [t, ouverture, haut, bas, clôture] entre debut et fin (s), par ordre de temps."""
    r, t = {}, int(debut // MIN * MIN)
    while t < fin:
        f = min(t + 100 * MIN, fin)
        if c["venue"] == "Bitget":
            d = get(BITGET + "history-candles" if time.time() - t > 86400 else BITGET + "candles",
                    {"productType": "USDT-FUTURES", "symbol": c["sym"], "granularity": "1m",
                     "startTime": int(t * 1000), "endTime": int(f * 1000), "limit": 200})["data"]
            x = [(int(k[0]) / 1000, *map(float, k[1:5])) for k in d]
        elif c["venue"] == "Gate":
            d = get(GATE + "candlesticks", {"contract": c["sym"], "interval": "1m", "from": int(t), "to": int(f)})
            x = [(float(k["t"]), float(k["o"]), float(k["h"]), float(k["l"]), float(k["c"])) for k in d]
        else:
            d = get(OKX + "market/history-candles", {"instId": c["sym"], "bar": "1m", "before": int(t * 1000) - 1, "after": int(f * 1000) + 1, "limit": 100})["data"]
            x = [(int(k[0]) / 1000, *map(float, k[1:5])) for k in d]
        r.update({k[0]: k for k in x if debut // MIN * MIN <= k[0] <= fin})
        t = f if f > t else fin
        if f == fin:
            break
    return [r[k] for k in sorted(r)]


def financement(c, debut, fin):
    """Somme des taux de financement payés entre debut et fin (positif : l'acheteur paie, le vendeur reçoit)."""
    if c["venue"] == "Bitget":
        d = get(BITGET + "history-fund-rate", {"productType": "USDT-FUTURES", "symbol": c["sym"], "pageSize": 100})["data"]
        x = [(int(k["fundingTime"]) / 1000, float(k["fundingRate"])) for k in d]
    elif c["venue"] == "Gate":
        x = [(float(k["t"]), float(k["r"])) for k in get(GATE + "funding_rate", {"contract": c["sym"], "limit": 100})]
    else:
        d = get(OKX + "public/funding-rate-history", {"instId": c["sym"], "limit": 100})["data"]
        x = [(int(k["fundingTime"]) / 1000, float(k["realizedRate"] or k["fundingRate"])) for k in d]
    return sum(v for t, v in x if debut < t <= fin)


def minutes_binance(sym, jour):
    """Fichier officiel Binance du jour (publié le lendemain) : contrôle indépendant de nos prix. None si pas encore là."""
    r = S.get(f"https://data.binance.vision/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{jour}.zip", timeout=30)
    if r.status_code != 200:
        return None
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        lignes = z.read(z.namelist()[0]).decode().splitlines()
    d = [x.split(",") for x in lignes if x[:1].isdigit()]
    return [(int(x[0]) / 1000, float(x[1]), float(x[2]), float(x[3]), float(x[4])) for x in d]


# ---------------------------------------------------------------- Wall Street
def seances(etf):
    """Séances de Wall Street, la dernière comprise : [{jour, haut, bas, cloture, fin, officielle}]. Jamais de bougie 24 h."""
    r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{etf}", {"range": "3mo", "interval": "1d", "events": "div"})["chart"]["result"][0]
    m, q = r["meta"], r["indicators"]["quote"][0]
    div = {int(k): v["amount"] for k, v in (r.get("events", {}).get("dividends", {}) or {}).items()}
    jour = lambda t: datetime.fromtimestamp(t + m["gmtoffset"], timezone.utc).strftime("%Y-%m-%d")
    dernier = jour(m["regularMarketTime"])
    L = []
    for i, t in enumerate(r["timestamp"]):
        x = {"jour": jour(t), "haut": q["high"][i], "bas": q["low"][i], "cloture": q["close"][i], "maj": None,
             "dividende": next((v for k, v in div.items() if jour(k) == jour(t)), 0.0)}
        if x["jour"] == dernier:
            x.update(haut=m["regularMarketDayHigh"], bas=m["regularMarketDayLow"], cloture=m["regularMarketPrice"], maj=m["regularMarketTime"])
        if None in (x["haut"], x["bas"], x["cloture"]) or x["jour"] > dernier:
            continue
        if L and L[-1]["jour"] == x["jour"]:
            L.pop()
        L.append(x)
    p = m["currentTradingPeriod"]["regular"]
    return L, {"jour": jour(p["start"]), "debut": p["start"], "fin": p["end"]}


def capital():
    """Connexion en lecture au compte démo Capital.com ; None si les clés ne sont pas là."""
    from armee.capital import CapitalDemo
    cles = [os.environ.get(k, "").strip() for k in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_PASSWORD")]
    if not all(cles):
        return None
    api = CapitalDemo(*cles)
    api.connexion()
    return api
