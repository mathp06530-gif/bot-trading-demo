"""Piste E en vrai backtest : retournement après une bougie 1 min géante (> K écarts-types,
cascade de liquidations). Entrée au marché à l'ouverture suivante, sortie après H min ou stop.
Même moteur et mêmes frais que suiveur_btc.py. Témoin : signal décalé de 7 jours."""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from suiveur_btc import simule
CRYPTOS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "LINK", "AVAX", "LTC"]
COUPURE = 1704067200
dossier = sys.argv[1]
pos = 0; tot = 0
for s in CRYPTOS:
    d = dict(np.load(Path(dossier) / f"{s}.npz"))
    o, h, l, c = [np.ascontiguousarray(d[x], dtype=np.float64) for x in "ohlc"]
    r = np.concatenate([[0], c[1:] / c[:-1] - 1])
    sd = np.sqrt(np.convolve(r**2, np.ones(1440) / 1440, "full")[:len(r)])
    slip = 0.0001 if s in ("BTC", "ETH") else 0.0003
    for K in (4.0, 6.0, 8.0):
        sig = np.where(r > K * sd, -1, np.where(r < -K * sd, 1, 0)).astype(np.int8)
        tem = np.roll(sig, 7 * 1440)
        for H in (15, 60):
            for S in (0.01, 0.03):
                tt, rr = simule(d["t"], o, h, l, c, sig, H, S, slip)
                _, rt = simule(d["t"], o, h, l, c, tem, H, S, slip)
                a = rr[tt < COUPURE]; b = rr[tt >= COUPURE]
                tot += 1; ok = a.mean() > 0 and b.mean() > 0; pos += ok
                print(f"{s:5s} K{K} H{H:>2d} stop{S:.2f} | app {len(a):5d} {a.mean()*1e4:+7.2f} pb | examen {len(b):5d} {b.mean()*1e4:+7.2f} pb | témoin {rt.mean()*1e4:+7.2f}{'  <== positif deux périodes' if ok else ''}", flush=True)
print(f"positifs apprentissage ET examen : {pos}/{tot}")
