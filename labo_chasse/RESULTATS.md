# Labo « chasse aux liquidités » MoonX (19/12/2026)

Stratégie envoyée par Mathis (scalping/day trading sur MoonX, perpétuels BTC/ETH/SOL), recopiée règle par règle et testée sur les vraies bougies 1 min.

## Données

- Bougies **1 min** Binance USDⓈ-M perpétuels, **1/6/2021 → 17/12/2026** (data.binance.vision).
- **Open Interest** Binance toutes les **5 min** (fichiers « metrics » officiels). L'OI minute par minute n'existe pas en historique gratuit.
- **Clusters de liquidation Coinglass/Hyblock > 10 M$** : pas d'historique gratuit → **condition non testée** (on prend tous les niveaux qui passent les autres filtres).

## Règles codées (code/chasse.py)

| Règle de Mathis | Version codée |
|---|---|
| Niveaux : haut/bas de session Asie 01-09 h, Londres 09-15 h 30, NY 15 h 30-22 h (heure de Paris) | Haut/bas de chaque session terminée, valable 24 h, utilisé une seule fois |
| Equal highs/lows (< 0,05 %) | Sommets/creux 15 min (2 bougies de chaque côté) à moins de 0,05 %, dans les 48 h, jamais dépassés entre les deux |
| Cassure de +0,10 % à +0,35 % max en moins de 3 bougies 1 min | ≥ 0,10 % dans les 3 bougies qui suivent le 1er passage ; annulé si la mèche dépasse 0,35 % avant l'entrée |
| OI −1,5 % à −3 % sur la bougie de cassure | OI 5 min juste avant le passage → 1er relevé après la bougie de cassure ≤ −1,5 % (entrée seulement quand ce relevé est connu) |
| Volume > 2,5 × SMA 20 | Plus gros volume des bougies de cassure > 2,5 × moyenne des 20 bougies 1 min d'avant |
| Réintégration et clôture de l'autre côté en moins de 5 min | Clôture 1 min de l'autre côté du niveau dans les 5 min ; entrée à l'ouverture de la minute suivante |
| SL +0,08 % au-delà de la mèche extrême | Idem |
| TP1 50 % à +0,45 %, puis stop à BE +0,15 % | Idem |
| TP2 50 % à +0,90-1,20 % | 1,00 % (0,90 et 1,20 aussi testés) |
| Frais 0,12 % aller-retour | 0,12 % de la position, déduits de chaque trade |

Prudence : si le stop et l'objectif sont touchés dans la même minute, on compte le stop. Sortie forcée après 24 h (quasi jamais : 0,2 %).
**Contrôle hasard** : même sens, même distance de stop, mêmes sorties, mais à une minute tirée au hasard.

## Résultats BTC / ETH / SOL (règle exacte, TP2 1 %)

R = gain net en multiples du risque (avec 1 % de risque par trade, +0,10 R = +0,1 % du capital).

| Filtre | Trades (5,5 ans) | Atteint TP1 | Net / trade | **R / trade (frais inclus)** | R avant frais |
|---|---|---|---|---|---|
| Chasse seule (sans OI ni volume) | 9 803 | 45 % | −0,13 % | **−0,37** | −0,04 |
| + OI ≤ −1 % | 335 | 58 % | −0,04 % | −0,08 | +0,17 |
| **Règle exacte (OI ≤ −1,5 %, volume > 2,5×)** | **98** | **65 %** | **−0,02 %** | **+0,05 ± 0,10** | +0,26 |
| Variante volume > 5× | 74 | 76 % | +0,08 % | +0,30 ± 0,12 | +0,51 |

- Le hasard (même stop, mêmes sorties) fait −0,31 R : la chasse seule ne fait **pas mieux que le hasard**.
- La chute d'OI apporte une vraie information **avant frais** (−0,04 → +0,17 → +0,26 R), mais les 0,12 % de frais la mangent presque toute.
- **Seulement ~1,5 trade/mois** pour 3 cryptos (l'OI chute rarement de 1,5 % en 5 min).
- Stop moyen réel de la règle exacte : **0,83 %**, pas 0,25-0,45 % : les chasses avec grosse chute d'OI sont violentes, la mèche part loin.
- Par crypto : BTC 0,00 R (36), ETH +0,02 R (38), SOL +0,17 R (24). TP2 0,90 % : +0,03 R ; TP2 1,20 % : −0,04 R.
- Années : 83 trades en 2021-23, seulement 15 en 2024-26 (+0,27 R, trop peu pour conclure).

## Contre-épreuve sur 7 cryptos jamais regardées (XRP, DOGE, BNB, ADA, AVAX, LINK, LTC)

| Filtre | Trades | R / trade | R avant frais |
|---|---|---|---|
| Chasse seule | 20 554 | −0,32 | 0,00 |
| Règle exacte | 164 | **−0,30 ± 0,07** | −0,12 |
| Variante volume > 5× | 141 | **−0,28 ± 0,07** | −0,11 |
| Règle exacte 2024-26 | 56 | −0,47 | −0,28 |

Sur des marchés qui n'ont pas servi à regarder les chiffres, la règle exacte **perd** nettement, même avant frais. Le petit +0,05 R (et le +0,30 R de la variante) sur BTC/ETH/SOL n'était que de la chance.

**Verdict : rejetée telle quelle.** Pas de robot.

## Calcul 1 : espérance nette selon le taux de réussite

« Réussite » = le prix atteint TP1. Une fois TP1 touché, deux suites possibles :
- TP1 + stop à BE +0,15 % : 0,5 × 0,45 + 0,5 × 0,15 − 0,12 = **+0,18 %**
- TP1 + TP2 (1 %) : 0,5 × 0,45 + 0,5 × 1,00 − 0,12 = **+0,605 %**
- Perte : −(SL + 0,12 %)

q = part des trades gagnants qui vont jusqu'à TP2 (**mesuré : 48 %** sur la règle exacte).

**SL 0,35 % (milieu de ta fourchette)** — perte = −0,47 %

| Réussite | q = 0 % | **q = 48 % (mesuré)** | q = 100 % |
|---|---|---|---|
| 45 % | −0,177 % (−0,51 R) | **−0,086 % (−0,24 R)** | +0,014 % (+0,04 R) |
| 50 % | −0,145 % (−0,41 R) | **−0,043 % (−0,12 R)** | +0,068 % (+0,19 R) |
| 55 % | −0,112 % (−0,32 R) | **0,000 % (0,00 R)** | +0,121 % (+0,35 R) |

Sur 10 000 $ à 1 % de risque, 1 R = 100 $ : −0,24 R = −24 $ par trade.

| SL | Réussite minimum pour ne pas perdre (q = 48 %) |
|---|---|
| 0,25 % | 49 % |
| 0,35 % | 55 % |
| 0,45 % | 60 % |

Ton ratio 1:2,2 net n'est pas atteignable avec ces sorties : le meilleur trade (TP1 + TP2) donne +0,605 % net contre −0,47 % au stop (SL 0,35 %) = **1:1,29** (1:1,64 avec SL 0,25 %). Pour 1:2,2 net avec SL 0,35 %, il faudrait un gain moyen de +1,03 % net, donc TP2 vers 1,85 %.

## Calcul 2 : taille de position et levier (risque 1 %)

Taille = risque / (distance SL + frais). Levier conseillé **5x en marge isolée** : on reste dans la tranche 1x-9x (0,05 % par ordre, donc 0,10 % aller-retour au lieu de 0,12 %) et la liquidation est à ~19 % du prix, très loin du stop.

| Capital | SL | Risque | Taille sans frais (USDT) | **Taille frais inclus (USDT)** | Levier réel sur le capital | Marge à bloquer en 5x | Frais A/R | Perte au stop si taille sans frais |
|---|---|---|---|---|---|---|---|---|
| 5 000 $ | 0,25 % | 50 $ | 20 000 | **14 286** | 2,9x | 2 857 | 14 $ | 70 $ |
| 5 000 $ | 0,35 % | 50 $ | 14 286 | **11 111** | 2,2x | 2 222 | 11 $ | 64 $ |
| 5 000 $ | 0,50 % | 50 $ | 10 000 | **8 333** | 1,7x | 1 667 | 8 $ | 60 $ |
| 10 000 $ | 0,25 % | 100 $ | 40 000 | **28 571** | 2,9x | 5 714 | 29 $ | 140 $ |
| 10 000 $ | 0,35 % | 100 $ | 28 571 | **22 222** | 2,2x | 4 444 | 22 $ | 129 $ |
| 10 000 $ | 0,50 % | 100 $ | 20 000 | **16 667** | 1,7x | 3 333 | 17 $ | 120 $ |

« SL × levier = 1 % » donne un levier de 4x (SL 0,25 %), 2,9x (0,35 %), 2x (0,50 %) **sur tout le capital**. Les 5-15x ne sont qu'un réglage de marge : la perte au stop dépend de la taille, pas du levier affiché. Sans compter les frais, une perte « 1 % » coûte en vrai 1,2 à 1,4 %.

## Calcul 3 : checklist avant chaque entrée (exemple SHORT après chasse haussière ; tout inverser pour un LONG)

1. ☐ Niveau repéré en 15 min / 1 h : haut de la session Asie (01-09 h), Londres (09-15 h 30) ou NY (15 h 30-22 h) **déjà terminée**, ou deux sommets à moins de 0,05 % jamais dépassés entre eux.
2. ☐ Cluster de liquidations > 10 M$ entre +0,10 % et +0,30 % au-dessus du niveau (Coinglass / Hyblock).
3. ☐ Le prix dépasse le niveau d'**au moins +0,10 %** en **3 bougies 1 min maximum**.
4. ☐ La mèche n'a **jamais** dépassé **+0,35 %** au-dessus du niveau (sinon vraie cassure : pas de trade).
5. ☐ Volume de la bougie de cassure **> 2,5 × SMA 20** du volume 1 min.
6. ☐ OI en baisse d'**au moins −1,5 %** (jusqu'à −3 %) sur la bougie de cassure.
7. ☐ Une bougie 1 min ou 3 min **clôture sous le niveau** moins de **5 min** après le premier dépassement.
8. ☐ Stop = mèche la plus haute **+0,08 %**. Distance stop mesurée : ______ %.
9. ☐ TP1 à **−0,45 %** (ou VWAP s'il est plus loin) : **≥ 0,40 %** du prix, sinon pas de trade.
10. ☐ TP2 à **−0,90 / −1,20 %** (pool de liquidité opposé).
11. ☐ Taille = risque / (distance stop + 0,10 %) ; levier entre **1x et 9x** (5x conseillé), marge isolée.
12. ☐ Perte au stop frais compris ≤ 1 % du capital.
13. ☐ Ordres stop et TP1 posés **tout de suite** ; à TP1 : 50 % fermés, stop à **BE +0,15 %**.
14. ☐ Aucune autre position ouverte sur la même crypto.

## Pistes pour aller plus loin (testées ou à tester)

- L'information OI existe avant frais (+0,26 R sur BTC/ETH/SOL), mais elle ne se confirme pas sur les autres cryptos : à suivre seulement avec un OI **à la minute** en direct (API Binance), pour voir si le relevé 5 min la brouille.
- Les frais (0,10-0,12 %) mangent l'essentiel : une entrée en **ordre limite** (frais maker plus bas) changerait le calcul, si MoonX en propose.
- Le cluster de liquidations n'a pas pu être testé faute d'historique gratuit.

## Refaire le test

```
python3 code/dl.py BTCUSDT,ETHUSDT,SOLUSDT && python3 code/charge.py BTCUSDT,ETHUSDT,SOLUSDT
python3 code/run1.py && python3 code/run2.py && python3 code/ana.py
python3 code/run3.py XRPUSDT,DOGEUSDT,BNBUSDT,ADAUSDT,AVAXUSDT,LINKUSDT,LTCUSDT   # contre-épreuve
```
