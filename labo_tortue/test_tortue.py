"""python -m pytest labo_tortue : chaque règle de la vidéo vérifiée sur des bougies fabriquées."""
import numpy as np
import pandas as pd

from .strategie import Frais, Reglages, seul


def _df(barres):
    return pd.DataFrame(barres, columns=["open", "high", "low", "close"], dtype=float,
                        index=pd.date_range("2020-01-01", periods=len(barres)))


CALME = [(100, 101, 99, 100)] * 60      # N = 2, canal 99-101


def test_entree_ajouts_stop_et_taille():
    # monte de 101 à 104,5 : entrées à 101, 102, 103, 104 (0,5N = 1) puis chute au stop 104 - 2N = 100
    courbe, t = seul(_df(CALME + [(100, 104.5, 100, 104.5), (104.5, 104.5, 98, 98.5)]),
                     Reglages(filtre=False, ventes=False), capital=100_000)
    assert len(t) == 1 and t[0]["unites"] == 4 and t[0]["entree"] == 101
    assert t[0]["sortie"] == 100 and t[0]["motif"] == "stop"
    # 1 unité = 1 % du compte / N = 500 pièces ; pertes 1 + 2 + 3 + 4 = 10 points
    assert abs(t[0]["gain"] + 5000) < 1e-6 and abs(courbe[-1] - 95_000) < 1e-6


def test_stop_une_unite_perd_2_pourcent():
    # un vieux creux à 90 éloigne le canal de sortie : c'est bien le stop à 2N qui coupe
    b = CALME[:20] + [(100, 101, 90, 100)] + CALME[21:] + [(100, 101.5, 100, 101.2), (101.2, 101.2, 96.5, 96.6)]
    _, t = seul(_df(b), Reglages(filtre=False, ventes=False, sortie=50))
    assert t[0]["unites"] == 1 and t[0]["sortie"] == 97 and abs(t[0]["r"] + 1) < 1e-9


def test_vente_est_le_miroir():
    haut = _df(CALME + [(100, 104.5, 100, 104.5), (104.5, 104.5, 98, 98.5)])
    bas = pd.DataFrame({"open": 200 - haut.open, "high": 200 - haut.low, "low": 200 - haut.high,
                        "close": 200 - haut.close})
    r = Reglages(filtre=False)
    a, b = seul(haut, r)[1], seul(bas, r)[1]
    assert a[0]["sens"] == 1 and b[0]["sens"] == -1 and abs(a[0]["gain"] - b[0]["gain"]) < 1e-6


def _tendance():
    """Une longue hausse (cassure gagnante) sortie par le canal 10 jours, puis un calme de 25 jours."""
    b = list(CALME)
    b += [(100 + i, 102 + i, 100 + i, 101.5 + i) for i in range(20)]
    b += [(121, 121, 105, 106)]
    return b + [(106, 107, 105, 106)] * 25


def test_sortie_canal_10_jours_sans_objectif():
    _, t = seul(_df(_tendance()), Reglages(filtre=False, ventes=False))
    assert t[0]["motif"] == "canal" and t[0]["sortie"] == 110 and t[0]["gain"] > 0


def test_filtre_ignore_apres_une_gagnante_et_secours_55_jours():
    b = _tendance() + [(106, 108.5, 106, 108.4)] + [(108, 108.4, 107.5, 108)] * 2
    sans = seul(_df(b), Reglages(filtre=False, ventes=False))[0]
    avec = seul(_df(b), Reglages(filtre=True, ventes=False))[0]
    assert sans[-1] != sans[len(_tendance()) - 1]          # sans filtre : la cassure de 107 est prise
    assert avec[-1] == avec[len(_tendance()) - 1]          # avec filtre : ignorée
    b += [(108, 125, 108, 125)]                            # dépasse aussi le plus haut 55 jours (121)
    secours = seul(_df(b), Reglages(filtre=True, ventes=False))[0]
    rien = seul(_df(b), Reglages(filtre=True, secours=False, ventes=False))[0]
    assert secours[-1] != secours[-2] and rien[-1] == rien[-2]


def test_aucun_regard_vers_le_futur():
    g = np.random.default_rng(1)
    c = 100 * np.exp(np.cumsum(g.normal(0, .02, 600)))
    o = np.concatenate([[100], c[:-1]])
    d = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.005, "low": np.minimum(o, c) * .995, "close": c},
                     index=pd.date_range("2020-01-01", periods=600))
    f = Frais(.001, .05, .05)
    assert np.allclose(seul(d)[0][:400], seul(d.iloc[:400])[0])
    entier, coupe = seul(d, frais=f)[0], seul(d.iloc[:400], frais=f)[0]
    assert np.allclose(entier[:399], coupe[:399])
