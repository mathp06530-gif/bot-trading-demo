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
