"""Règles figées le 23/12/2026, avant le premier trade. Ne pas les changer en cours de test : un changement
rend les résultats d'avant et d'après incomparables. Sources : labo du 22-23/12 (événements) et « Rebond Wall Street »."""

CAPITAL = 1000.0  # euros fictifs, un compte séparé par piste

PISTES = {
    "coree": {
        "nom": "Corée", "sens": -1, "plateformes": ["Upbit", "Bithumb"],
        "entree_s": 5 * 60, "retard_max_s": 10 * 60,  # entrée visée 5 min après l'ouverture, au pire 15 min après
        "duree_s": 24 * 3600, "stop": 0.20, "part": 0.10, "max": 10, "doublon_s": 48 * 3600,
        "regle": "Vente 5 min après l'ouverture d'une crypto en wons sur Upbit ou Bithumb, tenue 24 h, stop à 20 %.",
        "test": {"gagnants": 65, "net": 3.03, "cas": 210, "periode": "2025 à décembre 2026"},
    },
    "coinbase": {
        "nom": "Coinbase", "sens": 1, "plateformes": ["Coinbase"],
        "entree_s": 60, "retard_max_s": 2 * 60,
        "duree_s": 15 * 60, "stop": None, "part": 0.50, "max": 2, "doublon_s": 0,
        "regle": "Achat 1 min après l'ouverture d'une crypto en dollars sur Coinbase, revente 15 min plus tard.",
        "test": {"gagnants": 63, "net": 1.56, "cas": 87, "periode": "2025 à novembre 2026"},
    },
    "wallstreet": {
        "nom": "Rebond Wall Street", "sens": 1,
        "marches": {"SPY": ["US500", "S&P 500"], "QQQ": ["US100", "Nasdaq 100"], "DIA": ["US30", "Dow Jones"], "IWM": ["RTY", "Russell 2000"]},
        "seuil": 0.10, "seances": 5, "attente_s": 90, "retard_max_s": 15 * 60, "part": 0.25, "max": 4,
        "regle": "Achat à la clôture de Wall Street si l'indice finit dans les 10 % du bas de sa journée ; "
                 "vente à la première clôture au-dessus du plus haut de la veille, sinon après 5 séances.",
        "test": {"gagnants": 72, "net": 0.55, "cas": 705, "periode": "2018 à décembre 2026"},
    },
}
PREPARE_S = 40         # le contrat est cherché 40 s avant l'entrée
COMMISSION = 0.0006    # par ordre sur contrat crypto (tarif « preneur » de Bitget ; Gate et OKX sont autour)
GLISSE_STOP = 0.01     # un stop touché est toujours compté 1 % plus loin que son niveau, au moins
FRAIS_ETF = 0.0003     # par ordre, seulement si le prix Capital.com manque
FRAIS_TEST = 0.003     # aller-retour, dans les tests (sert au contrôle indépendant)
NUIT = 0.000230        # secours si Capital.com ne donne pas son taux par nuit
DEMI_SEANCES = {"2026-12-24", "2027-11-26"}  # Wall Street ferme à 13 h, heure de New York
