"""Coordonner les spécialistes : chacun seul, équipe côte à côte, chef unique, chef + veto de l'IA, bot fusionné.

Tout est réglé sur 2022-2023 (poids = même risque pour chacun) ; 2024 -> 11/2026 est l'examen.
Comptés : 0,05 % à chaque achat ou vente, vrais frais de financement, cryptos disparues comprises.
Témoin : 500 fois les mêmes positions décalées dans le temps au hasard.
"""
import json
import os
import pickle
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import specialistes as sp
from .donnees import CACHE
from .predire import ICI

DEV = ("2022-01-01", "2024-01-01")
EXA = ("2024-01-01", "2026-12-01")
PAR_AN = 6 * 365
RETARD = int(os.environ.get("RETARD", 1))
FILS = int(os.environ.get("FILS", 4))  # cœurs par IA


def notes():
    p = os.path.join(CACHE, "notes.pkl")
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    P = sp.panneau()
    J = sp.jour(P)
    idx = P["close"].index
    N, corr = {}, None
    t0 = time.time()
    N["Tendance multi-vitesses"] = sp.vers_4h(sp.carver(J), idx)
    N["Cassures 9 durées"] = sp.vers_4h(sp.donchian(J), idx)
    s, x = sp.tortue(J)
    N["Tortue"] = sp.vers_4h(s, idx)
    corr = (x / J["close"] - 1)
    corr.index = corr.index + pd.Timedelta(hours=20)
    corr = corr.reindex(idx).fillna(0)
    N["EMA 4 h"] = sp.ema4h(P)
    print("règles", round(time.time() - t0), flush=True)
    N["IA classement"] = sp.vers_4h(sp.classement(P, J), idx)
    print("classement", round(time.time() - t0), flush=True)
    N["IA bougie 4 h"], vote = sp.bougie4h(P)
    print("bougie", round(time.time() - t0), flush=True)
    r = (N, corr, vote)
    pickle.dump(r, open(p, "wb"))
    return r


class Marche:
    def __init__(self, P):
        c = P["close"]
        self.idx, self.U = c.index, P["univers"].to_numpy()
        self.R = c.pct_change(fill_method=None).fillna(0).to_numpy()
        self.F = P["fin"].to_numpy()
        v = c.pct_change(fill_method=None).ewm(span=180, min_periods=120).std() * np.sqrt(6)
        self.echelle = (0.02 / v.clip(lower=0.01)).fillna(0).to_numpy() / sp.N_TOP

    def positions(self, S, tampon=0.25):
        """Note -> position. Taille plus petite si la crypto est agitée ; on ne bouge que si l'écart dépasse le tampon."""
        T = np.nan_to_num(np.clip(np.asarray(S, float), -2, 2)) * self.U
        W, cur, ech = np.zeros(T.shape), np.zeros(T.shape[1]), np.zeros(T.shape[1])
        for t in range(len(T)):
            bouge = (np.abs(T[t] - cur) > tampon) | ((T[t] == 0) & (cur != 0))
            ech = np.where(bouge, self.echelle[t], ech)
            cur = np.where(bouge, T[t], cur)
            W[t] = cur * ech
        return np.roll(W, RETARD, axis=0)  # prudence : l'ordre part une bougie de 4 h après le signal

    def pnl(self, W, corr=None):
        g = np.zeros(len(W))
        avant = W[:-1]
        g[1:] = (avant * self.R[1:]).sum(1) - (avant * self.F[1:]).sum(1)
        if corr is not None:
            g[1:] += (avant * corr[1:]).sum(1)
        return pd.Series(g - self.cout(W), self.idx)

    def cout(self, W):
        """Frais des ordres, y compris le petit rééquilibrage nécessaire pour garder la taille prévue quand le prix bouge."""
        derive = np.zeros_like(W)
        derive[1:] = W[:-1] * self.R[1:]
        ordre = np.zeros_like(W)
        ordre[1:] = W[1:] - W[:-1] - derive[1:]
        return np.abs(ordre).sum(1) * sp.COTE


def mesures(r, k):
    """r mis à 20 % de volatilité par an grâce au réglage k (calculé sur 2022-2023 seulement)."""
    j = (r * k).resample("1D").sum()
    e = (1 + j).cumprod()
    m = (1 + j).resample("ME").prod() - 1
    ans = len(j) / 365
    return {"sharpe": round(float(j.mean() / j.std() * np.sqrt(365)), 2), "par_an_pct": round(100 * (e.iloc[-1] ** (1 / ans) - 1), 1),
            "pire_baisse_pct": round(100 * float((e / e.cummax()).min() - 1), 1), "mois_gagnants_pct": round(100 * float((m > 0).mean())),
            "annees": {int(a): round(100 * float((1 + x).prod() - 1), 1) for a, x in j.groupby(j.index.year)},
            "cent_euros": round(100 * float(e.iloc[-1]))}


def tableau(N, P, U, jours):
    """Ce que voit l'IA unique : une ligne par crypto et par jour (00 h UTC), et la réponse à trouver."""
    c = P["close"]
    lr = np.log(c).diff()
    v = lr.ewm(span=180, min_periods=120).std()
    X = {k: s for k, s in N.items()}
    for n in (6, 18, 42, 180, 540):
        X[f"m{n}"] = np.log(c / c.shift(n)) / v / np.sqrt(n)
    X["vol"] = v.where(U).rank(axis=1, pct=True)
    X["fin"] = P["fin"].shift(1).rolling(42).mean()
    btc = pd.DataFrame({k: X[k]["BTCUSDT"] for k in ("m42", "m180")})
    masque = U.copy()
    masque.iloc[np.arange(len(U)) % 6 != 5] = False
    lignes = masque.stack()
    lignes = lignes[lignes].index
    A = pd.DataFrame({k: s.stack(future_stack=True).reindex(lignes) for k, s in X.items()}).astype("float32")
    t = lignes.get_level_values(0)
    A["btc7"], A["btc30"] = btc.m42.reindex(t).to_numpy(), btc.m180.reindex(t).to_numpy()
    h = 6 * jours
    y = (np.log(c.shift(-h) / c) / v / np.sqrt(h)).clip(-4, 4).stack(future_stack=True).reindex(lignes)
    return A, y, t, lignes


def fusion(N, P, U, jours=3, graine=0, placebo=False, ailleurs=None):
    """Bot unique : une seule IA reçoit toutes les notes + des infos de marché et décide seule (`jours` devant)."""
    A, y, t, lignes = tableau(N, P, U, jours)
    A2, _, t2, lignes2 = tableau(*ailleurs, jours) if ailleurs else (A, y, t, lignes)  # apprendre ici, prédire ailleurs
    if placebo:  # témoin : on mélange les réponses entre les jours, il n'y a plus rien à apprendre
        j = t.unique()
        k = pd.Series(np.random.default_rng(graine).permutation(j), j)
        y = pd.Series(y.reindex(pd.MultiIndex.from_arrays([k.loc[t].to_numpy(), lignes.get_level_values(1)])).to_numpy(), lignes)
    out = pd.Series(np.nan, lignes2)
    for a in pd.date_range("2022-01-01", "2026-07-01", freq="6MS", tz="UTC"):
        app = (t < a - pd.Timedelta(days=jours + 1)) & y.notna().to_numpy()
        te = (t2 >= a) & (t2 < a + pd.DateOffset(months=6))
        ap, z = 0, 0
        for g in range(3):
            m = lgb.LGBMRegressor(n_estimators=150, learning_rate=.03, num_leaves=8, min_child_samples=300, subsample=.6, subsample_freq=1,
                                  colsample_bytree=.5, reg_lambda=20, n_jobs=FILS, verbose=-1, random_state=100 * graine + g).fit(A[app], y[app])
            z = z + m.predict(A2[te])
            ap = ap + m.predict(A[app])
        out[te] = z / (2 * np.std(ap))
    c = (ailleurs[1] if ailleurs else P)["close"]
    return out.unstack().reindex(index=c.index, columns=c.columns).ffill(limit=5).clip(-1, 1)


def main():
    P = sp.panneau()
    N, corr, vote = notes()
    N = {k: s.reindex(columns=P["close"].columns) for k, s in N.items()}
    M = Marche(P)
    idx = M.idx
    dev, exa = (idx >= DEV[0]) & (idx < DEV[1]), (idx >= EXA[0]) & (idx < EXA[1])
    std = lambda r: r[dev].resample("1D").sum().std() * np.sqrt(365)
    W, G = {}, {}
    for k, s in N.items():
        W[k] = M.positions(s, 0.25 if k != "IA bougie 4 h" else 0)
        G[k] = M.pnl(W[k], corr.to_numpy() if k == "Tortue" and not RETARD else None)
    # poids : même risque pour chaque bot, mesuré sur 2022-2023 ; un bot perdant en 2022-2023 n'entre pas dans l'équipe
    garde = [k for k in N if G[k][dev].mean() > 0]
    poids = {k: 1 / std(G[k]) for k in N}
    pm = np.mean([poids[k] for k in garde])
    G["ÉQUIPE côte à côte (chacun son compte)"] = sum(G[k] * poids[k] / pm for k in garde) / len(garde)
    W["ÉQUIPE côte à côte (chacun son compte)"] = sum(W[k] * poids[k] / pm for k in garde) / len(garde)
    S = sum(N[k].fillna(0) * poids[k] / pm for k in garde) / len(garde)
    nom = "CHEF unique (moyenne des notes)"
    W[nom] = M.positions(S, 0.1)
    G[nom] = M.pnl(W[nom])
    v = vote.reindex(index=idx, columns=S.columns).fillna(0).rolling(6, min_periods=1).mean()
    nom = "CHEF + veto de l'IA bougie"
    W[nom] = M.positions(S.where(np.sign(S) * np.sign(v) >= 0, S * .5), 0.1)
    G[nom] = M.pnl(W[nom])
    nom = "BOT FUSIONNÉ (une seule IA)"
    W[nom] = M.positions(fusion(N, P, P["univers"]), 0.25)
    G[nom] = M.pnl(W[nom])
    b = np.zeros(M.R.shape)
    b[:, list(P["close"].columns).index("BTCUSDT")] = 1
    W["Garder du Bitcoin"], G["Garder du Bitcoin"] = b, M.pnl(b)
    g = np.random.default_rng(0)
    e = np.flatnonzero(exa)
    dec = g.integers(360, len(e) - 360, 500)
    R, F = M.R[e], M.F[e]
    out = {}
    for k in G:
        c = 0.20 / std(G[k])
        o = {"dev": mesures(G[k][dev], c), "examen": mesures(G[k][exa], c), "garde": k in garde}
        w = W[k][e]
        if k != "Garder du Bitcoin":
            cout = M.cout(W[k])[e]
            sh = []
            for d in dec:
                x = np.roll(w, d, axis=0)
                r = (x[:-1] * (R[1:] - F[1:])).sum(1) - np.roll(cout, d)[1:]
                sh.append(r.mean() / r.std() * np.sqrt(PAR_AN))
            o["hasard_sharpe_median"], o["mieux_que_hasard_pct"] = round(float(np.median(sh)), 2), round(100 * float(np.mean(o["examen"]["sharpe"] > np.array(sh))), 1)
        o["rotation_par_an"] = round(float(np.abs(np.diff(w, axis=0)).sum() / np.abs(w).sum(1).mean() / (len(e) / PAR_AN)), 0)
        out[k] = o
        print(f"{k[:42]:42} garde={o['garde']!s:5} DEV {o['dev']['sharpe']:5} | EXA Sh {o['examen']['sharpe']:5} {o['examen']['par_an_pct']:6}%/an baisse {o['examen']['pire_baisse_pct']}% mois+ {o['examen']['mois_gagnants_pct']}% {o['examen']['annees']} hasard {o.get('hasard_sharpe_median')} bat {o.get('mieux_que_hasard_pct')}% rot {o['rotation_par_an']}", flush=True)
    q = pd.DataFrame({k: G[k][exa].resample("1D").sum() for k in N})
    print(q.corr().round(2).to_string())
    json.dump(out, open(os.path.join(ICI, "resultats", "equipe.json"), "w"), ensure_ascii=False, indent=1)
    pickle.dump({k: G[k] * 0.20 / std(G[k]) for k in G}, open(os.path.join(CACHE, "pnl.pkl"), "wb"))


if __name__ == "__main__":
    main()
