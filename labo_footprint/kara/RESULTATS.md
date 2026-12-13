# Footprint « Kara » exact : signaux testés sur les aggTrades Binance (13/12/2026)

Règles relevées dans les vidéos (fichier `recherches/kara-footprint-regles.md` du projet), testées telles quelles.

## Données et réglages
- aggTrades du perpétuel BTCUSDT Binance, **mars + septembre de 2020 à 2026** (14 mois, 7,8 Go, 606 M de transactions).
- Barres **range de 10 cases**, case = 0,00625 % du prix (= **50 $ / 5 $ à 80 k$**, comme Kara ; ajusté au prix pour comparer les années). 2,6 M de barres.
- bid × ask par case. Imbalance en **diagonale 3:1**, empilement **3 prix**, volume minimum automatique = médiane des 500 barres précédentes.
- 1 position à la fois, durée max 4 h. Si stop et objectif sont touchés dans la même barre, on compte le stop (prudent).
- Choix des réglages sur **2020-2022**, jugement sur **2023-2026**. Contrôle **barres mélangées** (même footprint, ordre au hasard).
- Frais aller-retour : maker 0,04 %, taker 0,10 %.

## Résultats (2023-2026, jamais vus)

| Signal de Kara | Trades | Réussite | Gain brut / trade | Après frais taker | Prix mélangés |
|---|---|---|---|---|---|
| 1. Zone d'imbalances empilées, achat au retour, objectif 1 R | 134 292 | 33,6 % | −0,008 % | −0,108 % | 39,2 % / −0,005 % |
| 2. Poor high/low, aller chercher l'extrême (1 R) | 260 | 16,2 % | −0,016 % | −0,116 % | 39,2 % / −0,002 % |
| 3. Gap, aller rechercher la case vide (0,5 R) | 99 941 | 33,9 % | +0,002 % | −0,098 % | 27,0 % / −0,000 % |
| 4. Absorption au plus bas → achat (gros volume ×5, 5 barres sans nouveau plus bas) | 16 929 | 27,7 % | −0,049 % | −0,149 % | 32,5 % / −0,002 % |
| 5. Acheteurs piégés au plus haut → vente | 16 247 | 27,7 % | −0,047 % | −0,147 % | 33,2 % / +0,001 % |

(Tous les réglages sont dans `bilan.txt` : 1 à 3 R, 1 à 5 barres de confirmation, volume ×3/×5/×10. Aucun n'est positif, même sur 2020-2022.)

## Ce que ça veut dire
- **Aucun signal ne bat le hasard.** Ils font même un peu **moins bien que les barres mélangées**. Les stops « juste derrière » une zone ou un extrême sont touchés plus souvent que par hasard : le prix revient chercher la case d'à côté (chasse aux stops).
- Faire l'inverse (par exemple vendre après une « absorption ») donne environ +0,045 % brut, ce qui reste sous les frais taker (0,10 %).
- **Le vrai mur, ce sont les frais** : avec les barres de 50 $, le risque moyen est de 0,03 à 0,15 %. Les frais taker coûtent donc 1 à 3,5 R par trade.
- Le signal 6 est testé plus bas (échelle plus grande, frais moins lourds).

Relancer : `barres.py <zip> <npz>` pour chaque mois, puis `signaux.py vrai|melange` et `bilan.py`.

## Signal 6 : trade de la semaine (testé le 13/12, `signal6_semaine.py`)

Bougies 1 min Binance 2017-2026. Profil de volume de la semaine précédente (cases 0,1 %, zone de valeur 70 %).
**Vente** quand une hausse de 1 / 1,5 / 2,5 % en 1 h vient buter sur la VAL ou la VAH de la semaine précédente, que le prix repasse dessous
et que les acheteurs sont « absorbés » (imbalance 1 h z ≥ 0 / 1,5 / 2,5). **Achat** dans le cas inverse.
Stop au-dessus du plus haut de l'heure (risque moyen 0,5 à 1 %), objectif 2 / 4 / 8 R, frais 0,10 %.

- 2017-2021 (période de choix) : **0 réglage positif sur 27**.
- 2022-2026 : 2 réglages à peine positifs (+0,04 % et +0,00 %/trade), avec 21 à 111 trades. Les prix mélangés font aussi bien.
- À 8 R, la réussite est de 13-15 %, juste au-dessus du point mort brut (11 %) : les frais mangent le reste.

**Conclusion** : le trade de la semaine ne tient pas en règle automatique. Le seul morceau du footprint qui ressort est l'absorption 4 h, en test direct sans ordres (`absorption/`).

```
                            n         reussite         net_pct         risque_pct        
periode               2017-21 2022-26  2017-21 2022-26 2017-21 2022-26    2017-21 2022-26
hausse absorption R                                                                      
0.010  0.0        2.0    1001     871    0.326   0.332  -0.138  -0.090      0.849   0.560
                  4.0     876     756    0.203   0.216  -0.155  -0.053      0.818   0.534
                  8.0     814     676    0.128   0.139  -0.130  -0.076      0.810   0.532
       1.5        2.0     303     224    0.300   0.272  -0.186  -0.126      0.728   0.479
                  4.0     291     213    0.189   0.202  -0.234  -0.007      0.733   0.473
                  8.0     285     203    0.112   0.113  -0.277  -0.111      0.733   0.476
       2.5        2.0      55      36    0.309   0.306  -0.204  -0.094      0.747   0.500
                  4.0      53      35    0.151   0.200  -0.422  -0.041      0.757   0.495
                  8.0      53      35    0.132   0.086  -0.288  -0.233      0.757   0.495
0.015  0.0        2.0     597     413    0.340   0.327  -0.110  -0.098      1.004   0.683
                  4.0     526     371    0.215   0.213  -0.089  -0.056      0.971   0.645
                  8.0     495     342    0.154   0.155  -0.045  -0.075      0.963   0.651
       1.5        2.0     178     113    0.298   0.257  -0.154  -0.060      0.857   0.566
                  4.0     173     111    0.185   0.189  -0.267   0.044      0.861   0.567
                  8.0     170     108    0.141   0.130  -0.200  -0.080      0.860   0.575
       2.5        2.0      41      22    0.317   0.318  -0.177  -0.018      0.810   0.592
                  4.0      39      21    0.179   0.190  -0.389   0.001      0.828   0.588
                  8.0      39      21    0.179   0.143  -0.142  -0.084      0.828   0.588
0.025  0.0        2.0     214     123    0.327   0.285  -0.220  -0.135      1.427   0.979
                  4.0     194     112    0.222   0.196  -0.198  -0.042      1.337   0.923
                  8.0     189     108    0.164   0.139  -0.253  -0.201      1.348   0.916
       1.5        2.0      72      35    0.278   0.200  -0.165  -0.117      1.237   0.808
                  4.0      71      35    0.211   0.171  -0.318  -0.078      1.231   0.808
                  8.0      70      35    0.157   0.143  -0.437  -0.170      1.231   0.808
       2.5        2.0      19       6    0.263   0.000  -0.368  -0.640      1.045   0.540
                  4.0      19       6    0.211   0.000  -0.333  -0.640      1.045   0.540
                  8.0      19       6    0.211   0.000  -0.060  -0.640      1.045   0.540
```
