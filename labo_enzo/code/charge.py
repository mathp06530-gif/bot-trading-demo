"""Charge les bougies 5 min des perpétuels Binance (zip mensuels) en tableaux numpy, avec cache .npz."""
import glob, io, os, sys, zipfile
import numpy as np
DATA = os.environ.get("ENZO_DATA", "/home/user/labo_enzo/data")
SYMS = ["BTCUSDT","ETHUSDT","XRPUSDT","SOLUSDT","INJUSDT","DOGEUSDT","ADAUSDT","AVAXUSDT","LINKUSDT","HYPEUSDT"]
def charge(sym):
    cache = os.path.join(DATA, sym + ".npz")
    if os.path.exists(cache):
        d = np.load(cache); return d["t"], d["o"], d["h"], d["l"], d["c"]
    rows = []
    for f in sorted(glob.glob(os.path.join(DATA, f"{sym}-5m-*.zip"))):
        with zipfile.ZipFile(f) as z:
            txt = z.read(z.namelist()[0]).decode()
        for line in txt.splitlines():
            p = line.split(",")
            if not p[0].isdigit(): continue
            rows.append((int(p[0]), float(p[1]), float(p[2]), float(p[3]), float(p[4])))
    a = np.array(rows); a = a[np.argsort(a[:, 0])]
    t = a[:, 0].astype(np.int64); t = np.where(t > 1e14, t // 1000, t)  # microsecondes en 2025+
    np.savez(cache, t=t, o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4])
    return t, a[:, 1], a[:, 2], a[:, 3], a[:, 4]
if __name__ == "__main__":
    for s in SYMS:
        t, o, h, l, c = charge(s)
        print(s, len(t), np.datetime64(int(t[0]), "ms"), np.datetime64(int(t[-1]), "ms"))
