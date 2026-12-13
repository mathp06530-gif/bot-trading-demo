import zipfile, glob, sys, numpy as np, pandas as pd
fs=sorted(glob.glob(sys.argv[1]+'/*.zip')); parts=[]
for f in fs:
    z=zipfile.ZipFile(f); n=z.namelist()[0]
    d=pd.read_csv(z.open(n),header=None,usecols=[0,1,2,3,4,5,9])
    if not str(d.iloc[0,0]).isdigit(): d=d.iloc[1:].astype(float)
    d.columns=['t','o','h','l','c','v','tb']
    t=d.t.astype('int64'); t=np.where(t>1e14,t//1000,t); d['t']=t
    parts.append(d)
d=pd.concat(parts).drop_duplicates('t').sort_values('t').reset_index(drop=True)
d.to_pickle(sys.argv[2]); print(len(d), pd.to_datetime(d.t.iloc[[0,-1]],unit='ms').tolist())
