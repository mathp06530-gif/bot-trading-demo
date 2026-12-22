# Labo « union » : prédire les cryptos et réunir les bots (22/12/2026)

Recherche seulement : aucun ordre, aucune clé, rien n'est branché sur les robots en cours.
Apprentissage sur le passé uniquement, frais 0,10 % aller-retour. Environ 1 800 réglages essayés au total, tous agents
compris : les meilleurs chiffres d'une recherche aussi large sont donc en partie dus à la chance. D'où le verdict sur une
**réserve** (cryptos classées 21 à 50 au volume, jamais regardées avant), passée une seule fois avec 3 versions figées.

## 1. Verdict sur la réserve (2024 -> 11/2026)

| Version figée | Déjà vu (top 20 ou 5 grandes) | Réserve | Conclusion |
|---|---|---|---|
| A. Sens de la prochaine bougie 4 h, 1 % les plus sûrs | 62,6 % (342 paris) | **56,0 %** [51 ; 61], net +0,04 % [-0,24 ; +0,29] (2 915 paris) | ne tient pas : acheter au même moment sans IA = 55,6 % |
| B. Bot unique (IA qui reçoit 4 bots à règles + infos de marché) | Sharpe 0,77, +13,6 %/an, baisse -28 % | **Sharpe 1,00** [0,08 ; 2,33], +16,9 %/an, baisse -23 % | tient, avec une grande incertitude |
| C. Élan 2 semaines (acheter les 20 % plus fortes, vendre les 20 % plus faibles) | Sharpe 1,15, +27,4 %/an | Sharpe 0,65 [-0,39 ; 2,05], +12,6 %/an | positif, pas prouvé |
| B + C moitié-moitié (assemblé après coup) | Sharpe 1,33, +21,5 %/an, baisse -15 % | Sharpe 1,11, +15,8 %/an, baisse -16 %, 52 % de semaines gagnantes | meilleure équipe |

Le bot unique a perdu en 2022-2023 (Sharpe -0,43) et en 2025 (-11 à -12 %). Gains par an sans levier fort, à 20 % de volatilité visée.
Les ordres partent une bougie de 4 h après le signal ; vrai financement et cryptos disparues comprises.

## 2. Classement des taux de réussite (examen 2024 -> 11/2026)

| Question posée | Taux | Sans IA | Gain net par pari |
|---|---|---|---|
| Couleur finale de la bougie 4 h quand 90 % du temps est écoulé | 91,2 % | - | 0 avant frais : le mouvement est déjà fait |
| La prochaine bougie 4 h sera-t-elle plus ample que d'habitude ? 20 % les plus sûrs | 90,6 % [89,6 ; 91,5] | 88,7 % (formule à 2 variables) | ne donne pas le sens |
| Idem, toutes les bougies | 72,2 % [71,4 ; 73,1] | 69,1 % | ne donne pas le sens |
| La crypto la mieux classée bat la dernière à 7 jours | 63,4 % [59 ; 69] | 59,8 % | -1,12 % |
| Sens à 7 jours, top 20, 2 % les plus sûrs | 63,0 % [53 ; 73] | 57,9 % | +1,70 %, fragile (+6,10 % en choix) |
| Sens 4 h, 5 grandes, 1 % les plus sûrs | 65,6 % [59 ; 72] (1re version), 62,6 % (figée) | 64,7 % / 62,6 % | +0,22 % / +0,12 %, puis +0,04 % sur la réserve |
| Sens 1 h / 20 min / 15 min / 5 min / 1 min, 1 % les plus sûrs | 58,5 / 59,8 / 60,0 / 57,5 / 56,8 % | ~50 % (bougies mélangées, 1 h : 54 %) | négatif de 5 min à 1 h ; 1 min non calculé |
| Sens de toutes les bougies, 1 min à 1 jour | 51 à 53 % | 50 % | -0,10 % environ |

## 3. Pourquoi 80-99 % de trades gagnants ne suffit pas

| Montage | Gagnants | Gain moyen | Perte moyenne | Net |
|---|---|---|---|---|
| Bot grille qui double la mise (BTC) | 99,6 % | +0,03 % du capital | -4,35 % | ~0,01 %, négatif en 2026 |
| Petit objectif, grand stop (0,25 / 3 ATR) | 93,6 % | +0,46 % | -5,63 % | +0,07 % [-0,15 ; +0,25], non prouvé |
| Couloir d'options 1 jour, vrais prix Deribit | 83,3 % | +0,18 % | -1,28 % | -0,06 % |
| Couloir d'options 7 jours ±1,5 (prix théoriques) | 90,2 % | +0,40 % | -5,07 % | -0,13 % |

## 4. +625 % en une semaine (152 semaines rejouées, équipe B + C top 20)

| Taille multipliée par | Semaines à +625 % | Compte vidé (-90 %) | 100 € deviennent (médiane) |
|---|---|---|---|
| 1 | 0 % | 0 % | 100 € |
| 40 | 3 % | 4 % | 87 € |
| 80 | 7 % | 34 % | 41 € |
| 150 | 16 % | 68 % | 0 € |
| 300 | 20 % | 80 % | 0 € |

Optimiste : ni liquidation anticipée, ni glissement supplémentaire. Aucun cas vérifié de +625 % par semaine répété n'a été trouvé.

## 5. Règles de l'équipe B + C

- **Marché** : 20 cryptos les plus échangées sur 30 jours (contrats USDT, plus de 60 jours d'existence), liste refaite chaque mois.
- **Bot unique** : chaque jour à 00 h UTC, une IA (LightGBM, 3 tirages, réapprise tous les 6 mois) lit les notes de 4 bots (tendance
  multi-vitesses, cassures 9 durées, Tortue, EMA 4 h), l'élan de 1 à 90 jours, la volatilité, le financement et l'état de BTC, puis donne une note de -1 à +1 par crypto.
- **Élan** : chaque lundi, acheter les 20 % qui ont le plus monté en 2 semaines, vendre les 20 % qui ont le plus baissé.
- **Taille** : note x 2 % / volatilité du jour / 20 ; on ne bouge que si la note change de plus de 0,25. Moitié du capital par bot. Exposition totale moyenne du bot unique : 0,3 fois le compte.
- **Sortie** : quand la note change ou que la crypto sort de la liste. Pas de stop serré.

## Limites
- Prix Binance, pas MoonX ; pas de glissement au-delà de 0,01 % par ordre. La réserve couvre les mêmes années que l'examen : ce n'est pas un test sur le futur. Elle est maintenant utilisée.
- `objectifs.json` : témoin tiré à 50/50 et financement non compté ; se fier au tableau 3, recalculé proprement. `taux80.json` : options valorisées avec DVOL, trop optimiste.
- `equipe.json` et `solidite-base.json` sont corrigés ; les autres fichiers `solidite-*` datent d'avant les corrections (financement, retard, rangs).

## Refaire les calculs
`LABO_UNION_CACHE=/tmp/union python -m labo_union.donnees`, puis `predire <durée>`, `equipe`, `solidite base`, `reserve`, `semaine`.
Paquets : numpy, pandas, scikit-learn, lightgbm.
