"""Donchian 4 h (N=100, stop 2 ATR, sortie canal 50, filtre moyenne 200) : distance du stop,
puis Monte Carlo 1 an sur l'examen 2024-26 : (a) x25 plein compte (liquidation à -3,5 %),
(b) taille réglée pour risquer 2 % du compte par trade (le levier sert juste à la marge)."""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import labo, lent
dossier = sys.argv[1]; R = []; dist = []
for s in labo.CRYPTOS:
    d = dict(np.load(Path(dossier) / f"{s}.npz")); g = labo.regroupe(d, 240)
    o, h, l, c = [np.ascontiguousarray(g[x], dtype=np.float64) for x in "ohlc"]
    at = lent.atr(h, l, c, 14); e = labo.ema(c, 200)
    slip = 0.0001 if s in ("BTC", "ETH") else 0.0003
    tt, rr = lent.donchian(g["t"], o, h, l, c, 100, 2.0, 0, 1, e, at, slip, 240)
    m = tt >= labo.COUPURE; R.append(rr[m])
    dist.append(np.nanmedian(2 * at / c))
r = np.concatenate(R); dstop = float(np.median(dist))
an = len(r) / 2.95
print(f"{len(r)} trades examen, ~{an:.0f}/an sur 10 cryptos, moyenne {r.mean()*100:+.2f} %/trade, gagnants {(r>0).mean()*100:.0f} %, stop médian {dstop*100:.1f} % du prix")
rng = np.random.default_rng(1)
for nom, mult in (("x25 plein compte", 25.0), ("risque 2 %/trade", 0.02 / dstop), ("risque 1 %/trade", 0.01 / dstop)):
    tir = rng.choice(r, size=(20000, int(an)))
    pertes = mult * tir
    if mult >= 25: pertes = np.where(tir <= -0.035, -1.0, pertes)   # liquidation avant le stop
    cpt = np.cumprod(1 + np.maximum(pertes, -1), axis=1); ruine = cpt.min(axis=1) < 0.1
    fin = np.where(ruine, 0, cpt[:, -1]) * 100
    print(f"  {nom:18s} (levier effectif x{mult:.1f}) : médiane après 1 an {np.median(fin):7.0f} €, x2 {np.mean(fin>=200)*100:4.0f} %, ruine {ruine.mean()*100:4.0f} %, perdant {np.mean(fin<100)*100:4.0f} %")
