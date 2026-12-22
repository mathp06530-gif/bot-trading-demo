"""Toutes les façons connues d'afficher 80-90 % de trades gagnants, mesurées : taux, gain net, pires pertes, par an."""
import json
import os
import urllib.request

import numpy as np
import pandas as pd

from .donnees import CACHE, GRANDES, bougies, financement, regrouper
from .predire import ICI


def resume(nom, r, dates, par="% de la mise"):
    r, an = np.asarray(r, float), pd.DatetimeIndex(dates).year
    g, p = r[r > 0], r[r <= 0]
    x = {"piste": nom, "n": len(r), "reussite_pct": round(100 * (r > 0).mean(), 1), "gain_moyen": round(100 * g.mean(), 3) if len(g) else 0,
         "perte_moyenne": round(100 * p.mean(), 3) if len(p) else 0, "pire": round(100 * r.min(), 2), "net_moyen": round(100 * r.mean(), 4), "unite": par,
         "par_an": {int(a): [round(100 * (r[an == a] > 0).mean()), round(100 * r[an == a].mean(), 3)] for a in sorted(set(an))}}
    print(json.dumps(x, ensure_ascii=False), flush=True)
    return x


def dvol(m):
    """Volatilité implicite Deribit (gratuite, depuis 03/2021)."""
    p = os.path.join(CACHE, f"dvol-{m}.pkl")
    if not os.path.exists(p):
        t, fin, L = int(pd.Timestamp("2021-03-24").timestamp() * 1000), int(pd.Timestamp("2026-12-01").timestamp() * 1000), []
        while t < fin:
            u = f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={m}&start_timestamp={t}&end_timestamp={min(fin, t + 400 * 43200000)}&resolution=43200"
            L += json.load(urllib.request.urlopen(u, timeout=60))["result"]["data"]
            t += 400 * 43200000
        s = pd.DataFrame(L).drop_duplicates(0).set_index(0)[4].sort_index()
        s.index = pd.to_datetime(s.index, unit="ms", utc=True) + pd.Timedelta(hours=12)  # clôture de la bougie
        s.to_pickle(p)
    return pd.read_pickle(p)


def _bs(s, k, v, t, appel):
    from math import erf, exp, log, sqrt
    N = lambda x: .5 * (1 + erf(x / sqrt(2)))
    d1 = (log(s / k) + v * v * t / 2) / (v * sqrt(t))
    d2 = d1 - v * sqrt(t)
    return s * N(d1) - k * N(d2) if appel else k * N(-d2) - s * N(-d1)


def options():
    """Vendre chaque vendredi 8 h UTC un « ça ne sortira pas du couloir » à 7 jours. Prix théorique avec la volatilité implicite
    du jour, moins 0,03 % de frais par jambe et 5 % de la prime perdus dans l'écart de prix. Pas de sourire de volatilité : approximation."""
    out = []
    for m in ("BTC", "ETH"):
        c = bougies(m + "USDT", "4h").close
        c.index = c.index + pd.Timedelta(hours=4)
        iv = dvol(m)
        J = pd.date_range("2021-03-26 08:00", "2026-11-20 08:00", freq="7D", tz="UTC")
        for k, aile in ((1.0, None), (1.5, None), (1.5, 1.0), (2.0, None)):
            r, d = [], []
            for t in J:
                s, x, v = c.asof(t), c.asof(t + pd.Timedelta(days=7)), iv.asof(t) / 100
                sig, T = v * np.sqrt(7 / 365), 7 / 365
                h, b = s * np.exp(k * sig), s * np.exp(-k * sig)
                prime = _bs(s, h, v, T, True) + _bs(s, b, v, T, False)
                perte = max(x - h, 0) + max(b - x, 0)
                jambes, brut = 2, prime
                if aile:
                    h2, b2 = s * np.exp((k + aile) * sig), s * np.exp(-(k + aile) * sig)
                    a = _bs(s, h2, v, T, True) + _bs(s, b2, v, T, False)
                    prime, brut, jambes = prime - a, prime + a, 4
                    perte -= max(x - h2, 0) + max(b2 - x, 0)
                r.append((prime - .05 * brut - jambes * .0003 * s - perte) / s)
                d.append(t)
            out.append(resume(f"Options {m} : vendre un couloir de ±{k} écart-type" + (" avec protection" if aile else ""), r, d, "% du prix de la crypto"))
    return out


def portage():
    """Acheter la crypto et vendre le contrat, 30 jours, pour encaisser le financement (4 ordres = 0,20 %)."""
    r, d = [], []
    for s in GRANDES:
        f = financement(s)
        for t in pd.date_range("2020-10-01", "2026-10-31", freq="30D", tz="UTC"):
            x = f[(f.index >= t) & (f.index < t + pd.Timedelta(days=30))]
            if len(x) > 60:
                r.append(x.sum() - .002)
                d.append(t)
    return [resume("Encaisser le financement 30 jours, sans pari sur le prix", r, d)]


def martingale():
    """Bot « grille / DCA » : achat, on double tous les -2 %, sortie à +1 % du prix moyen, 7 paliers. Compte vidé si -2 % de plus."""
    out = []
    for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        q = regrouper(bougies(s, "1m", "2021-01"), "15min")
        h, l, c = (q[k].to_numpy() for k in ("high", "low", "close"))
        total = sum(2 ** i for i in range(7))  # tout le capital engagé (levier 1)
        r, d, i = [], [], 0
        while i < len(c) - 1:
            e0, qte, cout, n, j = c[i], 1 / c[i], 1.0, 1, i + 1
            while j < len(c):
                if n < 7 and l[j] <= e0 * (1 - .02 * n):
                    p = e0 * (1 - .02 * n)
                    qte, cout, n = qte + 2 ** n / p, cout + 2 ** n, n + 1
                    continue
                if n == 7 and l[j] <= e0 * (1 - .02 * 7):
                    x = qte * e0 * (1 - .02 * 7)
                    break
                if h[j] >= cout / qte * 1.01:
                    x = cout * 1.01
                    break
                j += 1
            else:
                break
            r.append((x - cout - .001 * cout) / total)
            d.append(q.index[i])
            i = j
        out.append(resume(f"Bot grille qui double la mise ({s[:3]})", r, d, "% du capital"))
    return out


def paires():
    """Paires : quand deux cryptos s'écartent de 2 écarts-types (60 jours), parier qu'elles se rapprochent ; sortie au retour ou 30 j."""
    C = pd.DataFrame({s: bougies(s, "4h").close for s in GRANDES}).dropna()
    r, d = [], []
    for i, a in enumerate(GRANDES):
        for b in GRANDES[i + 1:]:
            x = np.log(C[a] / C[b])
            z = ((x - x.rolling(360).mean()) / x.rolling(360).std()).to_numpy()
            x, t = x.to_numpy(), 360
            while t < len(z) - 1:
                if abs(z[t]) > 2:
                    s, u = -np.sign(z[t]), t + 1
                    while u < len(z) - 1 and np.sign(z[u]) == np.sign(z[t]) and u - t < 180:
                        u += 1
                    r.append((s * (x[u] - x[t]) - .002) / 2)
                    d.append(C.index[t])
                    t = u
                t += 1
    return [resume("Paires de cryptos (retour à la normale)", r, d)]


if __name__ == "__main__":
    out = options() + portage() + martingale() + paires()
    json.dump(out, open(os.path.join(ICI, "resultats", "taux80.json"), "w"), ensure_ascii=False, indent=1)
