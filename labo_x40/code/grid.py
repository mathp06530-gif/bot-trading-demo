from go1 import *
import itertools, json
from multiprocessing import Pool
SETS = {"top3": "BTC ETH SOL", "top10": "BTC ETH SOL BNB XRP ADA DOGE LTC LINK TRX", "all": " ".join(syms)}
def job(c):
    name, risk, stop, pyr, lev = c
    al = {syms.index(s) for s in SETS[name].split()}
    r = windows(risk=risk, stop=stop, pyr=pyr, pyr_step=max(0.04, stop), lev=lev, shorts=False, allowed=al)
    return dict(set=name, risk=risk, stop=stop, pyr=pyr, lev=lev, **{k: float(v) for k, v in r.items()})
if __name__ == "__main__":
    G = list(itertools.product(SETS, (0.02, 0.05, 0.1, 0.2), (0.02, 0.05, 0.1), (0, 3), (10, 25, 50)))
    with Pool(4) as p: R = p.map(job, G)
    json.dump(R, open("grid.json", "w"))
    df = pd.DataFrame(R).sort_values("x10", ascending=False)
    pd.set_option("display.width", 250); print(df.head(30).round(3).to_string())
