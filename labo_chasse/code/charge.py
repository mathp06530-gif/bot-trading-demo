import zipfile,glob,sys,numpy as np,pandas as pd
SYMS=__import__("sys").argv[1].split(",")
R="/home/user/labo/data/data/futures/um/"
for s in SYMS:
    fs=sorted(glob.glob(R+f"monthly/klines/{s}/1m/*.zip"))+sorted(glob.glob(R+f"daily/klines/{s}/1m/*.zip"))
    parts=[]
    for f in fs:
        z=zipfile.ZipFile(f); d=pd.read_csv(z.open(z.namelist()[0]),header=None,usecols=[0,1,2,3,4,5])
        if not str(d.iloc[0,0]).isdigit(): d=d.iloc[1:]
        d=d.astype(float); d.columns=['t','o','h','l','c','v']
        parts.append(d)
    k=pd.concat(parts); k['t']=k.t.astype('int64'); k=k.drop_duplicates('t').sort_values('t').reset_index(drop=True)
    ms=[]
    for f in sorted(glob.glob(R+f"daily/metrics/{s}/*.zip")):
        try:
            z=zipfile.ZipFile(f); m=pd.read_csv(z.open(z.namelist()[0]),usecols=[0,2])
            ms.append(m)
        except Exception as e: pass
    m=pd.concat(ms); m['t']=pd.to_datetime(m.create_time).dt.as_unit('ms').astype('int64')
    m=m[['t','sum_open_interest']].rename(columns={'sum_open_interest':'oi'}).drop_duplicates('t').sort_values('t')
    k.to_pickle(f"/home/user/labo/work/{s}_1m.pkl"); m.to_pickle(f"/home/user/labo/work/{s}_oi.pkl")
    print(s,len(k),pd.to_datetime(k.t.iloc[[0,-1]],unit='ms').tolist(),len(m), "OI gaps>5m:",(np.diff(m.t.values)>300000).sum())
