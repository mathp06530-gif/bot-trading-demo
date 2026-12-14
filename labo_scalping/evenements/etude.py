"""Scalp « listing ailleurs » : la crypto a déjà un perpétuel Binance ; une autre plateforme
(OKX / Upbit / Coinbase) annonce ou ouvre sa cotation. On ACHÈTE le perpétuel au marché à
l'ouverture de la minute qui suit (+ D minutes de retard de robot), on revend après H minutes ou
stop -5 %. Frais taker MoonX 0,055 % x 2 + glissement 10 pb par côté (alts, minute agitée).
Témoin : même crypto, même heure, 7 jours plus tôt.
Usage : python etude.py DOSSIER_EVENEMENTS"""
import io, os, sys, json, zipfile, urllib.request, datetime as dt, numpy as np
from pathlib import Path
TAKER, SLIP = 0.00055, 0.0010
SENS = int(os.environ.get("SENS", 1))   # 1 = achat, -1 = vente (short)
URL = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1m/{s}-1m-{j}.zip"
CACHE = {}

def jour(s, j):
    k = (s, j)
    if k not in CACHE:
        try:
            with urllib.request.urlopen(URL.format(s=s, j=j), timeout=60) as r:
                z = zipfile.ZipFile(io.BytesIO(r.read()))
            a = np.genfromtxt(io.TextIOWrapper(z.open(z.namelist()[0])), delimiter=",", skip_header=0, usecols=(0, 1, 2, 3, 4))
            a = a[~np.isnan(a[:, 0])]
            CACHE[k] = a
        except Exception:
            CACHE[k] = None
    return CACHE[k]

def bougies(s, t0, t1):
    parts = []
    d = dt.datetime.utcfromtimestamp(t0).date()
    while dt.datetime.combine(d, dt.time()).timestamp() <= t1:
        a = jour(s, d.isoformat())
        if a is not None: parts.append(a)
        d += dt.timedelta(days=1)
    if not parts: return None
    a = np.concatenate(parts); a[:, 0] = a[:, 0] // 1000
    return a[(a[:, 0] >= t0) & (a[:, 0] <= t1)]

def trade(a, t_sig, D, H, stop=0.05):
    m0 = (t_sig // 60 + 1 + D) * 60
    i = np.searchsorted(a[:, 0], m0)
    if i >= len(a) or a[i, 0] != m0 or i + H >= len(a): return None
    e = a[i, 1] * (1 + SENS * SLIP); st = e * (1 - SENS * stop)
    for q in range(i, i + H + 1):
        if SENS > 0 and a[q, 3] <= st: return (min(st, a[q, 1]) * (1 - SLIP)) / e - 1 - 2 * TAKER
        if SENS < 0 and a[q, 2] >= st: return 1 - (max(st, a[q, 1]) * (1 + SLIP)) / e - 2 * TAKER
    s = a[i + H, 4] * (1 - SENS * SLIP)
    return SENS * (s / e - 1) - 2 * TAKER

def main(d):
    d = Path(d); ev = []
    for f in sorted(d.glob("ev_*.json")): ev += json.load(open(f))
    ev = [e for e in ev if e["t"] >= 1609459200]
    res = {}
    for e in ev:
        a = bougies(e["perp"], e["t"] - 8 * 86400, e["t"] + 5 * 3600)
        if a is None or len(a) < 100: continue
        avant = None
        i0 = np.searchsorted(a[:, 0], (e["t"] // 60 - 60) * 60); i1 = np.searchsorted(a[:, 0], (e["t"] // 60) * 60)
        if i1 < len(a) and i0 < i1: avant = a[i1, 1] / a[i0, 1] - 1
        for D in (0, 1, 5):
            for H in (5, 15, 60, 240):
                r = trade(a, e["t"], D, H); w = trade(a, e["t"] - 7 * 86400, D, H)
                if r is None: continue
                res.setdefault((e["source"], D, H), []).append((e["t"], r, w, avant))
    lignes = []
    for (src, D, H), v in sorted(res.items()):
        t = np.array([x[0] for x in v]); r = np.array([x[1] for x in v]); w = np.array([x[2] for x in v if x[2] is not None])
        av = np.array([x[3] for x in v if x[3] is not None])
        a = r[t < 1704067200]; b = r[t >= 1704067200]
        f = lambda z: f"{len(z):4d} moy {z.mean()*100:+6.2f} % méd {np.median(z)*100:+6.2f} % gagn {(z>0).mean()*100:3.0f} %" if len(z) else "   0"
        l = f"{src:9s} {'VENTE' if SENS < 0 else 'ACHAT'} retard {D} min, tenue {H:2d} min | 2021-23 {f(a)} | 2024-26 {f(b)} | témoin {w.mean()*100 if len(w) else 0:+6.2f} % | 1 h avant l'annonce {np.median(av)*100 if len(av) else 0:+6.2f} %"
        print(l, flush=True); lignes.append(l)
    open(d / f"resultats_evenements{'_vente' if SENS < 0 else ''}.txt", "w").write("\n".join(lignes))

if __name__ == "__main__":
    main(sys.argv[1])
