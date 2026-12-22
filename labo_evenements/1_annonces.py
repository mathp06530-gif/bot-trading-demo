from commun import DEPOT, UNION
import json,urllib.request,time,re
from concurrent.futures import ThreadPoolExecutor
def page(a):
    c,p=a
    u=f"https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&pageNo={p}&pageSize=50&catalogId={c}"
    for i in range(6):
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
            return [(c,x['releaseDate'],x['title'],x['code']) for x in d['data']['catalogs'][0]['articles']]
        except Exception as e: err=e; time.sleep(1+2*i)
    print('ECHEC',a,err); return []
J=[(48,p) for p in range(1,48)]+[(161,p) for p in range(1,11)]+[(49,p) for p in range(1,93)]
with ThreadPoolExecutor(4) as ex: R=sum(ex.map(page,J),[])
R=sorted(set(map(tuple,R)),key=lambda r:r[1]); json.dump(R,open('ann.json','w'),ensure_ascii=False)
import collections,datetime
print(len(R),collections.Counter((r[0],datetime.datetime.utcfromtimestamp(r[1]/1e3).year) for r in R))
