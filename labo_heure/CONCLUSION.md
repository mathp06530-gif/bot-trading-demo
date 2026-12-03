# Labo « une heure max » : conclusion (2/12/2026)

Mathis voulait une stratégie avec des trades d'une heure maximum, appuyée par des preuves sérieuses.
On a pris 7 pistes d'études publiées et on les a testées avec les réglages des études (rien d'optimisé).
Les données : bougies 1 h Capital.com depuis 2017 (bougies 15 min depuis 2024), vrai spread, 3 périodes, test contre des heures prises au hasard.
Au total, 66 couples piste x marché. Tableau complet : RAPPORT.md.

**Résultat : aucune piste n'est solide.** Avant 2021, l'historique Capital.com a des prix vendeur et acheteur incohérents (spread parfois négatif). On juge donc surtout 2021-2023 et 2024-2026.

| Piste (source) | Ce qu'on trouve chez Capital.com |
|---|---|
| Dérive de nuit, indices US de 2 h à 3 h NY (NY Fed) | Disparue depuis 2021. Les auteurs l'ont confirmé en juillet 2026. |
| Fixings Londres et Tokyo, dollar (Krohn et al.) | L'effet existe avant frais (p < 0,05 sur plusieurs paires), mais il est plus petit que le spread. Les auteurs le disent aussi : seuls les teneurs de marché y gagnent. |
| Momentum de la dernière heure US (Gao, Baltussen) | Fort jusqu'en 2023 : US100 +3 pb net, et +7 pb les jours qui bougent de plus de 1 %. **Il s'inverse en 2024-2026** (-3,7 pb). Cela colle avec la piste « retournement de fin de séance » déjà en observation. |
| Même chose en version adaptative (suit ce qui a marché sur les 120 derniers signaux) | Ne rattrape pas l'inversion. US30 gagne à peine (+0,5 pb en 2024-2026), trop faible. |
| Bitcoin 22 h UTC (Quantpedia) | +2 à +3 pb avant frais sur chaque période, mais le spread crypto coûte 9 à 35 pb. Perdant. |
| Or : ouverture de Shanghai, fixings Londres (CBS) | Petit effet avant frais, mangé par le spread. |
| Retournement après une ouverture violente (Grant et al.) | Rien (2 ans de bougies 15 min). |

À retenir :
1. Les effets d'heure publiés sont réels avant frais : le hasard ne les explique pas. Mais ils valent 0,5 à 3 pb par trade, alors que le spread Capital.com coûte 0,3 à 2 pb sur les indices et le forex, et beaucoup plus sur la crypto et l'argent.
2. Le seul effet assez gros (fin de séance US les jours qui bougent) a changé de sens en 2024. Aujourd'hui, c'est le **retournement** qui marche, ce qui confirme la piste déjà suivie en direct.
3. Rien n'est ajouté à l'armée de bots.

---

# Partie 2 : crypto très court avec les frais MoonX / BYDFi (2/12/2026)

Frais BYDFi pour les futures perpétuels : 0,02 % par côté en ordre limite (4 pb aller-retour) et 0,055-0,06 % au marché (13 pb avec le glissement). Ces chiffres viennent de Coin Bureau (01/2026) et de FXEmpire. Le connecteur MoonX ne donne pas l'écart achat/vente du forex et des CFD : impossible de recalculer les pistes indices/or/forex avec les vrais frais MoonX. Mais même avec zéro frais, ces pistes étaient au mieux à +3 pb, et elles se sont inversées en 2024.

Données : bougies 5 min des perpétuels Binance, de 2020 à 11/2026 (BTC, ETH, SOL, XRP, DOGE), plus les taux de financement. 23 pistes × 5 cryptos ≈ 115 tests. Avec autant de tests, 1 ou 2 « p < 0,01 » peuvent sortir par pur hasard.

**Aucune piste ne gagne avec des ordres au marché.** Trois petites pistes tiennent sur les 3 périodes, mais seulement avec des ordres limite (et à condition qu'ils soient remplis) :
| Piste | Résultat |
|---|---|
| Capture du financement extrême sur BTC : 5 min avant le financement, se placer du côté qui le reçoit quand le taux dépasse 2 écarts-types, garder 1 h | +9 pb brut (12,6 / 6,8 / 6,6 selon la période), soit +5 pb net en limite, environ 60 trades par an. Le prix seul (sans le financement) est aussi positif sur les 3 périodes. Les seuils 1,5 et 3 écarts-types restent positifs. **Mais ça ne marche ni sur ETH, ni sur XRP, ni sur DOGE**, et c'est instable sur SOL. |
| Le BTC mène ETH : après une bougie 5 min du BTC à plus de 3 écarts-types, si ETH n'a pas encore suivi, prendre ETH dans le même sens pendant 1 h | +4,3 / +6,1 / +6,3 pb brut, soit +1,3 pb net en limite. C'est faux sur SOL et faible sur XRP et DOGE. |
| Achat dans l'heure qui suit l'échéance des options Deribit (vendredi 8 h-9 h UTC), BTC et ETH | BTC +10 / +4,7 / +8,7 pb, ETH +7,8 / +6,2 / +10,5 pb, soit environ +4 pb net en limite, une fois par semaine. Le sens a été choisi avant 2023 et s'est confirmé ensuite. |

Rejeté : momentum de fin de journée (fort avant 2023, disparu ensuite), excès de 5 min (ni le retour ni la suite ne tiennent), flux acheteurs, Shen 2022, ouverture de Wall Street, trou du CME (« le trou se referme » : faux, il perd sur BTC et SOL), heure avant le financement.

Ordres de grandeur : +5 pb par trade × environ 60 trades par an sur 1 000 € exposés (100 € avec un levier de 10), cela fait environ +30 € par an. C'est une vraie petite avance, pas une machine à 10 k€.

---

# Partie 3 : doubler ou tripler en 7 à 14 jours (2/12/2026)

Méthodes d'influenceurs codées avec leurs règles publiques : EMA 9/21 + RSI, RSI + Bollinger, chasse aux stops d'Asie (SMC/ICT), Silver Bullet ICT, rebond VWAP, tortues (Donchian), Supertrend 15 min. On y ajoute une référence « pile ou face ».
Banc d'essai : BTC, ETH et SOL de 2020 à 2026, bougies 5 min, frais MoonX au marché. Chaque fenêtre de 7 et de 14 jours depuis 2021 a été rejouée avec 6 façons de miser : prudent 2 %, 10 %, 25 %, 50 %, pyramide et martingale.
Tableau complet : RAPPORT_DOUBLER.md.

1. **Toutes les méthodes d'influenceurs perdent trade après trade une fois les frais payés**, de -0,02 R (Supertrend) à -0,64 R. Avec un stop serré en 5 min, les frais pèsent très lourd : même le pile ou face perd 0,4 à 0,8 R par trade.
2. Les meilleures chances de doubler en 14 jours ne viennent pas d'une méthode. Elles viennent du **levier pur** :

| Façon de jouer (14 jours) | Doublé | Triplé | Compte détruit |
|---|---|---|---|
| ETH acheté et gardé, levier x20 | 23,7 % | 17,1 % | 65,8 % |
| SOL acheté et gardé, levier x10 | 24,6 % | 13,0 % | 54,8 % |
| BTC acheté et gardé, levier x20 | 22,2 % | 12,8 % | 56,3 % |
| BTC acheté et gardé, levier x10 | 15,6 % | 5,7 % | 30,1 % |
| Supertrend SOL + martingale (meilleure méthode d'influenceur) | 16,1 % | 10,2 % | 57,1 % |
| Silver Bullet SOL + pyramide | 4,2 % | 1,7 % | 0 % (mais perte dans 90 % des cas) |

Acheter ou vendre donne à peu près les mêmes chances : c'est une loterie sur la volatilité, pas une prévision.
3. En clair, **doubler en 14 jours, ça arrive environ 1 fois sur 4 ou 5, et on perd tout environ 1 fois sur 2.** En moyenne, on perd de l'argent.
4. Ce qui reste à faire : ne jamais engager tout le compte dans ce type de pari. N'y mettre qu'une petite part qu'on accepte de perdre, et laisser le reste aux pistes du labo, qui ont une petite avance réelle.

Note : dans ce banc, la ligne « capture du financement » ne compte pas le financement reçu, elle est donc sous-estimée. Le vrai chiffre est dans RAPPORT_CRYPTO.md.

---

# Partie 4 : compte financé à 10 k (« prop firm ») (2/12/2026)

Aucune page publique de MoonX ni de BYDFi ne décrit un programme de compte financé. Le lien a été demandé à Mathis.
On a donc simulé un challenge type 2026 (FundedFX) : 85 $, objectif +8 % en 30 jours, perte max 4 % par jour et 8 % au total, 80 % des gains pour le trader, paiement toutes les 2 semaines.
Méthodes testées : BTC, ETH et SOL de 2021 à 2026, frais MoonX. Tableau : RAPPORT_PROP.md.

**C'est la première structure où les chiffres deviennent positifs, même sans avance réelle.** La perte est limitée au prix du challenge (85 $), alors que le gain ne l'est pas :
| Façon de jouer | Au moins 1 paiement | Paiement moyen | Coût moyen avant 1 paiement | Gain moyen par essai |
|---|---|---|---|---|
| 1 trade par jour, stop 2 %, objectif 4 %, 2 % risqués (SOL) | 23,8 % | 1 306 $ | 357 $ | +226 $ |
| Même chose sur ETH | 22,5 % | 924 $ | 378 $ | +123 $ |
| Supertrend 15 min, 1 % risqué (ETH) | 20,9 % | 1 005 $ | 407 $ | +125 $ |
| Scalping 5 min (pile ou face), toutes mises | 0 % | - | - | -85 $ |

Les limites, honnêtement :
1. Ce résultat vient des règles (perte plafonnée), pas d'un vrai talent. On paie environ 4 à 5 challenges avant un premier paiement.
2. Les frais simulés sont ceux de MoonX. Une société de comptes financés facture souvent plus cher sur la crypto (spread, commission), ce qui réduit ces chiffres.
3. D'autres règles (gain max par jour, interdiction des « paris », bots interdits) peuvent faire annuler un paiement. Dans la réalité, environ 7 % des participants touchent un paiement.
4. **Il faut avoir 18 ans et passer la vérification d'identité à son propre nom. Le compte d'un parent est interdit** (« tiers »).

## Partie 4 bis : avec les règles EXACTES de l'offre MoonX 10 k (capture de Mathis, 2/12/2026)

L'offre : 79 $, étape 1 à +10 %, perte max 4 % par jour et **6 %** au total, 5 jours de trading minimum, levier 1:100. Sur le compte financé : règle de cohérence 45 %, paiement tous les 14 jours, 80 % pour le trader.
Les 6 % de perte totale sont plus serrés que les 8 % du challenge type, ce qui fait baisser les chances.

- Sur 75 réglages testés (5 méthodes × 3 cryptos × 5 mises), **15 sont positifs**. En moyenne, ils sont négatifs.
- Le meilleur plan est 1 trade par jour sur ETH ou SOL, stop 2 %, objectif 4 %, 1,5 à 2 % du compte risqués :
  - challenge réussi 26 à 32 % du temps ;
  - au moins un paiement **12 à 16 %** du temps (1 essai sur 7 ou 8), 1 100 à 1 450 $ en moyenne ;
  - 500 à 640 $ dépensés en moyenne avant ce premier paiement, soit +64 à +134 $ par essai.
- Sur BTC, le même plan est presque à zéro. Le scalping et le Silver Bullet perdent.
- Ces chiffres sont fragiles : on a choisi le meilleur réglage parmi 75. Il faut s'attendre à moins en vrai.
- « Connectez votre IA (MCP) » est un bouton général de MoonX. Ce n'est pas une preuve que les bots sont autorisés sur un compte financé : il faut le confirmer dans les conditions de l'offre. Et il faut toujours avoir 18 ans, avec une vérification d'identité à son propre nom.
