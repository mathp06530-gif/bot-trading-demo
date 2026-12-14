"""Labo scalping crypto 1 min, ordres LIMITE (côté maker), frais MoonX/BYDFi.

Famille testée (toutes les recettes « scalping 1 min » publiées s'y ramènent) :
  à chaque clôture 1 min, on pose un ordre limite d'achat à  moyenne - k x écart-type
  (et de vente à moyenne + k x écart-type), valable 1 bougie.
  - Rempli seulement si le prix TRAVERSE la limite d'au moins EPS (sinon on suppose qu'on
    n'était pas servi : file d'attente).
  - Objectif = ordre limite (maker) à + a x écart-type, jamais rempli sur la bougie d'entrée.
  - Stop = ordre au marché (taker) à - s x écart-type, + glissement ; si la bougie s'ouvre
    au-delà, sortie à l'ouverture. Si stop et objectif sont possibles dans la même bougie,
    on compte le STOP (pire cas).
  - Sortie forcée au marché après T minutes.
  Filtres : aucun / seulement dans le sens de la tendance 1 h / seulement contre /
  seulement après une bougie « choc » (amplitude > 3x la moyenne = cascade de liquidations).
Frais : maker 0,02 %, taker 0,055 % par côté (BYDFi/MoonX perpétuels), glissement stop
1 pb (BTC/ETH) ou 3 pb (autres).
"""
import sys, json, itertools, os
import numpy as np
from numba import njit
from pathlib import Path

# Frais : MoonX/BYDFi par défaut ; FRAIS_MAKER / FRAIS_TAKER pour une autre plateforme (ex. MEXC 0 / 0,0002)
MAKER = float(os.environ.get("FRAIS_MAKER", 0.0002)); TAKER = float(os.environ.get("FRAIS_TAKER", 0.00055)); EPS = 0.0001
CRYPTOS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "LINK", "AVAX", "LTC"]
COUPURE = 1704067200          # 1/1/2024 : avant = apprentissage, après = examen

@njit(cache=True)
def stats_roulantes(c, h, l, n):
    N = len(c)
    m = np.full(N, np.nan); sd = np.full(N, np.nan); rg = np.full(N, np.nan)
    s = 0.0; s2 = 0.0; r = 0.0
    for i in range(N):
        s += c[i]; s2 += c[i] * c[i]; r += h[i] - l[i]
        if i >= n:
            s -= c[i - n]; s2 -= c[i - n] * c[i - n]; r -= h[i - n] - l[i - n]
        if i >= n - 1:
            m[i] = s / n
            v = s2 / n - m[i] * m[i]
            sd[i] = np.sqrt(v) if v > 0 else 0.0
            rg[i] = r / n
    return m, sd, rg

@njit(cache=True)
def ema(c, n):
    out = np.empty_like(c); a = 2.0 / (n + 1); e = c[0]
    for i in range(len(c)):
        e = a * c[i] + (1 - a) * e; out[i] = e
    return out

@njit(cache=False)   # pas de cache : les frais sont des constantes figées à la compilation
def simule(t, o, h, l, c, m, sd, rg, tend, k, a, s, T, filtre, slip):
    # filtre : 0 aucun, 1 avec la tendance, 2 contre, 3 après choc
    N = len(c)
    out_t = np.empty(N // 4, np.int64); out_r = np.empty(N // 4); out_x = np.empty(N // 4, np.int8)
    nt = 0
    i = 200
    while i < N - 2:
        if sd[i] <= 0 or np.isnan(sd[i]) or nt >= len(out_r) - 1:
            i += 1; continue
        ok_l = True; ok_s = True
        if filtre == 1:
            ok_l = tend[i] > 0; ok_s = tend[i] < 0
        elif filtre == 2:
            ok_l = tend[i] < 0; ok_s = tend[i] > 0
        elif filtre == 3:
            choc = (h[i] - l[i]) > 3.0 * rg[i - 1]
            ok_l = choc and c[i] < o[i]; ok_s = choc and c[i] > o[i]
        Lb = m[i] - k * sd[i]; Ls = m[i] + k * sd[i]
        j = i + 1
        sens = 0
        if ok_l and Lb < c[i] and l[j] < Lb * (1 - EPS):
            sens = 1; e = Lb
        elif ok_s and Ls > c[i] and h[j] > Ls * (1 + EPS):
            sens = -1; e = Ls
        if sens == 0:
            i += 1; continue
        d = sd[i]
        tp = e + sens * a * d; st = e - sens * s * d
        r = 0.0; x = 0; fin = j
        # bougie d'entrée : stop possible (pire cas), objectif non
        if (sens == 1 and l[j] <= st) or (sens == -1 and h[j] >= st):
            r = sens * (st - e) / e - TAKER - slip; x = 2
        else:
            q = j + 1
            while True:
                if q >= N:
                    r = sens * (c[N - 1] - e) / e - TAKER; x = 3; fin = N - 1; break
                if sens == 1:
                    if o[q] <= st:
                        r = (o[q] - e) / e - TAKER - slip; x = 2; break
                    if l[q] <= st:
                        r = (st - e) / e - TAKER - slip; x = 2; break
                    if h[q] > tp * (1 + EPS):
                        r = (tp - e) / e - MAKER; x = 1; break
                else:
                    if o[q] >= st:
                        r = (e - o[q]) / e - TAKER - slip; x = 2; break
                    if h[q] >= st:
                        r = (e - st) / e - TAKER - slip; x = 2; break
                    if l[q] < tp * (1 - EPS):
                        r = (e - tp) / e - MAKER; x = 1; break
                if q - j >= T:
                    r = sens * (c[q] - e) / e - TAKER; x = 3; break
                q += 1
            fin = q
        out_t[nt] = t[j]; out_r[nt] = r - MAKER; out_x[nt] = x; nt += 1
        i = fin + 1
    return out_t[:nt], out_r[:nt], out_x[:nt]

def melange(d, graine=0):
    """Prix mélangés : on permute les bougies (forme relative à l'ouverture) à l'intérieur
    de chaque mois. La volatilité reste, toute mémoire de court terme disparaît."""
    rng = np.random.default_rng(graine)
    o, h, l, c, t = d["o"], d["h"], d["l"], d["c"], d["t"]
    lr = np.log(c / o); lh = np.log(h / o); ll = np.log(l / o)
    gap = np.log(o[1:] / c[:-1]); gap = np.concatenate([[0.0], gap])
    mois = (t // (30 * 86400))
    idx = np.arange(len(c))
    for mo in np.unique(mois):
        sel = np.where(mois == mo)[0]
        idx[sel] = rng.permutation(sel)
    lr, lh, ll, gap = lr[idx], lh[idx], ll[idx], gap[idx]
    lo = np.cumsum(gap + np.concatenate([[0.0], lr[:-1]])) + np.log(o[0])
    O = np.exp(lo); C = O * np.exp(lr); H = O * np.exp(lh); L = O * np.exp(ll)
    return dict(t=t, o=O, h=H, l=L, c=C)

GRILLE = dict(n=[20, 60], k=[2.0, 3.0, 4.0], a=[0.5, 1.0, 2.0], s=[1.0, 2.0, 4.0],
              T=[15, 60, 240], filtre=[0, 1, 2, 3])

def regroupe(d, unite):
    """Bougies 1 min -> bougies de `unite` minutes (alignées sur l'heure ronde)."""
    if unite == 1:
        return d
    g = d["t"] // (60 * unite)
    debut = np.concatenate([[0], np.where(np.diff(g) != 0)[0] + 1])
    return dict(t=d["t"][debut], o=d["o"][debut], h=np.maximum.reduceat(d["h"], debut),
                l=np.minimum.reduceat(d["l"], debut), c=d["c"][np.concatenate([debut[1:] - 1, [len(g) - 1]])])

def tourne(d, slip, combos, unite=1):
    o, h, l, c, t = [np.ascontiguousarray(d[x], dtype=np.float64) for x in "ohlc"] + [d["t"]]
    tendance = c - ema(c, max(2, 60 // unite))
    res = {}
    cache = {}
    for (n, k, a, s, T, f) in combos:
        if n not in cache:
            cache[n] = stats_roulantes(c, h, l, n)
        m, sd, rg = cache[n]
        tt, rr, xx = simule(t, o, h, l, c, m, sd, rg, tendance, k, a, s, max(1, T // unite), f, slip)
        res[(n, k, a, s, T, f)] = (tt, rr, xx)
    return res

def resume(tt, rr):
    """n, somme, somme des carrés, gagnants, par année."""
    an = (1970 + tt // 31557600).astype(int)
    out = {}
    for y in range(2021, 2027):
        r = rr[an == y]
        out[y] = [int(len(r)), float(r.sum()), float((r * r).sum()), int((r > 0).sum())]
    return out

def un_symbole(args):
    dossier, sortie, sym, unite = args
    combos = list(itertools.product(*GRILLE.values()))
    d = dict(np.load(Path(dossier) / f"{sym}.npz"))
    d1 = d
    slip = 0.0001 if sym in ("BTC", "ETH") else 0.0003
    tout = {}
    for nom, dd in (("vrai", d1), ("melange", melange(d1))):
        res = tourne(regroupe(dd, unite), slip, combos, unite)
        tout[nom] = {"|".join(map(str, kk)): resume(v[0], v[1]) for kk, v in res.items()}
    json.dump(tout, open(Path(sortie) / f"{sym}.json", "w"))
    return sym

if __name__ == "__main__":
    from multiprocessing import Pool
    dossier, sortie = sys.argv[1], sys.argv[2]; Path(sortie).mkdir(exist_ok=True, parents=True)
    unite = int(sys.argv[3]) if len(sys.argv) > 3 else 1     # minutes par bougie
    with Pool(4) as p:
        for s in p.imap_unordered(un_symbole, [(dossier, sortie, s, unite) for s in CRYPTOS]):
            print(s, "ok", flush=True)
