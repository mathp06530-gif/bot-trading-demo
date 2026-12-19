# Short des « long squeeze » (stratégie MoonX de Mathis) — backtest du 19/12/2026

Données : Binance perpétuels USDT (data.binance.vision), **15 cryptos** (BTC, ETH, SOL, XRP, DOGE, BNB, ADA, AVAX,
LINK, LTC, SUI, 1000PEPE, TRX, DOT, BCH), bougies **5 min** de 12/2021 à 11/2026 (7,6 millions de bougies),
**Open Interest** toutes les 5 min, **funding** réel de chaque fixing, **CVD** calculé avec le volume acheteur/vendeur
de chaque bougie. Frais MoonX 0,05 % par ordre (0,10 % aller-retour). Funding reçu par le short compté en bonus.
Périodes : 2022-23 et 2024-26 séparées. Anti-triche : OI pris avec 5 min de retard, funding = dernier fixing déjà payé,
si stop et objectif sont touchés dans la même bougie, on compte le stop.

## 1. Arbre de décision (Oui/Non)

```
Q1  Crypto du Top 15 en volume ?                                   Non -> PAS DE TRADE
Q2  Hausse sur 4 h entre +4 % et +8 % ?                            Non -> PAS DE TRADE
Q3  Amplitude des 30 dernières min < 0,60 % (blocage sous résistance) ?  Non -> PAS DE TRADE
Q4  OI +8 % à +15 % sur 2 h ET prix sur 2 h < +0,5 % ?              Non -> PAS DE TRADE
Q5  Funding > +0,045 % par 8 h ?                                   Non -> PAS DE TRADE
Q6  Heure : fixing (00 h, 08 h, 16 h UTC) -45 min / +15 min,
    ou ouverture US 9 h 30-11 h New York (15 h 30-17 h Paris) ?    Non -> ATTENDRE
Q7  Bougie 5 min clôture sous le support local (plus bas de la dernière heure)
    ET au moins -0,20 % sous le VWAP du jour ?                      Non -> ATTENDRE (max 1 h après Q5)
Q8  CVD 15 min <= -5 M$ (BTC) ou <= -1 M$ (altcoin) ?               Non -> ATTENDRE
Q9  Le prix revient sur le VWAP (à 0,05 % près) dans l'heure ?       Non -> ANNULER
    Oui -> SHORT. Stop = plus haut local + 0,60 %. Taille = 1 % du capital / distance du stop.
Q10 Prix -1,20 % ?  Oui -> fermer 40 %, stop à entrée -0,15 %.
Q11 OI baisse de plus de -1 % par bougie 15 min ?  Oui -> garder ; 2 bougies 15 min de suite sans cette baisse -> tout fermer.
```

## 2. Résultat du backtest

| Version | Trades (5 ans, 15 cryptos) | Gagnants | Moyenne par trade | 2022-23 | 2024-26 |
|---|---|---|---|---|---|
| **Règles exactes** | **0** | – | – | 0 | 0 |
| Conditions vraies n'importe quand dans les 2 h | 0 | – | – | 0 | 0 |
| Sans OI ni amplitude 30 min | 24 | 71 % | -0,15 R | +0,27 R (4) | -0,23 R (20) |
| Sans OI ni funding | 43 | 56 % | -0,07 R | -0,18 R | -0,03 R |
| Hausse 4 h ≥ 4 % + déclencheur seulement | 451 | 67 % | -0,10 R | -0,07 R | -0,11 R |
| Assoupli : funding > 0,02 %, OI 2 h > +2 % | 29 | 79 % | +0,04 R | +0,14 R (7) | +0,01 R (22) |
| Assoupli : funding > 0,02 %, OI 2 h > +3 % | 17 | 76 % | +0,07 R | +0,07 R (3) | +0,07 R (14) |
| Stop fixe 0,6 % au-dessus de l'entrée (ratio 1:2 annoncé), version large | 456 | 32 % | -0,28 R | -0,20 R | -0,33 R |

1 R = 1 % du capital (le risque). Les versions qui sortent « positives » ont 17 à 29 trades en 5 ans sur 15 cryptos
et +0,04 à +0,07 R : c'est du bruit, pas une avance.

Pourquoi zéro trade avec les règles exactes : la condition OI (+8 à +15 % en 2 h) n'existe que dans 4 043 bougies sur
7,6 millions ; avec la hausse 4 h de +4-8 %, il en reste 249 ; avec l'amplitude 30 min < 0,6 %, 4 ; avec le funding
> 0,045 %, **0**. Les 5 filtres ne sont jamais vrais en même temps.

Pourquoi les versions assouplies ne gagnent pas : le « dernier sommet local » est en moyenne à **3,1-3,4 %** au-dessus du
retest du VWAP. Le TP1 à -1,2 % ne vaut alors que ~0,35 R : beaucoup de petits gains, quelques gros stops.

### Le contraire est plus vrai (étude d'événement, short tenu 1/4/8 h, frais déduits)

| Signal | Nombre | Short 4 h | Short 8 h (2022-23 / 2024-26) |
|---|---|---|---|
| Témoin : short au hasard | 12 410 | -0,07 % | -0,10 / -0,11 % |
| Funding > 0,045 % | 1 009 | -0,44 % | +0,37 / -0,54 % |
| OI 2 h +8 à +15 % | 1 191 | -0,22 % | -0,11 / -0,57 % |
| OI 2 h ≥ +5 % et prix 2 h < 0,5 % | 2 333 | -0,21 % | -0,09 / -0,52 % |
| Hausse 4 h ≥ 8 % et funding > 0,02 % | 213 | -0,22 % | +1,41 / -1,52 % |

Depuis 2024, après un funding très haut ou une explosion d'OI, la hausse **continue** plus souvent qu'elle ne s'effondre
(shorter fait pire que shorter au hasard). En 2022-23 (marché baissier), c'était l'inverse. Ça dépend du régime du
marché : pas de règle stable dans un sens ni dans l'autre.

## 3. Trade gagnant moyen, compte 10 000 $, levier 8x (frais 0,10 %)

Levier 8x = position de 80 000 $. TP1 40 % à -1,20 %, TP2 60 % à -3,0 % (milieu de -2,5 / -3,5 %).

- Mouvement capté : 0,4 × 1,20 % + 0,6 × 3,0 % = **2,28 %** de la position = 1 824 $
- Frais : 0,10 % × 80 000 $ = 80 $
- **Net : 1 744 $ = +17,4 % du capital** (TP2 à -2,5 % : 1 504 $ / +15,0 % ; à -3,5 % : 1 984 $ / +19,8 %)
- Bonus funding reçu par le short : ~36 $ par fixing tenu (0,045 % × 80 000 $)

**Mais à 8x, la règle « 1 % de risque » ne tient pas** : un stop à seulement 0,6 % coûte 8 × (0,6 % + 0,1 %) = **-5,6 %**
du capital (-560 $), et au stop moyen mesuré (3,4 %), environ -28 %. Pour vraiment risquer 1 % :
- stop à 0,6 % -> position de 16 667 $ (levier 1,7x) -> trade gagnant moyen = **+363 $ (+3,6 %)** ;
- stop à 3,4 % (moyenne du backtest) -> position de 2 941 $ -> trade gagnant moyen = **+64 $ (+0,64 %)**.

Le ratio « 1:1,8 net » : avec un stop à 0,6 % et le TP1 à 1,2 %, le net est (1,2 - 0,1) / (0,6 + 0,1) = **1:1,57**.

## 4. Les 3 signaux d'alerte pour couper avant le stop (testés)

1. **Reprise du VWAP** : une bougie 5 min clôture à plus de **+0,10 % au-dessus du VWAP** -> couper.
2. **CVD qui se retourne** : CVD 15 min ≥ **+5 M$ (BTC) / +1 M$ (altcoin)** -> couper (les acheteurs reviennent).
3. **OI qui continue de monter** : OI **+2 %** depuis l'entrée alors que le prix est au-dessus de l'entrée -> couper
   (de nouveaux acheteurs entrent : carburant pour un short squeeze).

Testés sur la version large (451 trades) : sans alerte -0,10 R/trade ; VWAP -0,08 R ; **CVD -0,06 R (la meilleure)** ;
OI -0,07 R ; les 3 ensemble -0,07 R. Elles réduisent bien les pertes mais ne rendent pas le système gagnant.

## Verdict

Les règles exactes ne donnent **aucun trade en 5 ans** sur 15 cryptos ; les versions assouplies tournent autour de zéro
après frais. Rien à mettre dans un robot. Code : `labo_squeeze/` (`dl.sh` + `urls.py` téléchargent, `load.py`
prépare, `run1-4.py` et `ev.py` refont tous les chiffres ci-dessus).
