import os, glob, numpy as np, pandas as pd
def load():
    D = {}
    for f in glob.glob("data/*.npy"):
        s = os.path.basename(f).split("-")[0]; D.setdefault(s, []).append(np.load(f))
    P = {}
    for s, L in D.items():
        a = np.concatenate(L); a = a[np.argsort(a[:, 0])]
        df = pd.DataFrame(a[:, 1:5], columns=list("ohlc"), index=pd.to_datetime(a[:, 0].astype("int64"), unit="ms").normalize())
        P[s] = df[~df.index.duplicated()]
    idx = pd.date_range("2020-01-01", "2026-11-30")
    A = {k: pd.DataFrame({s: P[s][k] for s in P}).reindex(idx) for k in "ohlc"}
    return idx, A
idx, A = load()
O, H, L, C = (A[k].to_numpy() for k in "ohlc")
syms = list(A["c"].columns)
def prep(N=30, X=15, ema=200):
    c = A["c"]
    hi = A["h"].rolling(N).max().shift(1).to_numpy(); lo = A["l"].rolling(N).min().shift(1).to_numpy()
    xlo = A["l"].rolling(X).min().shift(1).to_numpy(); xhi = A["h"].rolling(X).max().shift(1).to_numpy()
    e = c.ewm(span=ema, adjust=False).mean().to_numpy()
    ok = (c.notna().rolling(ema).sum() >= ema).to_numpy()
    cc = C
    longsig = ok & (cc > hi) & (cc > e); shortsig = ok & (cc < lo) & (cc < e)
    longx = cc < xlo; shortx = cc > xhi
    return longsig, shortsig, longx, shortx
SIG = {}
def run(t0, days, risk=0.02, stop=0.02, lev=25, pyr=0, pyr_step=0.04, fee=0.0005, fund=0.0003, target=None,
        shorts=True, sig=(30, 15), allowed=None, cap=1e12):
    if sig not in SIG: SIG[sig] = prep(*sig)
    ls, ss, lx, sx = SIG[sig]
    eq = 100.0; pos = {}  # s -> [dir, size_notional_units(qty), last_add, stopprice, nadds]
    pending = []; hist = []; peak = eq; touched = False
    for t in range(t0, min(t0 + days, len(idx) - 1)):
        # execute pending entries/exits at open t
        for kind, s, d in pending:
            o = O[t, s]
            if np.isnan(o): continue
            if kind == "x" and s in pos:
                p = pos.pop(s); eq += p[0] * p[1] * (o - p[5]) - abs(p[1]) * o * fee
            elif kind == "e" and s not in pos:
                notional = min(eq * risk / (stop + 2 * fee), cap)
                expo = sum(abs(p[1]) * o2 for s2, p in pos.items() for o2 in [C[t-1, s2]])
                notional = min(notional, max(0, lev * eq - expo))
                if notional < 1: continue
                q = notional / o; eq -= notional * fee
                pos[s] = [d, q, o, o * (1 - d * stop), 0, o]
            elif kind == "a" and s in pos:
                p = pos[s]; notional = min(eq * risk / (stop + 2 * fee), cap)
                expo = sum(abs(pp[1]) * C[t-1, s2] for s2, pp in pos.items())
                notional = min(notional, max(0, lev * eq - expo))
                if notional < 1: continue
                q = notional / o; eq -= notional * fee
                # realize existing at o to reset basis
                eq += p[0] * p[1] * (o - p[5]); p[5] = o
                p[1] += q; p[2] = o; p[3] = o * (1 - p[0] * stop); p[4] += 1
        pending = []
        # intraday stops, mark to market
        for s in list(pos):
            p = pos[s]; d = p[0]; o, h, l, c = O[t, s], H[t, s], L[t, s], C[t, s]
            if np.isnan(c): continue
            hit = (l <= p[3]) if d > 0 else (h >= p[3])
            if hit:
                px = (min(o, p[3]) if d > 0 else max(o, p[3]))
                eq += d * p[1] * (px - p[5]) - p[1] * px * fee; pos.pop(s); continue
            eq += d * p[1] * (c - p[5]) - p[1] * c * fund; p[5] = c
        if eq <= 10:
            return eq, True, touched, hist
        peak = max(peak, eq)
        if target and eq >= target: touched = True
        # signals at close t -> act at open t+1
        for s in range(len(syms)):
            if allowed is not None and s not in allowed: continue
            if s in pos:
                p = pos[s]
                if (p[0] > 0 and lx[t, s]) or (p[0] < 0 and sx[t, s]): pending.append(("x", s, 0))
                elif pyr and p[4] < pyr and p[0] * (C[t, s] / p[2] - 1) >= pyr_step: pending.append(("a", s, p[0]))
            else:
                if ls[t, s]: pending.append(("e", s, 1))
                elif shorts and ss[t, s]: pending.append(("e", s, -1))
        hist.append(eq)
    for s, p in pos.items(): pass
    return eq, False, touched, hist
