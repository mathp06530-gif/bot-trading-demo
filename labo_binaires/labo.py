"""LABO « OPTIONS BINAIRES 90-100 % » (13/12/2026, demande de Mathis).

Source : article Traders Union « 90-95-100 percent win rate strategies » (mis à jour le 11/12/2026).
L'article ne donne AUCUN réglage chiffré (ni période RSI, ni niveaux, ni règle d'entrée exacte). On reprend donc
ce qu'il décrit avec les réglages classiques, et on teste une PETITE grille de variantes :

  S1. « Triple confirmation » : divergence RSI + filtre de volatilité (pic d'ATR) + bougie de confirmation,
      bougies 5 min, expiration 5 / 15 / 30 min.
  S2. Keltner + divergence RSI, bougies 1 min, recouvrement Londres/New York (13 h-17 h UTC),
      expiration 1 / 5 / 30 min (prix hors du canal + divergence => pari du retour).
  S3. Zones de Fibonacci à l'ouverture de Londres (8 h) et de New York (9 h 30 heure de NY) :
      élan des 30 premières minutes, puis retour dans la zone 50 % / 61,8 % => pari dans le sens de l'élan.
  S4. « Systèmes 100 % » : pic de volume + déséquilibre acheteurs/vendeurs (volume agressif Binance),
      suivi ou contre-pied, expiration 1 / 5 / 30 min.

Autres articles du même genre (ajoutés à la demande de Mathis) :
  S5. IQ Option « RSI + Centre de gravité » (RSI 14 à 85/15, COG 10).
  S6. IQ Option « Canaux calmes » (ADX 20 sous 30 + RSI 70/30).
  S7. IQ Option « Vortex + TSI » (1 min).
  S8. Pocket Option « meilleure stratégie 1 min » (Bollinger + RSI par rapport à 50).
  S9. Quotex « méthode 1 min » (MM5/MM20 + RSI 30/70 + avalement, expiration 1 min).
  S10. « Stratégie 90 % » (MM20 + RSI qui sort de 30/70 + avalement).

Anti-triche :
  - réglage choisi sur 2020-2022 SEULEMENT, puis jugé tel quel sur 2023-2026 (jamais vu) ;
  - « prix mélangés » : on mélange l'ordre des bougies 1 min et on refait tout. Une vraie règle doit tomber à ~50 %.
    Toute variante > 53 % sur prix mélangés est jetée (règle validée par Mathis) ;
  - entrée 1 min en retard : la règle doit tenir si on clique un peu tard ;
  - option binaire : gagné si le prix de clôture à l'expiration est du bon côté ; égalité = remboursé (exclu) ;
  - version CFD : même entrée/sortie, spread Capital.com approximatif payé (EURUSD 0,6 pb, BTC 6 pb, ETH 10 pb).

Données : bougies 1 min Binance (EURUSDT, BTCUSDT, ETHUSDT), janvier 2020 -> novembre 2026.
Usage : python labo_binaires/labo.py <dossier_pkl> <sortie.json>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MARCHES = {"EURUSDT": 0.6, "BTCUSDT": 6.0, "ETHUSDT": 10.0}  # spread CFD en points de base (0,01 %)
COUPURE = pd.Timestamp("2023-01-01", tz="UTC")
RNG = np.random.default_rng(7)
RETARD = 0  # minutes de retard à l'entrée (test de robustesse : 1 min)


def melanger(d: pd.DataFrame) -> pd.DataFrame:
    """Mélange l'ordre des bougies 1 min (forme de chaque bougie gardée), mêmes horodatages."""
    c_prev = d.c.shift(1).fillna(d.o)
    gap = (d.o / c_prev).to_numpy()
    ho, lo, co = (d.h / d.o).to_numpy(), (d.l / d.o).to_numpy(), (d.c / d.o).to_numpy()
    v, tb = d.v.to_numpy(), d.tb.to_numpy()
    p = RNG.permutation(len(d))
    gap, ho, lo, co, v, tb = gap[p], ho[p], lo[p], co[p], v[p], tb[p]
    c = d.o.iloc[0] * np.cumprod(gap * co)
    o = c / co
    return pd.DataFrame({"t": d.t.to_numpy(), "o": o, "h": o * ho, "l": o * lo, "c": c, "v": v, "tb": tb})


def rsi(c: pd.Series, n=14):
    dc = c.diff()
    up = dc.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-dc.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def atr(b: pd.DataFrame, n):
    tr = pd.concat([b.h - b.l, (b.h - b.c.shift()).abs(), (b.l - b.c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def bougies(d1: pd.DataFrame, minutes: int) -> pd.DataFrame:
    if minutes == 1:
        return d1.set_index("t")
    g = d1.set_index("t").resample(f"{minutes}min", label="left", closed="left")
    b = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "v": g.v.sum(),
                      "tb": g.tb.sum()}).dropna()
    return b


def divergences(b: pd.DataFrame, r: pd.Series, n: int):
    """Baissière : nouveau plus haut sur n bougies mais RSI plus bas qu'au sommet précédent (qui était > 70)."""
    hh = b.h.shift(1).rolling(n).max()
    ll = b.l.shift(1).rolling(n).min()
    rmax = r.shift(1).rolling(n).max()
    rmin = r.shift(1).rolling(n).min()
    baisse = (b.h >= hh) & (r < rmax - 3) & (rmax > 70)
    hausse = (b.l <= ll) & (r > rmin + 3) & (rmin < 30)
    return hausse, baisse


def resultat(c1: pd.Series, temps_signal: pd.DatetimeIndex, sens: np.ndarray, expi: int):
    """temps_signal = heure de CLÔTURE de la bougie signal (aucun regard vers le futur).
    Entrée = prix à cet instant, sortie = prix à entrée + expiration (horloge c1 = prix à l'instant T)."""
    t0 = temps_signal + pd.Timedelta(minutes=RETARD)
    entree = c1.reindex(t0).to_numpy()
    sortie = c1.reindex(t0 + pd.Timedelta(minutes=expi)).to_numpy()
    ok = ~np.isnan(entree) & ~np.isnan(sortie)
    mvt = (sortie[ok] - entree[ok]) / entree[ok] * 1e4 * sens[ok]  # en points de base
    return temps_signal[ok], mvt


def s1(d1, c1):
    out = []
    b = bougies(d1, 5)
    r = rsi(b.c)
    vol = atr(b, 14) / atr(b, 14).rolling(100).median()
    fin = b.index + pd.Timedelta(minutes=5)  # heure de CLÔTURE de la bougie 5 min
    h = b.index.hour
    for n in (10, 20):
        hausse, baisse = divergences(b, r, n)
        for k in (1.0, 1.3):
            for sess in ("tout", "13-17"):
                f_sess = np.ones(len(b), bool) if sess == "tout" else ((h >= 13) & (h < 17))
                call = hausse & (vol > k) & (b.c > b.o) & f_sess
                put = baisse & (vol > k) & (b.c < b.o) & f_sess
                m = (call | put).to_numpy()
                sens = np.where(call.to_numpy(), 1, -1)[m]
                for e in (5, 15, 30):
                    t, mv = resultat(c1, pd.DatetimeIndex(fin[m]), sens, e)
                    out.append((f"S1 div{n} vol>{k} {sess} exp{e}", t, mv))
    return out


def s2(d1, c1):
    out = []
    b = d1.set_index("t")
    r = rsi(b.c)
    ema = b.c.ewm(span=20, adjust=False).mean()
    a = atr(b, 10)
    h = b.index.hour
    f_sess = (h >= 13) & (h < 17)
    for mult in (1.5, 2.0):
        haut, bas = ema + mult * a, ema - mult * a
        for conf in ("div14", "rsi70"):
            if conf == "div14":
                hausse, baisse = divergences(b, r, 14)
            else:
                hausse, baisse = r < 30, r > 70
            call = (b.c < bas) & hausse & f_sess
            put = (b.c > haut) & baisse & f_sess
            m = (call | put).to_numpy()
            sens = np.where(call.to_numpy(), 1, -1)[m]
            for e in (1, 5, 30):
                t, mv = resultat(c1, b.index[m] + pd.Timedelta(minutes=1), sens, e)
                out.append((f"S2 keltner{mult} {conf} exp{e}", t, mv))
    return out


def s3(d1, c1):
    out = []
    b = d1.set_index("t")
    sig = {}
    for nom, tz, hh, mm in (("Londres", "Europe/London", 8, 0), ("NY", "America/New_York", 9, 30)):
        loc = b.index.tz_convert(tz)
        mins = loc.hour * 60 + loc.minute - (hh * 60 + mm)
        jour = loc.normalize()
        fen = pd.DataFrame({"jour": jour, "m": mins, "o": b.o.to_numpy(), "h": b.h.to_numpy(), "l": b.l.to_numpy(),
                            "c": b.c.to_numpy()}, index=b.index)
        fen = fen[(fen.m >= 0) & (fen.m < 90)]
        for f in (0.5, 0.618):
            ts, ss = [], []
            for _, g in fen.groupby("jour", sort=False):
                ouv = g[g.m < 30]
                apres = g[g.m >= 30]
                if len(ouv) < 25 or len(apres) < 30:
                    continue
                hi, lo = ouv.h.max(), ouv.l.min()
                rng = hi - lo
                if rng <= 0:
                    continue
                if ouv.c.iloc[-1] > ouv.o.iloc[0]:
                    touche = apres[apres.l <= hi - f * rng]
                    s = 1
                else:
                    touche = apres[apres.h >= lo + f * rng]
                    s = -1
                if len(touche):
                    ts.append(touche.index[0] + pd.Timedelta(minutes=1))
                    ss.append(s)
            sig[(nom, f)] = (pd.DatetimeIndex(ts), np.array(ss))
    for (nom, f), (ts, ss) in sig.items():
        for e in (5, 15, 30):
            t, mv = resultat(c1, ts, ss, e)
            out.append((f"S3 fibo{f} {nom} exp{e}", t, mv))
    return out


def s4(d1, c1):
    out = []
    b = d1.set_index("t")
    moy = b.v.shift(1).rolling(60).mean()
    part = b.tb / b.v.replace(0, np.nan)
    for k in (3, 5):
        pic = b.v > k * moy
        for mode in ("suivi", "contre"):
            call = pic & (part > 0.65)
            put = pic & (part < 0.35)
            m = (call | put).to_numpy()
            sens = np.where(call.to_numpy(), 1, -1)[m] * (1 if mode == "suivi" else -1)
            for e in (1, 5, 30):
                t, mv = resultat(c1, b.index[m] + pd.Timedelta(minutes=1), sens, e)
                out.append((f"S4 volume>{k}x {mode} exp{e}", t, mv))
    return out


# ---------- Stratégies trouvées dans d'autres articles du même genre ----------

def sortir(c1, b, call, put, minutes, exps, nom):
    call, put = call.fillna(False).to_numpy(bool), put.fillna(False).to_numpy(bool)
    m = call | put
    sens = np.where(call, 1, -1)[m]
    fin = b.index[m] + pd.Timedelta(minutes=minutes)
    out = []
    for e in exps:
        t, mv = resultat(c1, pd.DatetimeIndex(fin), sens, e)
        out.append((f"{nom} exp{e}", t, mv))
    return out


def croise_haut(a, b_):
    return (a > b_) & (a.shift() <= b_.shift())


def s5(d1, c1):
    """IQ Option « RSI + Centre de gravité » : RSI 14 (85/15), COG 10 ; CALL si RSI proche de 15 et COG croise
    sa ligne signal vers le haut ; PUT à l'inverse. Expiration non donnée -> plusieurs testées."""
    out = []
    for minutes, exps in ((1, (1, 5, 15)), (5, (5, 15, 30))):
        b = bougies(d1, minutes)
        r = rsi(b.c)
        num = sum((i + 1) * b.c.shift(i) for i in range(10))
        cg = -num / b.c.rolling(10).sum()
        sg = cg.shift()
        for seuil in (15, 20):
            call = croise_haut(cg, sg) & (r.rolling(3).min() <= seuil)
            put = croise_haut(sg, cg) & (r.rolling(3).max() >= 100 - seuil)
            out += sortir(c1, b, call, put, minutes, exps, f"S5 RSI+COG {seuil} {minutes}m")
    return out


def adx(b, n):
    up, dn = b.h.diff(), -b.l.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    mdm = dn.where((dn > up) & (dn > 0), 0.0)
    a = atr(b, n)
    pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / a
    mdi = 100 * mdm.ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False).mean()


def s6(d1, c1):
    """IQ Option « Canaux calmes » : ADX 20 sous 30 (marché calme) ; RSI touche 30 -> CALL, touche 70 -> PUT."""
    out = []
    for minutes, exps in ((1, (1, 5, 15)), (5, (5, 15, 30))):
        b = bougies(d1, minutes)
        r, calme = rsi(b.c), adx(b, 20) < 30
        call = (r <= 30) & (r.shift() > 30) & calme
        put = (r >= 70) & (r.shift() < 70) & calme
        out += sortir(c1, b, call, put, minutes, exps, f"S6 ADX<30+RSI {minutes}m")
    return out


def s7(d1, c1):
    """IQ Option « Vortex + TSI », 1 min : VI+ croise VI- vers le haut ET TSI croise sa ligne signal vers le haut
    (dans les 2 mêmes bougies) -> CALL ; l'inverse -> PUT. Réglages classiques : Vortex 14, TSI 25/13/13."""
    b = bougies(d1, 1)
    tr = pd.concat([b.h - b.l, (b.h - b.c.shift()).abs(), (b.l - b.c.shift()).abs()], axis=1).max(axis=1)
    vip = (b.h - b.l.shift()).abs().rolling(14).sum() / tr.rolling(14).sum()
    vim = (b.l - b.h.shift()).abs().rolling(14).sum() / tr.rolling(14).sum()
    m = b.c.diff()
    tsi = 100 * m.ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean() / \
        m.abs().ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean()
    sg = tsi.ewm(span=13, adjust=False).mean()
    vh, th = croise_haut(vip, vim), croise_haut(tsi, sg)
    vb, tb_ = croise_haut(vim, vip), croise_haut(sg, tsi)
    fen = lambda x: x.astype(float).rolling(2).max() > 0
    call = (vh | th) & fen(vh) & fen(th)
    put = (vb | tb_) & fen(vb) & fen(tb_)
    return sortir(c1, b, call, put, 1, (1, 5), "S7 Vortex+TSI 1m")


def s8(d1, c1):
    """Pocket Option « meilleure stratégie 1 min » : bougie qui touche la bande de Bollinger haute et repart vers le
    bas + RSI au-dessus de 50 -> PUT ; l'inverse -> CALL. Réglages classiques Bollinger 20/2, RSI 14."""
    b = bougies(d1, 1)
    r = rsi(b.c)
    mm, et = b.c.rolling(20).mean(), b.c.rolling(20).std()
    put = (b.h >= mm + 2 * et) & (b.c < b.o) & (r > 50)
    call = (b.l <= mm - 2 * et) & (b.c > b.o) & (r < 50)
    return sortir(c1, b, call, put, 1, (1, 5), "S8 Bollinger+RSI50 1m")


def avalement(b):
    haus = (b.c > b.o) & (b.c.shift() < b.o.shift()) & (b.c >= b.o.shift()) & (b.o <= b.c.shift())
    bais = (b.c < b.o) & (b.c.shift() > b.o.shift()) & (b.c <= b.o.shift()) & (b.o >= b.c.shift())
    return haus, bais


def s9(d1, c1):
    """Quotex « méthode 1 min » : croisement MM5/MM20 + RSI qui ressort de 30 (ou repasse sous 70) + avalement,
    entrée à la clôture de la bougie de confirmation, expiration 1 min (1:1)."""
    b = bougies(d1, 1)
    r = rsi(b.c)
    m5, m20 = b.c.rolling(5).mean(), b.c.rolling(20).mean()
    haus, bais = avalement(b)
    rec = lambda x: x.astype(float).rolling(5).max() > 0
    call = rec(croise_haut(m5, m20)) & rec(croise_haut(r, pd.Series(30.0, index=r.index))) & haus
    put = rec(croise_haut(m20, m5)) & rec(croise_haut(pd.Series(70.0, index=r.index), r)) & bais
    return sortir(c1, b, call, put, 1, (1, 5), "S9 MM5/20+RSI+avalement 1m")


def s10(d1, c1):
    """« Stratégie 90 % » (blog Pocket Option) : le prix passe au-dessus de la MM20 + RSI sort de la survente
    (< 30 puis remonte) + avalement haussier -> CALL ; l'inverse -> PUT. Expirations 1, 5, 15 min."""
    out = []
    for minutes in (1, 5):
        b = bougies(d1, minutes)
        r = rsi(b.c)
        m20 = b.c.rolling(20).mean()
        haus, bais = avalement(b)
        rec = lambda x: x.astype(float).rolling(5).max() > 0
        call = rec(croise_haut(b.c, m20)) & rec(r < 30) & (r > 30) & haus
        put = rec(croise_haut(m20, b.c)) & rec(r > 70) & (r < 70) & bais
        out += sortir(c1, b, call, put, minutes, (1, 5, 15) if minutes == 1 else (5, 15, 30),
                      f"S10 MM20+RSI+avalement {minutes}m")
    return out


def stats(t, mv, spread):
    gagne, perdu = (mv > 0).sum(), (mv < 0).sum()
    n = gagne + perdu
    return {"n": int(n), "egalites": int((mv == 0).sum()),
            "reussite": round(100 * gagne / n, 2) if n else None,
            "cfd_net_pb": round(float((mv - spread).mean()), 2) if len(mv) else None}


def analyser(d1, spread):
    c1 = d1.set_index("t").c
    c1.index = c1.index + pd.Timedelta(minutes=1)  # le prix « à l'heure T » = clôture de la minute qui finit à T
    res = {}
    for fn in (s1, s2, s3, s4, s5, s6, s7, s8, s9, s10):
        for nom, t, mv in fn(d1, c1):
            avant = t < COUPURE
            res[nom] = {"2020-22": stats(t[avant], mv[avant], spread), "2023-26": stats(t[~avant], mv[~avant], spread),
                        "tout": stats(t, mv, spread)}
    return res


if __name__ == "__main__":
    dossier, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    tout = {}
    for marche, spread in MARCHES.items():
        d1 = pd.read_pickle(dossier / f"{marche}.pkl").reset_index(drop=True)
        print(marche, "vrais prix", flush=True)
        RETARD = 0
        vrai = analyser(d1, spread)
        print(marche, "entrée 1 min en retard", flush=True)
        RETARD = 1
        retard = analyser(d1, spread)
        RETARD = 0
        print(marche, "prix mélangés", flush=True)
        mel = analyser(melanger(d1), spread)
        tout[marche] = {"vrai": vrai, "retard1": retard, "melange": mel}
    sortie.write_text(json.dumps(tout, indent=1, ensure_ascii=False))
    print("ok")
