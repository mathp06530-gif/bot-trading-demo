"""Les bots spécialistes. Chacun rend une note par crypto et par bougie de 4 h, de -1 (vendre) à +1 (acheter).

La note de la ligne t n'utilise que des prix connus à la clôture t ; elle est tradée sur la bougie suivante.
"""
import os
import pickle
from concurrent.futures import ThreadPoolExecutor

import lightgbm as lgb
import numpy as np
import pandas as pd

from .donnees import CACHE, bougies, financement, regrouper
from .predire import ias, indices

HORS = {"USDCUSDT", "BUSDUSDT", "FDUSDUSDT", "BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT", "ALLUSDT", "TUSDUSDT", "USD1USDT"}
N_TOP, COTE = 20, 0.0005
FILS = int(os.environ.get("FILS", 4))


def panneau(rangs=(0, N_TOP)):
    """Prix de tous les contrats + univers : les 20 cryptos les plus échangées, refait chaque mois sur le passé."""
    p = os.path.join(CACHE, "panneau.pkl" if rangs == (0, N_TOP) else f"panneau-{rangs[0]}-{rangs[1]}.pkl")
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    D = {}
    for f in sorted(os.listdir(os.path.join(CACHE, "4h"))):
        s, d = f[:-4], bougies(f[:-4], "4h")
        if s in HORS or d is None or len(d) < 6 * 60:
            continue
        we = d.index.dayofweek >= 5
        if d.volume[we].mean() < 0.4 * d.volume[~we].mean():  # actions, or, indices : ce ne sont pas des cryptos
            continue
        D[s] = d
    idx = pd.date_range("2020-01-01", "2026-11-30 20:00", freq="4h", tz="UTC")
    V = pd.DataFrame({s: d.volume for s, d in D.items()}).reindex(idx)
    med = V.rolling(180, min_periods=180).median()
    age = V.notna().cumsum() >= 360
    U = pd.DataFrame(False, idx, V.columns)
    for m in pd.date_range("2020-03-01", "2026-11-01", freq="MS", tz="UTC"):
        i = idx.get_loc(m) - 1  # dernière bougie du mois d'avant
        x = med.iloc[i][age.iloc[i] & V.iloc[i].notna()].nlargest(rangs[1]).iloc[rangs[0]:]
        U.loc[(idx >= idx[i]) & (idx < m + pd.offsets.MonthBegin(1) - pd.Timedelta(hours=4)), x.index] = True
    gard = U.columns[U.any()]
    P = {k: pd.DataFrame({s: D[s][k] for s in gard}).reindex(idx) for k in ("open", "high", "low", "close", "volume", "achats", "nb")}
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(financement, gard))
    F = {}
    for s in gard:
        f = financement(s)
        f = f.groupby(f.index.round("4h")).sum() if len(f) else f
        F[s] = f.reindex(idx).fillna(0) if len(f) else pd.Series(0.0, idx)
    # taux payé à l'heure h par qui tient la position pendant la bougie qui finit à h : ligne h - 4 h
    P["fin"] = pd.DataFrame(F).shift(-1).fillna(0)
    P["univers"] = U[gard]
    pickle.dump(P, open(p, "wb"))
    return P


def jour(P):
    q = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "achats": "sum"}
    return {k: P[k].resample("1D").agg(a) if a != "sum" else P[k].resample("1D").sum(min_count=1) for k, a in q.items()}


def vers_4h(S, idx):
    """Note du jour J (connue à la clôture, soit la bougie de 20 h) tenue pendant les 24 h suivantes."""
    S = S.copy()
    S.index = S.index + pd.Timedelta(hours=20)
    return S.reindex(idx).ffill(limit=6)


def carver(J):
    """Tendance à plusieurs vitesses (Rob Carver) : 4 couples de moyennes, notes plafonnées puis moyennées."""
    c = J["close"]
    v = c.diff().ewm(span=32, min_periods=20).std()
    N = []
    for r, k in ((8, 5.95), (16, 4.10), (32, 2.79), (64, 1.91)):  # échelles publiées dans « Systematic Trading »
        f = (c.ewm(span=r, min_periods=r).mean() - c.ewm(span=4 * r, min_periods=2 * r).mean()) / v * k
        N.append(f.clip(-20, 20))
    return sum(x.fillna(0) for x in N) / len(N) / 20


def donchian(J):
    """Cassures sur 9 durées, achat seulement, stop suiveur au milieu du canal (Zarattini, Pagani, Barbon)."""
    c = J["close"]
    tot = 0
    for n in (5, 10, 20, 30, 60, 90, 150, 250, 360):
        h, b = c.rolling(n).max().to_numpy(), c.rolling(n).min().to_numpy()
        x, mid = c.to_numpy(), (h + b) / 2
        pos, stop = np.zeros(x.shape), np.full(x.shape[1], np.nan)
        en = np.zeros(x.shape[1], bool)
        for t in range(1, len(x)):
            sort = en & ~(x[t] > stop)
            en &= ~sort
            stop = np.where(en, np.fmax(stop, mid[t]), np.nan)
            ent = ~en & ~sort & (x[t] >= h[t]) & (h[t] > h[t - 1])
            en |= ent
            stop = np.where(ent, mid[t], stop)
            pos[t] = en
        tot = tot + pos
    return pd.DataFrame(tot / 9, c.index, c.columns)


def tortue(J):
    """Notre Tortue : cassure 30 jours dans le sens de la moyenne 200, stop 2 %, sortie cassure 15 jours.
    Rend la note et la correction de prix les jours où le stop saute en cours de journée."""
    c, h, l = J["close"], J["high"], J["low"]
    H, B = h.rolling(30).max().shift(1).to_numpy(), l.rolling(30).min().shift(1).to_numpy()
    H2, B2 = h.rolling(15).max().shift(1).to_numpy(), l.rolling(15).min().shift(1).to_numpy()
    m = c.ewm(span=200, min_periods=60).mean().to_numpy()
    c_, h_, l_ = c.to_numpy(), h.to_numpy(), l.to_numpy()
    pos = np.zeros(c_.shape)
    sorties = np.full(c_.shape, np.nan)
    for j in range(c_.shape[1]):
        s = 0
        for t in range(1, len(c_)):
            if s and (l_[t, j] <= e * .98 if s > 0 else h_[t, j] >= e * 1.02):
                sorties[t, j], s = e * (1 - .02 * s), 0
                continue
            if s and not (c_[t, j] >= B2[t, j] if s > 0 else c_[t, j] <= H2[t, j]):
                s = 0
            elif not s:
                s = 1 if c_[t, j] > H[t, j] and c_[t, j] > m[t, j] else -1 if c_[t, j] < B[t, j] and c_[t, j] < m[t, j] else 0
                e = c_[t, j]
            pos[t, j] = s
    return pd.DataFrame(pos, c.index, c.columns), pd.DataFrame(sorties, c.index, c.columns)


def ema4h(P):
    """Croisement EMA 9/21 dans le sens de l'EMA 200 en 4 h (meilleur bot vidéo sur 2018-2022), sans stop serré."""
    c = P["close"]
    a, b, m = (c.ewm(span=n, min_periods=n).mean() for n in (9, 21, 200))
    return ((a > b) & (c > m)).astype(float) - ((a < b) & (c < m)).astype(float)


def _r(x):
    return x.rank(axis=1, pct=True)


def formules(J, U):
    """Informations pour l'IA de classement : 16 formules courtes tirées des 101 de WorldQuant + élan, volatilité, volume."""
    _r = lambda x: x.where(U).rank(axis=1, pct=True)  # rangs dans l'univers du jour seulement
    o, h, l, c, v = (J[k] for k in ("open", "high", "low", "close", "volume"))
    r = c.pct_change(fill_method=None)
    vw = (h + l + c) / 3
    adv = v.rolling(20).mean()
    lv = np.log(v.replace(0, np.nan))
    F = {
        "a2": -_r(lv.diff(2)).rolling(6).corr(_r((c - o) / o)),
        "a3": -_r(o).rolling(10).corr(_r(v)),
        "a4": -_r(l).rolling(9).rank(pct=True),
        "a6": -o.rolling(10).corr(v),
        "a9": -r.where((r.rolling(5).min() <= 0) & (r.rolling(5).max() >= 0), -r),
        "a12": np.sign(v.diff()) * -r,
        "a13": -_r(_r(c).rolling(5).cov(_r(v))),
        "a33": _r(o / c - 1),
        "a34": _r(1 - _r(r.rolling(2).std() / r.rolling(5).std())) + _r(1 - _r(r)),
        "a40": -_r(h.rolling(10).std() / c) * h.rolling(10).corr(v),
        "a41": np.sqrt(h * l) / vw - 1,
        "a42": _r(vw - c) / _r(vw + c),
        "a44": -h.rolling(5).corr(_r(v)),
        "a53": -(((c - l) - (h - c)) / (c - l).replace(0, np.nan)).diff(9),
        "a55": -_r((c - l.rolling(12).min()) / (h.rolling(12).max() - l.rolling(12).min())).rolling(6).corr(_r(v)),
        "a101": (c - o) / (h - l + 1e-12),
        "flux5": (2 * J["achats"] / v.replace(0, np.nan) - 1).rolling(5).mean(),
        "vol30": r.rolling(30).std(), "liq": np.log(adv), "vv": (v / adv),
        "haut90": c / h.rolling(90, min_periods=30).max(),
    }
    for n in (1, 3, 7, 14, 30, 60, 90):
        F[f"m{n}"] = c.pct_change(n, fill_method=None)
    return F


def classement(P, J):
    """IA LightGBM façon Numerai : classe les cryptos de l'univers sur les 5 jours suivants, réentraînée tous les 6 mois."""
    U = P["univers"].iloc[5::6]
    U.index = U.index.floor("D")
    U = U.reindex(J["close"].index).fillna(False).astype(bool)
    F = {k: _r(x.where(U)) for k, x in formules(J, U).items()}
    X = pd.DataFrame({k: x.stack(future_stack=True) for k, x in F.items()})
    c = J["close"].ffill(limit=1)
    fut = (c.shift(-5) / c - 1).where(U)
    y = _r(fut).stack(future_stack=True)
    dans = U.stack(future_stack=True).to_numpy()
    X, y = X[dans], y[dans]
    d = X.index.get_level_values(0)
    note = pd.Series(np.nan, X.index)
    for a in pd.date_range("2021-01-01", "2026-07-01", freq="6MS", tz="UTC"):
        app = (d < a - pd.Timedelta(days=6)) & y.notna().to_numpy()
        te = (d >= a) & (d < a + pd.DateOffset(months=6))
        for g in range(3):
            m = lgb.LGBMRegressor(n_estimators=150, learning_rate=0.03, num_leaves=8, min_child_samples=200, subsample=.6,
                                  subsample_freq=1, colsample_bytree=.4, reg_lambda=20, n_jobs=FILS, verbose=-1, random_state=g)
            m.fit(X[app], y[app])
            note[te] = note[te].fillna(0) + m.predict(X[te])
    S = _r(note.unstack()).reindex(columns=c.columns, index=c.index)
    return ((S - .5) * 2).rolling(3, min_periods=1).mean()


def bougie4h(P):
    """Vote des 4 IA sur la prochaine bougie de 4 h (tout l'univers), joué seulement sur les 5 % de moments les plus sûrs
    (seuil = celui des prédictions de l'année précédente)."""
    U = P["univers"]
    cles = ("open", "high", "low", "close", "volume", "achats", "nb")
    fb = indices(pd.DataFrame({k: P[k]["BTCUSDT"] for k in cles}).dropna())
    T = []
    for s in U.columns:
        d = pd.DataFrame({k: P[k][s] for k in cles}).dropna()
        f = indices(d, fb).astype("float32")
        f["ret"] = d.close.shift(-1) / d.close - 1
        f["s"] = s
        T.append(f[U[s].reindex(f.index)].dropna(subset=[c for c in f if c != "ret"]))
    T = pd.concat(T).sort_index(kind="stable")
    X, y = T.drop(columns=["ret", "s"]), (T.ret > 0).to_numpy()
    an = T.index.year
    vote = pd.Series(np.nan, range(len(T)))
    for a in range(2021, 2027):
        app = np.flatnonzero((T.index < pd.Timestamp(f"{a}-01-01", tz="UTC") - pd.Timedelta(hours=8)) & T.ret.notna().to_numpy())
        te = np.flatnonzero(an == a)
        z = 0
        for m in ias(len(app)).values():
            m.fit(X.iloc[app], y[app])
            z = z + (m.predict_proba(X.iloc[te])[:, 1] - .5) / 4
        vote.iloc[te] = z
    N = pd.Series(0.0, range(len(T)))
    for a in range(2022, 2027):
        s = vote[an == a - 1].abs().quantile(.95)
        k = (an == a) & (vote.abs() > s)
        N[k] = np.sign(vote[k])
    note = pd.DataFrame({"t": T.index, "s": T.s.to_numpy(), "n": N.to_numpy(), "v": vote.to_numpy()})
    f = lambda k: note.pivot(index="t", columns="s", values=k).reindex(index=U.index, columns=U.columns)
    return f("n").fillna(0), f("v")
