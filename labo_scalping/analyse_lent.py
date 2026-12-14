"""Synthèse de lent.py : par réglage, tous marchés ensemble + par crypto ; anti-triche prix mélangés."""
import sys, json, collections
R = json.load(open(sys.argv[1]))
reg = collections.defaultdict(lambda: dict(a=[0, 0.0], b=[0, 0.0], m=[0, 0.0], pos=0, cr=[]))
for s, res in R.items():
    for k, v in res.items():
        nom, cle = k.split("|", 1)
        g = reg[cle]
        if nom == "vrai":
            g["a"][0] += v["app"][0]; g["a"][1] += v["app"][0] * v["app"][1]
            g["b"][0] += v["ex"][0]; g["b"][1] += v["ex"][0] * v["ex"][1]
            if v["app"][1] > 0 and v["ex"][1] > 0 and v["app"][0] >= 30 and v["ex"][0] >= 20:
                g["pos"] += 1; g["cr"].append(s)
        else:
            n = v["app"][0] + v["ex"][0]
            g["m"][0] += n; g["m"][1] += v["app"][0] * v["app"][1] + v["ex"][0] * v["ex"][1]
lig = []
for k, g in reg.items():
    f = lambda x: x[1] / x[0] if x[0] else 0.0
    lig.append((k, g["a"][0], f(g["a"]), g["b"][0], f(g["b"]), f(g["m"]), g["pos"], g["cr"]))
print("Réglages testés :", len(lig), "| positifs app ET examen, tous marchés ensemble :",
      sum(1 for x in lig if x[2] > 0 and x[4] > 0), "| dont battent les prix mélangés à l'examen :",
      sum(1 for x in lig if x[2] > 0 and x[4] > 0 and x[4] > x[5] + 5))
print("\nTop 20 (classés sur l'apprentissage) : réglage | app trades pb | examen trades pb | mélangé pb | cryptos positives 2 périodes")
for x in sorted(lig, key=lambda x: -x[2])[:20]:
    print(f"{x[0]:32s} | {x[1]:6d} {x[2]:+7.1f} | {x[3]:6d} {x[4]:+7.1f} | {x[5]:+7.1f} | {x[6]}/10 {','.join(x[7])}")
for fam in ("williams", "momentum_jour"):
    print(f"\n{fam} :")
    for x in lig:
        if x[0].startswith(fam): print(f"  {x[0]:32s} | app {x[1]:5d} {x[2]:+7.1f} | ex {x[3]:5d} {x[4]:+7.1f} | mélangé {x[5]:+7.1f} | {x[6]}/10")
