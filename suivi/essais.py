"""Essais du robot sur des prix inventés, avec une fausse horloge : python -m suivi.essais (aussi lancé sur GitHub avant chaque départ)."""
import json

from . import controle, regles as R
from .robot import Robot, neuf
from .sources import Indisponible

T0 = 1_800_000_000 // 86400 * 86400 + 6 * 3600  # une ouverture à 6 h pile
K = {"venue": "Bitget", "sym": "TESTUSDT", "unite": 1.0, "mult": 1, "volume": 1, "depuis": 0}


class Faux:
    """Source inventée : `prix(t)` donne le cours, l'écart acheteur/vendeur est de 0,1 %."""

    def __init__(self, prix, pf="Upbit", visible=-3600, ouvertures=None):
        self.prix, self.t, self.panne, self.taux, self.ecart = prix, T0 - 7200, set(), 0.0, 0.0005
        self.o = ouvertures or [(pf, "TEST", T0, visible)]
        self.plateforme, self.binance, self.L, self.per, self.capital_ok = 1.0, ("TESTUSDT", 1), [], None, True

    def _v(self, nom):
        if nom in self.panne:
            raise Indisponible("panne d'essai")

    def marches(self, pf):
        self._v(pf)
        return {"VIEUX"} | {tok for p, tok, t0, v in self.o if p == pf and self.t >= t0 + v}

    def sans_echange(self, pf, liste):
        return set()

    def premiere_minute(self, pf, tok):
        self._v(pf)
        t0 = next(t for p, k, t, _ in self.o if (p, k) == (pf, tok))
        return t0 if self.t >= t0 else None

    def prix_plateforme(self, pf, tok):
        return self.prix(self.t) * self.plateforme

    def symbole_binance(self, tok):
        return self.binance

    def contrat(self, tok, avant):
        return dict(K)

    def carnet(self, c):
        self._v("carnet")
        p = self.prix(self.t)
        return [(p * (1 - self.ecart), 1e9)], [(p * (1 + self.ecart), 1e9)]

    def bougies(self, c, a, b):
        self._v("carnet")
        r = []
        for m in range(int(a // 60 * 60), int(b) + 1, 60):
            x = [self.prix(s) for s in range(m, min(m + 60, int(self.t) + 1), 10)]
            if x:
                r.append((m, x[0], max(x), min(x), x[-1]))
        return r

    def financement(self, c, a, b):
        return self.taux * sum(a < h <= b for h in range(int(a // 14400 * 14400), int(b) + 1, 14400))

    def minutes_binance(self, sym, jour):
        from datetime import datetime, timezone
        d = int(datetime.fromisoformat(jour).replace(tzinfo=timezone.utc).timestamp())
        return [(m, self.prix(m), max(self.prix(m), self.prix(m + 50)), min(self.prix(m), self.prix(m + 50)), self.prix(m + 50)) for m in range(d, d + 86400, 60)]

    def seances(self, etf):
        self._v("Yahoo")
        if etf != "SPY" or not self.L:
            raise Indisponible("absent")
        return [dict(x) for x in self.L], self.per

    def capital(self):
        src = self

        class Api:
            def marche(self, epic):
                return {"snapshot": {"marketStatus": "TRADEABLE", "bid": src.cfd - 0.5, "offer": src.cfd + 0.5}, "instrument": {"overnightFee": {"longRate": -0.02}}}

            def deconnexion(self):
                pass
        return Api() if self.capital_ok else None


def derouler(src, jusqu_a, pas=30, absences=(), depart=None):
    r = Robot(json.loads(json.dumps(neuf(src.t if depart is None else depart))), src, lambda: src.t)
    while src.t < jusqu_a:
        if not any(a <= src.t < b for a, b in absences):
            r.tour()
            r.e = json.loads(json.dumps(r.e))  # comme si le robot redémarrait à chaque tour
            assert all(x[1] for x in r.e["controles"]), r.e["controles"]
        src.t += pas
    return r.e


def proche(a, b, tol=0.02):
    assert abs(a - b) <= tol, (a, b)


def essais():
    # 1. Corée : baisse de 10 % en 24 h ; commission 0,06 % x 2, écart 0,1 %, financement reçu par le vendeur
    s = Faux(lambda t: 100 if t < T0 + 300 else 100 * (1 - 0.10 * min(1, (t - T0 - 300) / 86400)))
    s.taux = 0.0001
    e = derouler(s, T0 + 2 * 86400)
    f = e["comptes"]["coree"]["fermes"][0]
    proche(f["net_pct"], 100 * (1 - 90 * 1.0005 / 99.95) - 0.06 * (1 + 0.9) + 0.06, 0.02)
    proche(f["euros"], f["net_pct"], 0.01)  # mise de 100 €
    assert f["retard_s"] == 0 and f["motif"] == "durée" and not f["reconstitue"] and f["sortie"] == T0 + 300 + 86400
    assert controle.controler(e, s, s.t + 86400) and abs(e["comptes"]["coree"]["fermes"][0]["controle"] - 9.7) < 0.02
    # 2. Stop : pic de 25 % pendant une seule minute, vu sur les bougies même si le prix est déjà redescendu
    pic = lambda t: 125 if T0 + 7215 <= t < T0 + 7225 else 100
    f = derouler(Faux(pic), T0 + 9000)["comptes"]["coree"]["fermes"][0]
    assert f["motif"] == "stop" and f["net_pct"] < -21
    # 3. Prix qui saute le stop pendant une panne : la perte est celle du premier prix disponible, pas celle du stop
    f = derouler(Faux(lambda t: 100 if t < T0 + 7200 else 150), T0 + 20000, absences=[(T0 + 5000, T0 + 15000)])["comptes"]["coree"]["fermes"][0]
    assert f["motif"] == "stop" and f["reconstitue"] and -53 < f["net_pct"] < -51, f
    # 4. Robot absent à l'entrée : signal manqué, capital intact, et résultat théorique connu ensuite
    s = Faux(lambda t: 100 if t < T0 + 300 else 90)
    e = derouler(s, T0 + 2 * 86400, absences=[(T0 - 60, T0 + 1800)])
    assert e["signaux"][0]["statut"] == "manque" and e["comptes"]["coree"]["capital"] == 1000 and not e["comptes"]["coree"]["fermes"]
    assert e["secondes_panne"] >= 1800
    # 5. Robot absent à la sortie : prix de la bonne minute, pas celui du retour
    f = derouler(Faux(lambda t: 100 if t < T0 + 86400 + 900 else 50), T0 + 2 * 86400, absences=[(T0 + 80000, T0 + 95000)])["comptes"]["coree"]["fermes"][0]
    assert f["reconstitue"] and abs(f["net_pct"]) < 0.5, f
    # 6. Même crypto sur Bithumb après Upbit : une seule vente. Autre crypto du même nom : refusée. Pas de contrat Binance : refusée
    e = derouler(Faux(lambda t: 100, ouvertures=[("Upbit", "TEST", T0, -60), ("Bithumb", "TEST", T0 + 3600, -60)]), T0 + 9000)
    assert [x["statut"] for x in e["signaux"]] == ["hors", "pris"]
    s = Faux(lambda t: 100); s.plateforme = 50
    assert derouler(s, T0 + 2000)["signaux"][0]["statut"] == "hors"
    s = Faux(lambda t: 100); s.binance = None
    assert derouler(s, T0 + 2000)["signaux"][0]["statut"] == "hors"
    # 7. Coinbase : achat à 1 min, 15 min, moitié du compte ; carnet en panne 40 s : entrée réessayée, retard noté
    s = Faux(lambda t: 100 if t < T0 + 200 else 102, pf="Coinbase")
    f = derouler(s, T0 + 3000, pas=10)["comptes"]["coinbase"]["fermes"][0]
    assert f["mise"] == 500 and f["sortie"] == T0 + 960
    proche(f["net_pct"], 100 * (102 * 0.9995 / 100.05 - 1) - 0.06 * 2.02, 0.02)
    # 8. Liste vide ou en panne : rien ne devient « nouveau »
    s = Faux(lambda t: 100); s.panne = {"Upbit", "Bithumb", "Coinbase"}
    assert not derouler(s, T0 + 2000)["signaux"]
    # 9. Contrat introuvable à la sortie : la position reste ouverte avec une alerte, aucun prix inventé
    s = Faux(lambda t: 100)
    r = Robot(neuf(s.t), s, lambda: s.t)
    while s.t < T0 + 86400 + 400:
        s.panne = {"carnet"} if s.t > T0 + 86400 else set()
        r.tour()
        s.t += 60
    assert r.e["comptes"]["coree"]["ouverts"][0]["alerte"]
    wall_street()
    print("Tous les essais du robot sont bons.")


def wall_street():
    from datetime import datetime
    from .robot import NY
    h = lambda j, x: datetime.fromisoformat(f"{j}T{x}").replace(tzinfo=NY).timestamp()
    J = ["2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07", "2027-01-08", "2027-01-11"]

    def scene(prix, absent=(), capital_ok=True):
        """prix : {jour: (haut, bas, clôture)}"""
        s = Faux(lambda t: 100)
        s.capital_ok, s.o = capital_ok, []
        s.t = h(J[0], "17:00")
        r = Robot(neuf(s.t), s, lambda: s.t)
        for j in J:
            fin = h(j, "16:00")
            for t in range(int(h(j, "15:50")), int(h(j, "16:30")), 30):
                if j == J[0] or any(a <= t < b for a, b in absent):
                    continue
                s.t = t
                s.L = [{"jour": k, "haut": prix[k][0], "bas": prix[k][1], "cloture": prix[k][2], "maj": min(t, fin) if k == j else None, "dividende": 0.0} for k in J if k <= j]
                s.per, s.cfd = {"jour": j, "debut": fin - 23400, "fin": fin}, prix[j][2] * 10
                r.tour()
                r.e = json.loads(json.dumps(r.e))
                assert all(x[1] for x in r.e["controles"]), r.e["controles"]
        return r.e["comptes"]["wallstreet"], r.e
    p = {J[0]: (110, 100, 105), J[1]: (110, 100, 105), J[2]: (106, 100, 100.5), J[3]: (104, 99, 103), J[4]: (108, 103, 107), J[5]: (108, 106, 107)}
    c, e = scene(p)
    f = c["fermes"][0]  # signal le 6 (5 % du bas), rien le 7 (103 < 106), sortie le 8 (107 > 104)
    assert f["jour"] == J[2] and f["jour_sortie"] == J[4] and f["mise"] == 250 and 90 <= f["retard_s"] <= 150, f
    proche(f["net_pct"], 100 * (1069.5 / 1005.5 - 1) - 0.04, 0.01)
    bas = dict(p); bas.update({J[3]: (100, 99, 99.5), J[4]: (99, 98, 98.5), J[5]: (98, 97, 97.5)})
    assert scene(bas)[0]["ouverts"]  # pas encore 5 séances : toujours en cours
    c, e = scene(p, absent=[(h(J[2], "15:00"), h(J[2], "17:00"))])
    assert not c["fermes"] and e["signaux"][-1]["statut"] == "manque"  # absent à la clôture : pas d'achat après coup
    f = scene(p, absent=[(h(J[4], "15:00"), h(J[4], "17:00"))])[0]["fermes"][0]
    assert f["reconstitue"] and f["jour_sortie"] == J[4]  # sortie manquée : clôture officielle du bon jour
    f = scene(p, capital_ok=False)[0]["fermes"][0]
    assert f["venue"] == "ETF" and f["frais_pct"] > 0


if __name__ == "__main__":
    essais()
