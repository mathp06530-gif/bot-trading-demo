import sys; sys.path.insert(0,".")
from run2 import *
R=dict(persist=24,use_rng=False,r4lo=.03,r4hi=1)
for fund in [.0001,.0002,.0003]:
  for oilo in [.02,.03,.05]:
    go(f"assoupli fund>{fund*100:.2f}% OI2h>+{oilo*100:.0f}%",oilo=oilo,oihi=10,fund=fund,**R)
go("assoupli fund>.01% sans OI",use_oi=False,fund=.0001,**R)
go("assoupli OI>+3% sans funding",use_fund=False,oilo=.03,oihi=10,**R)
print("--- stop fixe 0,6 % au-dessus de l'entree (ratio 1:2 annonce)")
go("EXACT sans OI/range, stop fixe",persist=24,use_oi=False,use_rng=False,stopmode="fixe")
go("assoupli fund>.01% OI>+3%, stop fixe",oilo=.03,oihi=10,fund=.0001,stopmode="fixe",**R)
go("assoupli fund>.01% sans OI, stop fixe",use_oi=False,fund=.0001,stopmode="fixe",**R)
go("hausse 4h>=4% + declencheur, stop fixe",persist=24,use_oi=False,use_fund=False,use_rng=False,r4hi=1,stopmode="fixe")
