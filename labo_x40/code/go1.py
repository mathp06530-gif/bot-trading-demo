from sim import *
import sys
starts = [i for i, d in enumerate(idx) if d >= pd.Timestamp("2021-01-01") and d <= pd.Timestamp("2026-05-31") and d.dayofweek == 0]
def windows(**kw):
    R = [run(t, 182, target=4000, **kw) for t in starts]
    fin = np.array([r[0] for r in R]); ru = np.array([r[1] for r in R]); tou = np.array([r[2] or r[0] >= 4000 for r in R])
    yr = np.array([idx[t].year for t in starts])
    return dict(n=len(R), x40=tou.mean(), x10=(fin >= 1000).mean(), x5=(fin >= 500).mean(), ruine=ru.mean(), med=np.median(fin),
                x10_2123=(fin[yr<=2022]>=1000).mean(), x10_2326=(fin[yr>=2023]>=1000).mean(), med2326=np.median(fin[yr>=2023]))
if __name__ == "__main__":
    for risk in (0.01, 0.02, 0.05):
        print(risk, windows(risk=risk), flush=True)
