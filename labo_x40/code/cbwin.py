import numpy as np, pandas as pd
from go1 import starts, idx
cb = pd.read_csv("coinbase_trades.csv"); cb["d"] = pd.to_datetime(cb.date).dt.normalize(); cb = cb.sort_values("d")
def cbmult(t0, lev, frac=1.0, days=182):
    a, b = idx[t0], idx[t0] + pd.Timedelta(days=days)
    x = cb[(cb.d >= a) & (cb.d < b)]; eq = 1.0; touched = False
    for r, w in zip(x.r, x.pire):
        if w * lev <= -0.9: eq *= (1 - frac)   # liquidé
        else: eq *= 1 + frac * lev * r
        if eq * 100 >= 4000: touched = True
        if eq <= 0.1: return eq, True, touched
    return eq, False, touched
if __name__ == "__main__":
    for lev in (5, 10, 15, 20, 25, 50):
        R = [cbmult(t, lev) for t in starts]; f = np.array([r[0] for r in R]) * 100
        yr = np.array([idx[t].year for t in starts])
        print(f"x{lev}: x40 {np.mean([r[2] for r in R]):.1%} x10 {(f>=1000).mean():.1%} x5 {(f>=500).mean():.1%} ruine {np.mean([r[1] for r in R]):.1%} med {np.median(f):.0f} | 2024-26 starts: x10 {(f[yr>=2024]>=1000).mean():.1%} med {np.median(f[yr>=2024]):.0f} | 2021-23 med {np.median(f[yr<2024]):.0f}")
