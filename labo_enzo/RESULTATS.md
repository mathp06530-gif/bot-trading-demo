# Labo « Enzo - Trading IA » (14/12/2026)

Demande de Mathis : étudier la chaîne Telegram « Enzo - Trading IA » (5 184 abonnés), trouver sa stratégie,
la faire marcher, et écrire un prompt pour Cubrik. Tout en papier : **aucun ordre réel, aucune inscription avec son code.**

## Ce qu'on sait de lui (5 captures envoyées par Mathis)

- Description : « Ma Stratégie & Méthode De Trading IA, c'est ici : » + un lien (pas encore lu).
- Cartes de partage **MoonX** (BYDFi) avec son **code de parrainage ENZOX** et un QR code :
  BTC long x25 isolé +73,3 % (6/12, entrée 45 066,82, prix marqué 46 388,90, position encore ouverte),
  XRP long x25 croisé +43,1 % (7/12, 0,7897 → 0,8033).
- Le 11/12 : 4 shorts ouverts en même temps (INJ x20, SOL x20, HYPE x20, XRP x25), 12 500 à 17 900 USDT
  de marge chacun. Stops : INJ et XRP juste avant la liquidation (+4,2 % et +3,1 % de prix),
  SOL et HYPE remontés au prix d'entrée. XRP : objectif 0,7091 (-8 % de prix).
- Introuvable sur Google, Instagram/TikTok/YouTube non identifiés (20 noms de chaîne essayés sur t.me).

## Vérifications

- **Les prix sont de vrais prix du marché** (bougies 1 min Binance) : BTC a bien coté 45 066 (4-6/12) puis 46 389 (6/12),
  XRP 0,7897 et 0,8033 le 7/12, les 4 shorts du 11/12 correspondent à 14 h-15 h UTC. Les % affichés = mouvement x levier, exact.
- Ce qu'on **ne peut pas** vérifier : compte réel ou démo (BYDFi a un mode démo), et ses pertes (aucune montrée).
- BYDFi/MoonX reverse **5 à 70 % des frais de trading** des filleuls à l'affilié : plus les abonnés tradent
  (et à fort levier), plus il gagne, qu'ils gagnent ou perdent.

## Test de sa méthode visible

Code : `code/enzo.py` (+ `code/charge.py`, `code/compte.py`). Bougies 5 min des perpétuels Binance, 10 cryptos
(BTC, ETH, XRP, SOL, INJ, DOGE, ADA, AVAX, LINK, HYPE), 01/2021 → 11/2026. Une décision par jour à 14 h UTC,
même sens sur toutes les cryptos, levier x25, stop 2 % ou 3,4 % (juste avant liquidation), stop au prix d'entrée
après +1 % ou +2 % (ou jamais), objectif 2/4/8 %, sortie forcée après 23 h 55. Frais MoonX taker 0,055 % + glissement.
Le « sens IA » est inconnu : 5 façons de le choisir + le hasard (20 tirages). Choix sur 2021-23, jugement sur 2024-26.

| Choix du sens | Meilleur réglage (2021-23) | Examen 2024-26, par trade (prix) | Gagnants |
|---|---|---|---|
| Tendance BTC 4 h (EMA 20/50) | TP 8 %, stop 3,4 %, BE +1 % = **copie Enzo** | **-0,04 %** (≈ -1 % de la marge) | 22 % |
| Tendance propre 4 h | TP 8 %, stop 2 % | -0,13 % | 35 % |
| Suivre 24 h | TP 8 %, stop 2 % | -0,16 % | 35 % |
| Contre 24 h | TP 8 %, stop 2 % | -0,09 % | 37 % |
| RSI 1 h extrêmes | TP 8 %, stop 3,4 % | -0,50 % | 41 % |
| Hasard (360 essais) | — | -0,14 % en moyenne, **0/360 positif** | ~22 % |

**450 réglages, 0 positif à la fois en apprentissage et à l'examen.** Le meilleur (tendance BTC 4 h, exactement
la structure d'Enzo) est presque à zéro avant frais : les frais (~0,13-0,17 % par aller-retour) font la perte.

### Compte simulé 300 € (examen 2024-11/2026, fenêtres réelles de 30 jours)

| Méthode copiée | Marge par position | x2 en 30 j | Tout perdre | Médiane après 30 j |
|---|---|---|---|---|
| Tendance BTC 4 h | 5 % | 26 % | 19 % | 132 € |
| Tendance BTC 4 h | 10 % | 29 % | 83 % | 7 € |
| Tendance BTC 4 h | 20 % | 30 % | 100 % | 0 € |
| Sens au hasard | 10 % | 18 % | 41 % | 52 € |

Gardé 2024-2026 sans s'arrêter : 0 € dans tous les cas.

### Le point clé : les captures

Avec la méthode copiée, **78 % des trades perdent**, mais elle produit quand même **~44 captures à +40 % ou plus
par mois** (1 111 à +70 % en 2 ans). **Un sens tiré au hasard en produit autant (~42/mois).** Montrer seulement
les gagnants ne prouve donc rien : n'importe qui à x25 a de quoi poster des +43 % et +73 % chaque jour.

## Prompt Cubrik

`PROMPT_CUBRIK.md` : version testable (levier x10, garde-fous, pertes notées, comparaison au hasard), démo seulement.

## Reste à faire

Lire le lien « C'est ici » de sa description et ses éventuelles vidéos (lien demandé à Mathis) : si une vraie règle
d'entrée y est donnée, elle sera testée avec ce même code (`signaux()` dans `enzo.py`).
