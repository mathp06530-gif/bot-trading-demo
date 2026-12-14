"""Piste B en vrai backtest : « BTC entraîne les autres ».
Signal (clôture de la minute i) : BTC a bougé de plus de K écarts-types en 1 min et la crypto
a bougé de moins de la moitié -> on prend la crypto dans le sens de BTC.
Exécution réaliste :
  - entrée au marché à l'OUVERTURE de la minute suivante (jamais au prix du signal) + glissement,
  - sortie au marché après H minutes (ou stop au marché à -S %),
  - un seul trade à la fois par crypto,
  - frais taker 0,055 % x 2 + glissement 3 pb (BTC/ETH 1 pb) à l'entrée ET au stop.
Témoin anti-triche : même chose avec BTC décalé de 7 jours (le signal ne correspond plus à rien).
Usage : python suiveur_btc.py DOSSIER_BOUGIES"""
import sys, json, numpy as np
from pathlib import Path
from numba import njit

TAKER = 0.00055
ALTS = ["ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "LINK", "AVAX", "LTC"]

@njit(cache=True)
def simule(t, o, h, l, c, sig, H, S, slip):
    N = len(c); tt = np.empty(N, np.int64); rr = np.empty(N); n = 0; i = 0
    while i < N - H - 2:
        if sig[i] == 0:
            i += 1; continue
        s = sig[i]; j = i + 1; e = o[j] * (1 + s * slip)
        st = e * (1 - s * S); r = 0.0; q = j; fin = j + H
        while True:
            if s > 0 and l[q] <= st:
                r = (min(st, o[q]) - e) / e - slip; break
            if s < 0 and h[q] >= st:
                r = (e - max(st, o[q])) / e - slip; break
            if q >= fin:
                r = s * (c[q] - e) / e; break
            q += 1
        tt[n] = t[j]; rr[n] = r - 2 * TAKER; n += 1
        i = q + 1
    return tt[:n], rr[:n]

def signaux(tb, rb, sdb, d, K, decal=0):
    idx = np.searchsorted(tb, d["t"] - decal); idx = np.minimum(idx, len(tb) - 1)
    ok = tb[idx] == d["t"] - decal
    rbs = np.where(ok, rb[idx], 0.0); sds = np.where(ok, sdb[idx], 1.0)
    c = d["c"]; r = np.concatenate([[0], c[1:] / c[:-1] - 1])
    return np.where((rbs > K * sds) & (r < 0.5 * rbs), 1, np.where((rbs < -K * sds) & (r > 0.5 * rbs), -1, 0)).astype(np.int8)

def main(dossier):
    B = dict(np.load(Path(dossier) / "BTC.npz")); tb = B["t"]; cb = B["c"]
    rb = np.concatenate([[0], cb[1:] / cb[:-1] - 1])
    sdb = np.sqrt(np.convolve(rb**2, np.ones(1440) / 1440, "full")[:len(rb)])
    out = {}
    for s in ALTS:
        d = dict(np.load(Path(dossier) / f"{s}.npz"))
        o, h, l, c = [np.ascontiguousarray(d[x], dtype=np.float64) for x in "ohlc"]
        slip = 0.0001 if s == "ETH" else 0.0003
        for K in (3.0, 4.0, 5.0):
            for nom, dec in (("vrai", 0), ("temoin", 7 * 86400)):
                sig = signaux(tb, rb, sdb, d, K, dec)
                for H in (5, 15, 30, 60):
                    for S in (0.01, 0.03):
                        tt, rr = simule(d["t"], o, h, l, c, sig, H, S, slip)
                        an = (1970 + tt // 31557600).astype(int)
                        out[f"{s}|{K}|{H}|{S}|{nom}"] = {int(y): [int((an == y).sum()), float(rr[an == y].sum())] for y in range(2021, 2027)}
                        np.save(Path("/tmp") / f"sb_{s}_{K}_{H}_{S}_{nom}.npy", np.stack([tt, rr]))
        print(s, "ok", flush=True)
    json.dump(out, open(Path(dossier).parent / "suiveur_btc.json", "w"))

if __name__ == "__main__":
    main(sys.argv[1])
