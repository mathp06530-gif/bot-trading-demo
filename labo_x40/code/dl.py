import io, os, sys, zipfile, urllib.request, numpy as np
from concurrent.futures import ThreadPoolExecutor
SYMS = "BTC ETH SOL BNB XRP ADA DOGE LTC LINK TRX AVAX DOT MATIC ATOM NEAR FIL ETC BCH UNI AAVE SAND MANA AXS FTM APT ARB OP INJ SUI SEI TIA WIF PEPE 1000PEPE 1000SHIB SHIB XLM ALGO EOS THETA GALA CRV RUNE LDO HBAR VET ICP STX RNDR RENDER TAO JUP ONDO ENA".split()
def get(sym, a, m):
    p = f"data/{sym}-{a}-{m:02d}.npy"
    if os.path.exists(p): return
    url = f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}USDT/1d/{sym}USDT-1d-{a}-{m:02d}.zip"
    try: b = urllib.request.urlopen(url, timeout=60).read()
    except Exception as e: return
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        lines = z.open(z.namelist()[0]).read().decode().splitlines()
    rows = [l.split(",")[:6] for l in lines if l[:1].isdigit()]
    np.save(p, np.array(rows, dtype=float))
jobs = [(s, a, m) for s in SYMS for a in range(2020, 2027) for m in range(1, 13) if (a, m) <= (2026, 11)]
with ThreadPoolExecutor(16) as ex: list(ex.map(lambda j: get(*j), jobs))
print(len(os.listdir("data")))
