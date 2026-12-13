"""Reproduit les tableaux de labo_forexinvest/RESULTATS.md.
Usage : bash labo_forexinvest/telecharger.sh EURUSD 2015 ... puis python labo_forexinvest/labo.py donnees_histdata"""
import glob
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strategie import backtest  # noqa: E402

SPREAD = {"EURUSD": 0.7e-4, "GBPUSD": 1.2e-4}  # spread Capital.com démo constaté (EURUSD ~0,65 pip)
PERIODES = [("2015-20 (choix)", "2015", "2021"), ("2021-23", "2021", "2024"), ("2024-26", "2024", "2027")]


def charger(dossier, paire):
    parts = []
    for z in sorted(glob.glob(f"{dossier}/{paire}_*.zip")):
        with zipfile.ZipFile(z) as f:
            n = [x for x in f.namelist() if x.endswith(".csv")][0]
            parts.append(pd.read_csv(f.open(n), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"]))
    d = pd.concat(parts)
    d["t"] = pd.to_datetime(d.t, format="%Y%m%d %H%M%S") + pd.Timedelta(hours=5)  # EST fixe -> UTC
    return d.drop(columns="v").drop_duplicates("t").set_index("t").sort_index()


def melange(m, rng):
    """Mêmes bougies 1 min, ordre tiré au hasard dans chaque semaine : toute « structure » disparaît."""
    c, o = m.c.values, m.o.values
    ret = np.r_[0, np.diff(np.log(c))]
    up = np.log(m.h.values / np.maximum(o, c))
    dn = np.log(np.minimum(o, c) / m.l.values)
    wk = pd.factorize(m.index.to_period("W"))[0]
    idx = np.arange(len(c))
    for w in np.unique(wk):
        s = np.where(wk == w)[0]
        idx[s] = rng.permutation(s)
    r = ret[idx]
    r[0] = 0
    cc = c[0] * np.exp(np.cumsum(r))
    oo = np.r_[c[0], cc[:-1]]
    return pd.DataFrame({"o": oo, "h": np.maximum(oo, cc) * np.exp(up[idx]),
                         "l": np.minimum(oo, cc) / np.exp(dn[idx]), "c": cc}, index=m.index)


def resume(d, **cle):
    out = []
    for per, a, b in PERIODES:
        y = d[(d.entree_t >= a) & (d.entree_t < b)] if len(d) else d
        out.append(dict(cle, periode=per, trades=len(y), gagnants_pct=round((y.R > 0).mean() * 100, 1) if len(y) else 0,
                        R_moyen=round(y.R.mean(), 3) if len(y) else 0, R_total=round(y.R.sum(), 1) if len(y) else 0))
    return out


if __name__ == "__main__":
    dossier = sys.argv[1] if len(sys.argv) > 1 else "donnees_histdata"
    sortie = Path(__file__).resolve().parent / "resultats"
    sortie.mkdir(exist_ok=True)
    rng = np.random.default_rng(1)
    lignes, tous = [], []
    for p in SPREAD:
        m = charger(dossier, p)
        for nom, mm in (("vrais prix", m), ("prix mélangés", melange(m, rng))):
            for stop in ("structure", "zone"):
                for liq in ("egale", "simple"):
                    for frais in ("réels", "zéro"):
                        if nom == "prix mélangés" and frais == "réels":
                            continue
                        d = pd.DataFrame(backtest(mm, SPREAD[p] if frais == "réels" else 0.0, stop, liq))
                        lignes += resume(d, marche=p, prix=nom, stop=stop, liquidite=liq, frais=frais)
                        if nom == "vrais prix" and stop == "structure" and liq == "egale" and frais == "réels":
                            tous.append(d.assign(marche=p))
    pd.DataFrame(lignes).to_csv(sortie / "variantes.csv", index=False)
    pd.concat(tous).drop(columns="i_sortie").to_csv(sortie / "trades_copie_exacte.csv", index=False)
    print(pd.DataFrame(lignes).to_string())
