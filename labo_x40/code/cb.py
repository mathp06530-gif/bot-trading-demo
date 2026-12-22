import json, io, zipfile, urllib.request, numpy as np, pandas as pd, os
from concurrent.futures import ThreadPoolExecutor
ev = [e for e in json.load(open("ev_coinbase.json")) if e["source"] == "coinbase"]
def k1m(perp, day):
    p = f"cb/{perp}-{day}.npy"
    if os.path.exists(p): return np.load(p)
    url = f"https://data.binance.vision/data/futures/um/daily/klines/{perp}/1m/{perp}-1m-{day}.zip"
    try: b = urllib.request.urlopen(url, timeout=60).read()
    except Exception: np.save(p, np.zeros((0, 6))); return np.zeros((0, 6))
    with zipfile.ZipFile(io.BytesIO(b)) as z: lines = z.open(z.namelist()[0]).read().decode().splitlines()
    a = np.array([l.split(",")[:6] for l in lines if l[:1].isdigit()], dtype=float); np.save(p, a); return a
def one(e):
    t = pd.Timestamp(e["t"], unit="s"); days = {t.strftime("%Y-%m-%d"), (t + pd.Timedelta(minutes=40)).strftime("%Y-%m-%d")}
    a = np.concatenate([k1m(e["perp"], d) for d in sorted(days)])
    if not len(a): return None
    ts = a[:, 0] / 1000; m0 = (e["t"] // 60) * 60
    i = np.searchsorted(ts, m0 + 60)  # entrée ouverture minute +1
    if i >= len(a) or ts[i] != m0 + 60: return None
    e0 = a[i, 1]; j = np.searchsorted(ts, m0 + 60 * 16)
    seg = a[i:j + 1]
    if len(seg) < 10: return None
    lows = seg[:-1, 3]; stop = e0 * 0.95; px = seg[-1, 1]; mn = lows.min()
    if mn <= stop: px = stop
    return dict(date=str(t), perp=e["perp"], r=px / e0 - 1 - 0.001, pire=mn / e0 - 1)
with ThreadPoolExecutor(16) as ex: R = [r for r in ex.map(one, ev) if r]
df = pd.DataFrame(R); df.to_csv("coinbase_trades.csv", index=False)
df["an"] = pd.to_datetime(df.date).dt.year
print(len(df)); print(df.groupby(df.an >= 2024).r.agg(["count", "mean", "median"]))
print("pire baisse dans la tenue (quantiles):", df.pire.quantile([.05, .25, .5]).round(3).to_dict())
