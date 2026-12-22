"""Prédire la prochaine bougie des cryptos, sur 7 durées, avec 4 IA + leur vote.

Anti-triche : l'IA n'apprend que sur les années d'avant ; 2023 sert à choisir la meilleure IA et les seuils
« sûrs » ; 2024 -> 11/2026 est l'examen, jamais vu ; la même chaîne tourne sur des bougies mélangées (témoin).
Gain net = pari tenu une bougie, moins 0,10 % de frais aller-retour (MoonX : 0,05 % par côté).
"""
import json
import os
import sys
import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .donnees import GRANDES, bougies, regrouper

warnings.filterwarnings("ignore")
FRAIS = 0.0010
DUREES = {"1min": "1min", "5min": "5min", "15min": "15min", "20min": "20min", "1h": "1h", "4h": "4h", "1j": "1D"}
PARTS = [1, .5, .2, .1, .05, .02, .01, .005, .001]
ANNEES = [2023, 2024, 2025, 2026]
MAX_APP, MAX_TEST = 300_000, 250_000  # lignes d'apprentissage par année testée / lignes testées par crypto et par an
ICI = os.path.dirname(__file__)


def charger(sym, duree):
    if duree in ("4h", "1j"):  # plus d'historique (2020)
        d = bougies(sym, "4h")
        return regrouper(d, "1D") if duree == "1j" else d
    d = bougies(sym, "1m", "2021-01")
    return d if duree == "1min" else regrouper(d, DUREES[duree])


def melanger(d, graine):
    """Même bougies, ordre tiré au sort : il n'y a plus rien à prédire."""
    g = np.random.default_rng(graine)
    pc = d.close.shift().fillna(d.open.iloc[0]).to_numpy()
    rel = d[["open", "high", "low", "close"]].to_numpy() / pc[:, None]
    p = g.permutation(len(d))
    rel, reste = rel[p], d[["volume", "achats", "nb"]].to_numpy()[p]
    c = np.exp(np.log(rel[:, 3]).cumsum())
    base = np.concatenate([[1], c[:-1]])
    return pd.DataFrame(np.column_stack([rel * base[:, None], reste]), d.index, d.columns)


def indices(d, btc=None):
    c, r = d.close, np.log(d.close).diff()
    v = r.ewm(span=100, min_periods=50).std() + 1e-9
    f = {}
    for n in (1, 2, 3, 5, 10, 20, 60, 240):
        f[f"r{n}"] = np.log(c / c.shift(n)) / (v * np.sqrt(n))
    e = (d.high - d.low).replace(0, np.nan)
    f["corps"], f["meche_h"] = (c - d.open) / e, (d.high - np.maximum(c, d.open)) / e
    f["pos20"] = (c - d.low.rolling(20).min()) / (d.high.rolling(20).max() - d.low.rolling(20).min() + 1e-12)
    f["pos100"] = (c - d.low.rolling(100).min()) / (d.high.rolling(100).max() - d.low.rolling(100).min() + 1e-12)
    h, b = r.clip(lower=0).ewm(alpha=1 / 14).mean(), (-r.clip(upper=0)).ewm(alpha=1 / 14).mean()
    f["rsi"] = h / (h + b + 1e-12)
    f["efficacite"] = (c - c.shift(20)).abs() / (c.diff().abs().rolling(20).sum() + 1e-12)
    f["vol_r"] = r.rolling(10).std() / v
    f["etendue"] = (d.high - d.low) / c / v
    f["etendue_moy"] = f["etendue"].rolling(10).mean()
    vm = d.volume.rolling(100).mean() + 1e-9
    f["volume"] = np.log1p(d.volume / vm)
    des = 2 * d.achats / d.volume.replace(0, np.nan) - 1  # déséquilibre acheteurs / vendeurs
    for n in (1, 5, 20):
        f[f"flux{n}"] = des.rolling(n).mean()
    f["vol_abs"] = np.log(v)
    f["heure"], f["minute"], f["jour"] = d.index.hour, d.index.minute, d.index.dayofweek
    f = pd.DataFrame(f, d.index)
    if btc is not None:
        for k in ("r1", "r5", "r20", "flux1", "flux5"):
            f["btc_" + k] = btc[k].reindex(d.index)
    return f


def table(duree, melange=None):
    D = {s: charger(s, duree) for s in GRANDES}
    if melange is not None:
        D = {s: melanger(d, melange + i) for i, (s, d) in enumerate(D.items())}
    fb = indices(D["BTCUSDT"])
    T = []
    for i, (s, d) in enumerate(D.items()):
        f = indices(d, fb).astype("float32")
        f["crypto"] = i
        f["ret"] = d.close.shift(-1) / d.close - 1
        et = (d.high - d.low) / d.close
        f["grande"] = (et.shift(-1) > et.rolling(100).median()).astype("float32")
        f = f[(f.ret != 0)].dropna()
        g = np.random.default_rng(i)
        gard = np.zeros(len(f), bool)
        for a in range(2020, 2027):
            k = np.flatnonzero(f.index.year == a)
            gard[k if len(k) <= MAX_TEST else np.sort(g.choice(k, MAX_TEST, replace=False))] = True
        T.append(f[gard])
    return pd.concat(T)


def ias(n):
    return {
        "Logistique": make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=300)),
        "LightGBM": lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=15, min_child_samples=max(50, n // 500),
                                       subsample=0.7, subsample_freq=1, colsample_bytree=0.6, reg_lambda=10, n_jobs=1, verbose=-1),
        "Forêt": ExtraTreesClassifier(80, min_samples_leaf=max(20, n // 1000), max_features=0.4, n_jobs=1, random_state=0),
        "Réseau": make_pipeline(StandardScaler(), MLPClassifier((32, 16), alpha=1.0, early_stopping=True, max_iter=25,
                                                               batch_size=min(1024, n // 4), random_state=0)),
    }


def lancer(duree, melange=None):
    T = table(duree, melange)
    X = T.drop(columns=["ret", "grande"])
    y = (T.ret > 0).to_numpy()
    an = T.index.year.to_numpy()
    fin_marge = pd.Timedelta(DUREES[duree]) if duree != "1j" else pd.Timedelta(days=1)
    P, morceaux = {}, []
    for a in ANNEES:
        app = np.flatnonzero((T.index + 2 * fin_marge < pd.Timestamp(f"{a}-01-01", tz="UTC")) & (an >= a - 4))
        if len(app) > MAX_APP:
            app = np.random.default_rng(a).choice(app, MAX_APP, replace=False)
        te = np.flatnonzero(an == a)
        res = pd.DataFrame({"ret": T.ret.to_numpy()[te], "grande": T.grande.to_numpy()[te], "crypto": T.crypto.to_numpy()[te], "an": a}, T.index[te])
        for nom, m in ias(len(app)).items():
            m.fit(X.iloc[app], y[app])
            res[nom] = m.predict_proba(X.iloc[te])[:, 1]
        m = ias(len(app))["LightGBM"].fit(X.iloc[app], T.grande.to_numpy()[app] > 0)
        res["amplitude"] = m.predict_proba(X.iloc[te])[:, 1]
        morceaux.append(res)
    R = pd.concat(morceaux)
    noms = list(ias(1000))
    R["Vote"] = 0.5 + sum((R[n] - 0.5) / R.loc[R.an == 2023, n].std() for n in noms) / 40
    dev, exa = R[R.an == 2023], R[R.an >= 2024]
    out = {"duree": duree, "melange": melange is not None, "n_examen": len(exa), "ias": {}}
    for nom in noms + ["Vote"]:
        cd, ce = (dev[nom] - .5).abs(), (exa[nom] - .5).abs()
        lignes = []
        for p in PARTS:
            s = cd.quantile(1 - p) if p < 1 else -1
            ligne = {"part": p}
            for q, E, c in (("dev", dev, cd), ("examen", exa, ce)):
                k = c > s
                if not k.sum():
                    ligne[q] = None
                    continue
                g = np.where(E[nom][k] > .5, 1, -1) * E.ret[k]
                ligne[q] = {"n": int(k.sum()), "reussite": round(100 * float((g > 0).mean()), 2),
                            "brut_pct": round(100 * float(g.mean()), 4), "net_pct": round(100 * float(g.mean() - FRAIS), 4),
                            "par_an": {int(x): round(100 * float((g[E.an[k] == x] > 0).mean()), 1) for x in sorted(E.an[k].unique())}}
            lignes.append(ligne)
        out["ias"][nom] = lignes
    # amplitude : « la prochaine bougie sera-t-elle plus grande que d'habitude ? »
    ca, ce = (dev.amplitude - .5).abs(), (exa.amplitude - .5).abs()
    out["amplitude"] = []
    for p in PARTS[:7]:
        k = ce > (ca.quantile(1 - p) if p < 1 else -1)
        if k.sum():
            out["amplitude"].append({"part": p, "n": int(k.sum()), "reussite": round(100 * float(((exa.amplitude > .5) == (exa.grande > 0))[k].mean()), 2)})
    if melange is None:
        os.makedirs(os.path.join(os.environ.get("LABO_UNION_CACHE", ICI), "pred"), exist_ok=True)
        R.to_pickle(os.path.join(os.environ.get("LABO_UNION_CACHE", ICI), "pred", duree + ".pkl"))
    os.makedirs(os.path.join(ICI, "resultats"), exist_ok=True)
    json.dump(out, open(os.path.join(ICI, "resultats", f"bougies-{duree}{'-melange' if melange is not None else ''}.json"), "w"), ensure_ascii=False, indent=1)
    v = out["ias"]["Vote"]
    print(duree, "MÉLANGÉ" if melange is not None else "", len(exa), {l["part"]: (l["examen"] or {}).get("reussite") for l in v}, flush=True)


if __name__ == "__main__":
    lancer(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
