# Footprint « Kara » exact : signaux testés sur les aggTrades Binance (13/12/2026)

Règles relevées dans les vidéos (fichier `recherches/kara-footprint-regles.md` du projet), testées telles quelles.

## Données et réglages
- aggTrades du perpétuel BTCUSDT Binance, **mars + septembre de 2020 à 2026** (14 mois, 7,8 Go, 646 M de transactions).
- Barres **range de 10 cases**, case = 0,00625 % du prix (= **50 $ / 5 $ à 80 k$**, comme Kara ; ajusté au prix pour comparer les années). 2,7 M de barres.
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
- Le signal 6 (VAL de la semaine précédente + absorption, stop de 300 $, 8,3 R) joue sur une échelle bien plus grande. Il n'est pas testé ici : c'est la piste suivante, avec l'« absorption 4 h » (voir `../RESULTATS.md`).

Relancer : `barres.py <zip> <npz>` pour chaque mois, puis `signaux.py vrai|melange` et `bilan.py`.
