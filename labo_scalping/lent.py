"""Stratégies crypto en bougies 15 min, 30 min, 1 h, 4 h : peu de trades, mouvements plus grands
(demande de Mathis : que les frais pèsent peu). Mêmes données et règles que labo.py.
Familles (toutes publiées / très utilisées en crypto) :
 1. Cassure de canal (Donchian / « tortues ») : achat quand la clôture dépasse le plus haut des N
    dernières bougies (vente symétrique), stop m x ATR, sortie sur le canal opposé N/2 ou suiveur ATR.
    Filtre optionnel : seulement dans le sens de la moyenne 200.
 2. « Cassure de volatilité » de Larry Williams (très utilisée par les bots crypto coréens) :
    achat si le prix dépasse l'ouverture du jour UTC + k x amplitude de la veille, sortie à la
    clôture du jour (1 trade/jour max).
 3. Momentum intrajournalier (Wen et al. 2022, « Intraday return predictability in the
    cryptocurrency markets ») : le sens de la 1re demi-heure (00:00-00:30 UTC) prédit la dernière
    (23:30-24:00) ; on teste aussi la dernière heure / 4 h.
Exécution : ordres au marché à l'ouverture de la bougie suivante, taker 0,055 % + glissement,
financement compté 0,01 % par tranche de 8 h tenue. Apprentissage 2021-23, examen 2024-26,
témoin prix mélangés.
Usage : python lent.py DOSSIER_BOUGIES SORTIE"""
import sys, json, itertools, numpy as np
from pathlib import Path
from numba import njit
sys.path.insert(0, str(Path(__file__).parent))
import labo

TAKER = 0.00055; FIN8H = 0.0001

@njit(cache=True)
def atr(h, l, c, n):
    N = len(c); out = np.full(N, np.nan); s = 0.0
    for i in range(1, N):
        tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        s = tr if i == 1 else s + (tr - s) / n
        if i >= n: out[i] = s
    return out

@njit(cache=True)
def donchian(t, o, h, l, c, N, m, sortie, filtre, ema200, at, slip, unite):
    n = len(c); tt = np.empty(n, np.int64); rr = np.empty(n); k = 0
    pos = 0; e = 0.0; st = 0.0; ent_t = 0
    for i in range(max(N, 210), n - 1):
        hi = -1e18; lo = 1e18
        for q in range(i - N, i):
            hi = max(hi, h[q]); lo = min(lo, l[q])
        if pos != 0:
            # stop touché dans la bougie i ?
            sortir = False; px = 0.0
            if pos > 0 and l[i] <= st:
                px = min(st, o[i]); sortir = True
            elif pos < 0 and h[i] >= st:
                px = max(st, o[i]); sortir = True
            if not sortir:
                # sortie de fin de bougie : canal opposé N/2 ou suiveur ATR
                h2 = -1e18; l2 = 1e18
                for q in range(i - N // 2, i):
                    h2 = max(h2, h[q]); l2 = min(l2, l[q])
                if sortie == 0:
                    if (pos > 0 and c[i] < l2) or (pos < 0 and c[i] > h2):
                        px = o[i + 1]; sortir = True
                else:
                    if pos > 0: st = max(st, c[i] - 3 * at[i])
                    else: st = min(st, c[i] + 3 * at[i])
            if sortir:
                duree_h = (t[i] - ent_t) / 3600.0 + unite / 60.0
                r = pos * (px - e) / e - 2 * TAKER - 2 * slip - FIN8H * (duree_h / 8.0)
                tt[k] = ent_t; rr[k] = r; k += 1; pos = 0
                continue
        if pos == 0 and not np.isnan(at[i]):
            sens = 0
            if c[i] > hi and (filtre == 0 or c[i] > ema200[i]): sens = 1
            elif c[i] < lo and (filtre == 0 or c[i] < ema200[i]): sens = -1
            if sens != 0:
                pos = sens; e = o[i + 1]; ent_t = t[i + 1]
                st = e - sens * m * at[i]
    return tt[:k], rr[:k]

def williams(d, k, slip):
    """1 trade/jour : seuil = ouverture du jour + k x amplitude de la veille (achat) ou - (vente)."""
    t, o, h, l, c = d["t"], d["o"], d["h"], d["l"], d["c"]
    jour = t // 86400
    deb = np.concatenate([[0], np.where(np.diff(jour) != 0)[0] + 1]); fin = np.concatenate([deb[1:] - 1, [len(t) - 1]])
    H = np.maximum.reduceat(h, deb); L = np.minimum.reduceat(l, deb)
    tt, rr = [], []
    for j in range(1, len(deb)):
        a, b = deb[j], fin[j]
        if b - a < 1000: continue
        rg = H[j - 1] - L[j - 1]; ouv = o[a]
        up = ouv + k * rg; dn = ouv - k * rg
        hh = np.where(h[a:b] > up)[0]; ll = np.where(l[a:b] < dn)[0]
        iu = hh[0] if len(hh) else 10**9; idn = ll[0] if len(ll) else 10**9
        if iu == idn == 10**9: continue
        if iu < idn:
            e = max(up, o[a + iu]); r = (c[b] - e) / e
        else:
            e = min(dn, o[a + idn]); r = (e - c[b]) / e
        tt.append(t[a]); rr.append(r - 2 * TAKER - 2 * slip - FIN8H * 2)
    return np.array(tt, np.int64), np.array(rr)

def momentum_jour(d, slip):
    """Sens de 00:00-00:30 UTC -> position 23:30-24:00 (et variantes : dernière 1 h, 4 h)."""
    t, o, c = d["t"], d["o"], d["c"]
    jour = t // 86400; mn = (t % 86400) // 60
    out = {}
    for nom, debut_fin in (("30min", 1410), ("1h", 1380), ("4h", 1200)):
        tt, rr = [], []
        idx0 = np.where(mn == 0)[0]
        for a in idx0:
            if a + 1440 > len(t) or jour[a + 1439] != jour[a]: continue
            sig = np.sign(c[a + 29] / o[a] - 1)
            if sig == 0: continue
            e = o[a + debut_fin]; s = c[a + 1439]
            tt.append(t[a]); rr.append(sig * (s - e) / e - 2 * TAKER - 2 * slip)
        out[nom] = (np.array(tt, np.int64), np.array(rr))
    return out

def resume(tt, rr):
    a = rr[tt < labo.COUPURE]; b = rr[tt >= labo.COUPURE]
    an = (1970 + tt // 31557600).astype(int)
    return dict(app=[int(len(a)), float(a.mean() * 1e4) if len(a) else 0.0],
                ex=[int(len(b)), float(b.mean() * 1e4) if len(b) else 0.0],
                ans={int(y): round(float(rr[an == y].mean() * 1e4), 1) if (an == y).sum() else None for y in range(2021, 2027)})

def un(args):
    dossier, s = args
    d0 = dict(np.load(Path(dossier) / f"{s}.npz"))
    slip = 0.0001 if s in ("BTC", "ETH") else 0.0003
    res = {}
    for nom, d in (("vrai", d0), ("melange", labo.melange(d0))):
        for U in (15, 30, 60, 240):
            g = labo.regroupe(d, U)
            o, h, l, c = [np.ascontiguousarray(g[x], dtype=np.float64) for x in "ohlc"]
            at = atr(h, l, c, 14); e200 = labo.ema(c, 200)
            for N, m, so, f in itertools.product((20, 55, 100), (2.0, 3.0), (0, 1), (0, 1)):
                tt, rr = donchian(g["t"], o, h, l, c, N, m, so, f, e200, at, slip, U)
                res[f"{nom}|donchian|{U}|{N}|{m}|{so}|{f}"] = resume(tt, rr)
        for k in (0.3, 0.5, 0.7, 1.0):
            res[f"{nom}|williams|1440|{k}"] = resume(*williams(d, k, slip))
        for kk, v in momentum_jour(d, slip).items():
            res[f"{nom}|momentum_jour|{kk}"] = resume(*v)
    return s, res

if __name__ == "__main__":
    from multiprocessing import Pool
    dossier, sortie = sys.argv[1], sys.argv[2]
    tout = {}
    with Pool(4) as p:
        for s, r in p.imap_unordered(un, [(dossier, s) for s in labo.CRYPTOS]):
            tout[s] = r; print(s, "ok", flush=True)
    json.dump(tout, open(sortie, "w"))
