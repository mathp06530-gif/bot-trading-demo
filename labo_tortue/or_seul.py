"""L'or seul : vrais prix XAU/USD minute par minute (HistData), règles exactes de la vidéo.

Télécharger d'abord chaque année (2026 mois par mois) :
  DOSSIER=/tmp/hd/or bash labo_forexinvest/telecharger.sh XAUUSD 2018
Puis : python -m labo_tortue.or_seul /tmp/hd/or
"""
import glob
import json
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

from .donnees import melanger
from .lancer import mesures
from .strategie import Frais, Marche, Reglages

FRAIS = Frais(0.00015, 0.06, 0.01)      # écart ~0,5 $ ; nuit : achat 6 %/an, vente 1 %/an (hypothèse)
VARIANTES = {
    "Système 1 exact (vidéo)": Reglages(),
    "Système 2 (55 j / 20 j)": Reglages(systeme=2),
    "Système 1, 1 seule unité": Reglages(unites_max=1),
    "Système 1 sans filtre": Reglages(filtre=False),
    "Système 1, achats seulement": Reglages(ventes=False),
}


def minutes(dossier):
    p = os.path.join(dossier, "or15.pkl")
    if os.path.exists(p):
        return pd.read_pickle(p)
    parts = []
    for z in sorted(glob.glob(f"{dossier}/XAUUSD_*.zip")):
        if not os.path.getsize(z):
            continue
        with zipfile.ZipFile(z) as f:
            n = [x for x in f.namelist() if x.endswith(".csv")][0]
            d = pd.read_csv(f.open(n), sep=";", header=None, names=["t", "open", "high", "low", "close", "v"])
        d["t"] = pd.to_datetime(d.t, format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)    # EST fixe -> UTC
        print(os.path.basename(z), d.t.iloc[0], d.t.iloc[-1], len(d))
        parts.append(d.drop(columns="v"))
    d = pd.concat(parts).drop_duplicates("t").set_index("t").sort_index()
    d = d.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    d.to_pickle(p)
    return d


def journees(m15, jour="courtier"):
    """Bougies 1 jour + vrai chemin des prix. « courtier » : le jour finit à 17 h à New York, comme sur MetaTrader."""
    if jour == "courtier":
        ny = m15.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
        cle = (ny + pd.Timedelta(hours=7)).normalize()
    else:
        cle = m15.index.normalize()
    g = m15.groupby(cle)
    df = g.agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    df = df[(g.size() >= 20) & (df.index.dayofweek < 5)]
    o, h, b, c = m15.to_numpy().T
    pts = np.where((c >= o)[:, None], np.stack([o, b, h, c], 1), np.stack([o, h, b, c], 1))
    rang = pd.Series(range(len(m15)), index=cle).groupby(level=0).agg(["first", "last"])
    chemins = [np.concatenate([[pts[a, 0]], pts[a:z + 1].ravel()]) for a, z in rang.loc[df.index].to_numpy()]
    return df, chemins


def courir(df, reglages, frais, debut, fin, chemins=None):
    m = Marche(df.open, df.high, df.low, df.close, df.index.values, reglages, frais, chemins)
    capital, courbe, dates = 1.0, [1.0], [pd.Timestamp(debut)]
    for i, t in enumerate(df.index):
        if t > pd.Timestamp(fin):
            break
        if t < pd.Timestamp(debut):
            m.jour(i, 1.0, lambda s: False)          # le filtre suit les cassures, sans trader
            continue
        capital += m.jour(i, max(capital, 0.0))
        courbe.append(capital)
        dates.append(t)
    r = mesures(courbe, m.trades, (dates[-1] - dates[0]).days / 365.25)
    s = pd.Series(courbe, index=dates).groupby(lambda t: t.year).last()
    r["annees"] = {int(y): round(100 * (s[y] / v - 1), 1) for y, v in zip(s.index, [1.0, *s.iloc[:-1]])}
    r["achats"] = float(sum(t["gain"] for t in m.trades if t["sens"] > 0))
    r["ventes"] = float(sum(t["gain"] for t in m.trades if t["sens"] < 0))
    gains = sorted((t["gain"] for t in m.trades), reverse=True)
    r["cinq_meilleurs"] = float(sum(gains[:5]))
    r["unites"] = sum(t["unites"] for t in m.trades)
    return r


def garder(df, debut, fin):
    """Acheter l'or et ne plus y toucher : sans frais (pièce, ETF) et en CFD sans levier (6 %/an de nuit)."""
    c = df.close[debut:fin]
    a = (c.index[-1] - c.index[0]).days / 365.25
    cfd = 1 + (c / c.iloc[0] - 1) - 0.06 / 365 * (c / c.iloc[0] * c.index.to_series().diff().dt.days.fillna(0)).cumsum()
    return {n: mesures(x, [], a) for n, x in (("or gardé", c), ("or gardé en CFD", cfd))}


def _hasard(x):
    df, g, reglages, debut, fin = x
    return courir(melanger(df, g), reglages, FRAIS, debut, fin)["resultat"]


def main(dossier):
    m15 = minutes(dossier)
    df, ch = journees(m15)
    res = {}
    periodes = {"vidéo 2018-06/2026": ("2018-01-01", "2026-06-30"), "2010-2017": ("2010-01-01", "2017-12-31"),
                "2018-11/2026": ("2018-01-01", "2026-12-31")}
    print("jours", len(df), df.index[0], df.index[-1])
    for pn, (d, f) in periodes.items():
        for v, r in VARIANTES.items():
            for risque in (0.01, 0.005, 0.0025):
                res[f"{pn} | {v} | {risque}"] = courir(df, replace(r, risque=risque), FRAIS, d, f, ch)
        res.update({f"{pn} | {k}": x for k, x in garder(df, d, f).items()})
        S = Reglages()
        for n, fr in (("sans frais", Frais()), ("frais x2", Frais(0.0003, 0.12, 0.02))):
            res[f"{pn} | exact, {n}"] = courir(df, S, fr, d, f, ch)
        dfu, chu = journees(m15, "utc")
        res[f"{pn} | exact, jour coupé à minuit UTC"] = courir(dfu, S, FRAIS, d, f, chu)
        res[f"{pn} | exact, chemin supposé"] = courir(df, S, FRAIS, d, f)
        with ProcessPoolExecutor() as ex:
            x = np.array(list(ex.map(_hasard, [(df, g, S, d, f) for g in range(200)], chunksize=10)))
        ref = res[f"{pn} | exact, chemin supposé"]["resultat"]
        res[f"{pn} | hasard"] = dict(median=float(np.median(x)), battus=float((x < ref).mean() * 100),
                                     p5=float(np.percentile(x, 5)), p95=float(np.percentile(x, 95)))
    json.dump(res, open(os.path.join(os.path.dirname(__file__), "resultats_or.json"), "w"), ensure_ascii=False, indent=1)
    for k, v in res.items():
        print(k, "|", " ".join(f"{a}={b:.2f}" if isinstance(b, float) else f"{a}={b}" for a, b in v.items()))


if __name__ == "__main__":
    main(sys.argv[1])
