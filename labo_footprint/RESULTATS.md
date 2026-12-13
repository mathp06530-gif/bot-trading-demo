# Labo footprint / order flow sur le bitcoin (13/12/2026)

Idée testée : la vidéo « footprint » (logiciel Kara) lit le **delta** (acheteurs agressifs − vendeurs agressifs).
Capital.com n'a pas ce chiffre, Binance oui : chaque bougie donne le « taker buy volume ».

- Données : BTCUSDT 1 min Binance, 17/08/2017 → 30/11/2026 (4,88 millions de bougies, data.binance.vision).
- delta = 2 × volume acheteur agressif − volume total.
- Signaux testés (normalisés sur les 7 jours passés, rien du futur) :
  - **delta brut** sur 1/3/5/15/60 min ;
  - **imbalance** = delta / volume sur 1/3/5/15/60 min ;
  - **absorption** = delta fort mais le prix ne suit pas (z(imbalance) − z(rendement)).
- Réglages choisis sur **2017-2021**, jugés sur **2022-2026 jamais vus**. 1 position à la fois (pas de chevauchement).
- Frais aller-retour : futures maker 0,04 %, futures taker 0,10 %.
- Anti-triche : même chose sur **prix mélangés** (bougies mélangées) → doit rester ~50 %.

## Résultats à 5 et 15 min (la demande)

| Signal | Horizon | Réussite 2022-26 | Gain brut / trade | Après frais maker | Après frais taker |
|---|---|---|---|---|---|
| Suivre le delta (acheteurs agressifs) | 5 et 15 min | 46-49 % | ~0 % | négatif | négatif |
| Absorption 5 min, seuil 5 | 5 min | **56,5 %** (2 466 trades) | +0,023 % | −0,017 % | −0,077 % |
| Absorption 60 min, seuil 5 | 15 min | 54,0 % (631 trades) | +0,086 % | +0,046 % | −0,014 % |
| Rebond du prix seul (contrôle) | 5 min | 54,4 % | +0,005 % | négatif | négatif |
| Meilleur réglage sur prix mélangés | 5/15 min | 52,8-53,6 % | — | — | — |

- **Suivre le delta ne marche pas** (même légèrement à l'envers).
- **L'absorption est un vrai signal** (56 % hors échantillon, chaque année 2022-2026 au-dessus de 55 % à 5 min, mieux que le rebond de prix seul, rien de pareil sur prix mélangés).
- Mais à 5-15 min le mouvement est **plus petit que les frais** : 0 réglage positif après frais taker sur 2022-26 ; 1 seul sur 102 après frais maker (et il chute sous 50 % en 2025-26).

## Piste suivante trouvée : absorption sur 4 h, tenir 1 à 4 h

Le réglage qu'on aurait choisi en regardant **seulement 2017-2021** (absorption 240 min, seuil 5, sortie après 240 min) :

| Période | Trades | Réussite | Après frais taker 0,10 % |
|---|---|---|---|
| 2017-2021 (choix) | 98 | 65,3 % | +0,73 % / trade |
| 2022-2026 (jamais vu) | 60 | 58,3 % | **+0,52 % / trade** |
| Prix mélangés 2022-26 | 15 | 33 % | −0,40 % |

Par année (2022-26) : +0,14 / −0,30 / +1,59 / +0,68 / +0,98 %. Sortie à 60 min : 96 trades, 55 %, +0,18 %.

**Attention** : seulement ~1 trade par mois, 2023 négatif, et 18 combinaisons essayées → peut être de la chance.
À confirmer en **test direct sans ordres** avant tout.

Limite : 07/2022 → 03/2023 Binance a mis le BTC sans frais (volumes gonflés), ça brouille le delta sur cette période.

Relancer : `python3 charge.py <dossier_zips> btc1m.pkl` puis `delta2.py vrai|melange`, `controle.py`, `horizons.py`.

## Test du retard d'entrée (13/12, `retard.py`) avant le passage en direct

Absorption 4 h, sortie 240 min, 2022-2026 jamais vu, après frais taker :
entrée sans retard +0,52 %/trade, 1 min +0,63 %, 2 min +0,52 %, 5 min +0,32 %, 10 min +0,12 %.
Les seuils voisins (4,5 et 5,5) restent positifs aussi. Le robot direct tourne chaque minute (`absorption/`).
