from go1 import *
from cbwin import cb
from multiprocessing import Pool
TOP3 = {syms.index(s) for s in "BTC ETH SOL".split()}; TOP10 = {syms.index(s) for s in "BTC ETH SOL BNB XRP ADA DOGE LTC LINK TRX".split()}
def path_cb(t0, lev, days=182):
    out = np.ones(days); eq = 1.0
    x = cb[(cb.d >= idx[t0]) & (cb.d < idx[t0] + pd.Timedelta(days=days))]
    for d, r, w in zip(x.d, x.r, x.pire):
        k = (d - idx[t0]).days
        eq *= 0.0 if w * lev <= -0.9 else 1 + lev * r
        out[k:] = eq
    return out
def btc(t0, lev, days=182):
    s = syms.index("BTC"); eq = 1.0; out = []
    for t in range(t0, t0 + days):
        if eq <= 0.1: out.append(0); continue
        lo = L[t, s] / C[t - 1, s] - 1
        if lo * lev <= -0.9: eq = 0
        else: eq *= 1 + lev * (C[t, s] / C[t - 1, s] - 1) - lev * 0.0003
        out.append(max(eq, 0))
    return np.array(out)
def stats(paths):
    P = np.array(paths) * 100; ruin = (P <= 10).any(1); touch = (P >= 4000).any(1)
    # règle : on arrête à 4000 (touché) et à la ruine
    fin = np.where(touch, 4000, np.where(ruin, 0, P[:, -1]))
    yr = np.array([idx[t].year for t in starts])
    return dict(x40=touch.mean(), x10=(fin >= 1000).mean(), x5=(fin >= 500).mean(), ruine=(ruin & ~touch).mean(), med=np.median(fin),
                x10_avant23=(fin[yr < 2023] >= 1000).mean(), x10_apres23=(fin[yr >= 2023] >= 1000).mean())
def tortue_path(t, kw):
    eq, ru, to, h = run(t, 182, **kw); h = np.array(h) / 100
    if len(h) < 182: h = np.concatenate([h, np.full(182 - len(h), 0.0 if ru else h[-1] if len(h) else 1)])
    return h
CONF = {
 "Tortue 3 cryptos, risque 10 %, empilement x3": dict(risk=0.1, stop=0.1, pyr=3, pyr_step=0.1, lev=25, shorts=False, allowed=TOP3),
 "Tortue 3 cryptos, risque 20 %, empilement x3": dict(risk=0.2, stop=0.1, pyr=3, pyr_step=0.1, lev=25, shorts=False, allowed=TOP3),
 "Tortue 10 cryptos, risque 20 %": dict(risk=0.2, stop=0.1, pyr=0, lev=25, shorts=False, allowed=TOP10),
}
def job(name):
    return name, [tortue_path(t, CONF[name]) for t in starts]
if __name__ == "__main__":
    pd.set_option("display.width", 250)
    rows = {}
    for L_ in (3, 5, 10, 20): rows[f"Témoin : BTC acheté x{L_}"] = stats([btc(t, L_) for t in starts])
    for L_ in (5, 10, 15, 20): rows[f"Ouvertures Coinbase x{L_}"] = stats([path_cb(t, L_) for t in starts])
    with Pool(3) as p: TP = dict(p.map(job, CONF))
    for n, ps in TP.items():
        rows[n] = stats(ps)
        for L_ in (5, 10):
            rows[f"{n} + Coinbase x{L_}"] = stats([a * path_cb(t, L_) for a, t in zip(ps, starts)])
    df = pd.DataFrame(rows).T
    print(df.round(3).to_string()); df.to_csv("tableau.csv")
