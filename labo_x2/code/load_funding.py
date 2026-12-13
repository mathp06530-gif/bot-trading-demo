import zipfile,glob,pandas as pd,io,os
rows=[]
for f in glob.glob("/home/user/labo/data/data/futures/um/monthly/fundingRate/*/*.zip"):
    sym=f.split("/")[-2]
    try:
        z=zipfile.ZipFile(f); t=z.read(z.namelist()[0]).decode()
    except Exception: continue
    df=pd.read_csv(io.StringIO(t))
    if "calc_time" not in df.columns:
        df=pd.read_csv(io.StringIO(t),header=None,names=["calc_time","funding_interval_hours","last_funding_rate"])
    df["sym"]=sym; rows.append(df[["sym","calc_time","last_funding_rate"]])
d=pd.concat(rows); d["t"]=pd.to_datetime(d.calc_time,unit="ms"); d=d.rename(columns={"last_funding_rate":"rate"})
d[["sym","t","rate"]].to_pickle("/home/user/labo/funding.pkl")
print(d.shape, d.sym.nunique(), d.t.min(), d.t.max())
