"""Suivi des trois pistes en ARGENT FICTIF. Aucun ordre n'est envoyé, nulle part.

Principes contre les résultats faussés :
- entrées et sorties au vrai carnet d'ordres (ou au vrai prix acheteur/vendeur de Capital.com), jamais au prix « idéal » ;
- un signal vu trop tard n'est PAS pris après coup : il est noté « manqué », avec la raison ;
- si le robot était en panne à l'heure d'une sortie ou d'un stop, la sortie est recalculée sur les bougies 1 min et signalée ;
- commissions, écart acheteur/vendeur, financement et nuits comptés ;
- chaque trade crypto est recalculé le lendemain sur le fichier officiel de Binance (suivi/controle.py).
"""
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import regles as R
from . import sources
from .sources import Indisponible

NY = ZoneInfo("America/New_York")


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def neuf(t):
    return {"version": 1, "depart": t, "battement": t, "secondes_panne": 0, "pannes": [], "vus": {}, "attente": {}, "a_prendre": [],
            "comptes": {p: {"capital": R.CAPITAL, "ouverts": [], "fermes": []} for p in R.PISTES},
            "signaux": [], "journal": [], "sources": {}, "ws": {"fait": {}, "dernier": {}}, "courbe": {p: [[int(t), R.CAPITAL]] for p in R.PISTES}}


def remplir(cote, montant):
    """Prix moyen obtenu en consommant le carnet pour `montant` ; refuse d'inventer un prix si le carnet est trop mince."""
    reste, qte = montant, 0.0
    for prix, q in cote:
        pris = min(reste, prix * q)
        qte += pris / prix
        reste -= pris
        if reste <= 1e-9:
            return montant / qte
    raise Indisponible("carnet trop mince pour cette taille")


class Robot:
    def __init__(self, etat, src=sources, horloge=time.time):
        self.e, self.src, self.h = etat, src, horloge
        self.api_ko = 0

    # ------------------------------------------------------------ outils
    def noter(self, texte):
        self.e["journal"].insert(0, [int(self.h()), texte])
        del self.e["journal"][300:]
        self.urgent = True

    def source(self, nom, f):
        """Appelle une source et retient son état de santé, affiché sur la page."""
        s = self.e["sources"].setdefault(nom, {"ok": 0, "ko": 0, "erreur": ""})
        try:
            r = f()
            s["ok"] = int(self.h())
            return r
        except (Indisponible, KeyError, IndexError, TypeError, ValueError, OSError) as err:
            s["ko"], s["erreur"] = int(self.h()), (str(err) if isinstance(err, Indisponible) else type(err).__name__)[:120]
            raise Indisponible(f"{nom} : {s['erreur']}") from err

    def libre(self, piste):
        c = self.e["comptes"][piste]
        return c["capital"] - sum(p["mise"] for p in c["ouverts"])

    def valeur(self, piste):
        """Valeur du compte : capital encaissé + positions en cours, frais déjà déduits."""
        c = self.e["comptes"][piste]
        return round(c["capital"] + sum(p["mise"] * p["latent_pct"] / 100 for p in c["ouverts"]), 2)

    def signal(self, **k):
        self.e["signaux"].insert(0, k)
        self.urgent = True
        return k

    def fin_signal(self, id_, statut, raison=""):
        s = next(x for x in self.e["signaux"] if x["id"] == id_)
        s["statut"], s["raison"] = statut, raison
        self.urgent = True

    # ------------------------------------------------------------ ouvertures (Corée, Coinbase)
    def ouvertures(self):
        e = self.e
        for piste in ("coree", "coinbase"):
            for pf in R.PISTES[piste]["plateformes"]:
                try:
                    liste = self.source(pf, lambda: self.src.marches(pf))
                except Indisponible:
                    continue
                if pf not in e["vus"]:  # tout premier tour : on retient l'existant, sans rien trader
                    try:
                        muets = self.source(pf, lambda: self.src.sans_echange(pf, liste))
                    except Indisponible:
                        continue
                    e["vus"][pf] = sorted(liste)
                    e["attente"].update({f"{pf}:{x}": {"piste": piste, "pf": pf, "tok": x, "vu": self.h()} for x in muets})
                    continue
                for tok in sorted(liste - set(e["vus"][pf])):
                    e["vus"][pf].append(tok)
                    e["attente"][f"{pf}:{tok}"] = {"piste": piste, "pf": pf, "tok": tok, "vu": self.h()}
                    self.noter(f"{tok} vient d'apparaître sur {pf} : j'attends le premier échange.")
        for cle, a in list(e["attente"].items()):
            if self.h() - a["vu"] > 2 * 86400 and self.h() - a.get("lu", 0) < 60:
                continue
            a["lu"] = self.h()
            try:
                t0 = self.source(a["pf"], lambda: self.src.premiere_minute(a["pf"], a["tok"]))
            except Indisponible:
                continue
            if t0 is not None:
                del e["attente"][cle]
                self.ouverture(a["piste"], a["pf"], a["tok"], t0)

    def ouverture(self, piste, pf, tok, t0):
        g, e = R.PISTES[piste], self.e
        id_ = f"{pf}:{tok}:{int(t0)}"
        if t0 < e["depart"] or any(s["id"] == id_ for s in e["signaux"]):
            return
        doublon = any(s["piste"] == piste and s["tok"] == tok and t0 - s["t0"] < g["doublon_s"] for s in e["signaux"])
        self.signal(id=id_, piste=piste, pf=pf, tok=tok, t0=int(t0), statut="attente", raison="", binance=None)
        if doublon:
            return self.fin_signal(id_, "hors", "déjà ouverte en Corée il y a moins de 48 h : une seule vente par crypto")
        e["a_prendre"].append({"id": id_, "piste": piste, "pf": pf, "tok": tok, "t0": t0, "cible": t0 + g["entree_s"]})
        self.noter(f"{tok} s'échange sur {pf} : trade fictif prévu à la {g['entree_s'] // 60}e minute.")

    def preparer(self, a):
        b = self.source("Liste Binance", lambda: self.src.symbole_binance(a["tok"]))
        k = self.source("Contrats", lambda: self.src.contrat(a["tok"], a["t0"])) if b else None
        a.update(binance=b, contrat=k)

    def prochaine(self):
        """Heure exacte de la prochaine entrée ou sortie prévue, ou None."""
        t = self.h()
        h = [a["cible"] for a in self.e["a_prendre"]] + [p["fin"] for c in self.e["comptes"].values() for p in c["ouverts"] if p["fin"]]
        return min((x for x in h if x > t), default=None)

    def entrees(self):
        for a in list(self.e["a_prendre"]):
            if self.h() < a["cible"]:
                if a["cible"] - self.h() <= R.PREPARE_S and "contrat" not in a:
                    try:  # recherches lentes faites d'avance : à la seconde dite, il ne reste que le prix à lire
                        self.preparer(a)
                    except Indisponible:
                        pass
                continue
            g, c = R.PISTES[a["piste"]], self.e["comptes"][a["piste"]]
            s = next(x for x in self.e["signaux"] if x["id"] == a["id"])
            retard = self.h() - a["cible"]
            try:
                if "contrat" not in a:
                    self.preparer(a)
                s["binance"], k = a["binance"], a["contrat"]
                if s["binance"] is None:
                    raise Refus("pas de contrat Binance : hors de la règle testée")
                if k is None:
                    raise Refus("aucun contrat coté depuis plus de 4 h sur Bitget, Gate ou OKX")
                if retard > g["retard_max_s"]:
                    raise Manque(f"vu {retard / 60:.0f} min trop tard" + (f" ({a['erreur']})" if a.get("erreur") else ""))
                if len(c["ouverts"]) >= g["max"]:
                    raise Manque(f"déjà {g['max']} positions ouvertes sur ce compte")
                ach, ven = self.source(k["venue"], lambda: self.src.carnet(k))
                milieu = (ach[0][0] + ven[0][0]) / 2
                ref = self.source(a["pf"], lambda: self.src.prix_plateforme(a["pf"], a["tok"])) * k["mult"]
                if not 0.5 < milieu / ref < 2:
                    raise Refus(f"le contrat {k['sym']} n'a pas le même prix que sur {a['pf']} : ce n'est pas la même crypto")
                mise = round(min(g["part"] * c["capital"], self.libre(a["piste"])), 2)
                if mise < 1:
                    raise Manque("plus d'argent libre sur ce compte")
                prix = remplir(ven if g["sens"] > 0 else ach, mise)
            except Refus as r:
                self.fin_signal(a["id"], "hors", str(r))
                self.noter(f"{a['tok']} ({a['pf']}) non pris : {r}.")
            except Manque as r:
                self.fin_signal(a["id"], "manque", str(r))
                self.noter(f"{a['tok']} ({a['pf']}) MANQUÉ : {r}. Il n'entre pas dans les résultats.")
            except Indisponible as r:
                a["erreur"] = str(r)[:100]
                if retard <= g["retard_max_s"]:
                    continue  # on réessaie au tour suivant, tant que le retard reste acceptable
                self.fin_signal(a["id"], "manque", str(r)[:100])
                self.noter(f"{a['tok']} ({a['pf']}) MANQUÉ : {r}. Il n'entre pas dans les résultats.")
            else:
                t = self.h()
                p = {"id": a["id"], "tok": a["tok"], "pf": a["pf"], "t0": int(a["t0"]), "contrat": k, "sens": g["sens"], "mise": mise,
                     "entree": t, "prix_entree": prix, "milieu": milieu, "retard_s": round(t - a["cible"], 1), "fin": a["t0"] + g["entree_s"] + g["duree_s"],
                     "stop": prix * (1 - g["sens"] * g["stop"]) if g["stop"] else None, "verifie": t, "latent_pct": 0.0, "prix": prix}
                c["ouverts"].append(p)
                self.fin_signal(a["id"], "pris")
                self.noter(f"{'ACHAT' if g['sens'] > 0 else 'VENTE'} fictif de {a['tok']} ({k['venue']}) à {prix:.6g} $, {mise:.2f} € engagés.")
            self.e["a_prendre"].remove(a)

    def net_crypto(self, p, prix, fin):
        """(net, frais, financement) en fraction de la mise."""
        q = prix / p["prix_entree"]
        frais = R.COMMISSION * (1 + q)
        f = self.source(p["contrat"]["venue"], lambda: self.src.financement(p["contrat"], p["entree"], fin))
        return p["sens"] * (q - 1) - frais - p["sens"] * f, frais, -p["sens"] * f

    def positions_crypto(self):
        for piste in ("coree", "coinbase"):
            for p in list(self.e["comptes"][piste]["ouverts"]):
                try:
                    self.suivre(piste, p)
                    p.pop("alerte", None)
                except Indisponible as err:
                    p["alerte"] = str(err)[:120]

    def suivre(self, piste, p):
        c, v, t = p["contrat"], p["contrat"]["venue"], self.h()
        cote = 0 if p["sens"] > 0 else 1  # un achat se revend aux acheteurs ; une vente se rachète aux vendeurs
        if p["stop"]:
            # bougies depuis la dernière vérification, sans la minute d'entrée (son plus haut peut dater d'avant l'entrée)
            debut = max(p["verifie"] // 60 * 60, p["entree"] // 60 * 60 + 60)
            for b in self.source(v, lambda: self.src.bougies(c, debut, min(t, p["fin"]))) if debut < min(t, p["fin"]) else []:
                if b[0] < min(t, p["fin"]) and (b[2] >= p["stop"] if p["sens"] < 0 else b[3] <= p["stop"]):
                    # prix du stop, ou de la bougie si elle ouvre déjà au-delà ; même calcul que le robot soit là ou absent
                    pire = max(p["stop"], b[1]) if p["sens"] < 0 else min(p["stop"], b[1])
                    prix = pire * (1 - p["sens"] * R.GLISSE_STOP)
                    return self.fermer(piste, p, prix, min(max(b[0] + 60, p["entree"] + 1), t), "stop", t - b[0] >= 150)
        if t >= p["fin"] + 120:  # le robot était absent à l'heure de sortie
            b = self.source(v, lambda: self.src.bougies(c, p["fin"], p["fin"] + 600))
            b = [x for x in b if x[0] >= p["fin"] // 60 * 60]
            if not b:
                raise Indisponible(f"{v} : pas de bougie à l'heure de sortie")
            return self.fermer(piste, p, b[0][1] * (1 - p["sens"] * 0.001), p["fin"], "durée", True)
        carnet = self.source(v, lambda: self.src.carnet(c))
        prix = remplir(carnet[cote], p["mise"] * carnet[cote][0][0] / p["prix_entree"])
        if t >= p["fin"]:
            return self.fermer(piste, p, prix, t, "durée", False)
        p["verifie"], p["prix"] = t, prix
        if t - p.get("lu_fin", 0) > 600:
            p["fin_pct"] = self.net_crypto(p, prix, t)[2]
            p["lu_fin"] = t
        q = prix / p["prix_entree"]
        p["latent_pct"] = round(100 * (p["sens"] * (q - 1) - R.COMMISSION * (1 + q) + p.get("fin_pct", 0)), 3)

    def fermer(self, piste, p, prix, quand, motif, reconstitue):
        net, frais, fin = self.net_crypto(p, prix, quand)
        self.solder(piste, p, prix, quand, motif, reconstitue, net, frais, fin)

    def solder(self, piste, p, prix, quand, motif, reconstitue, net, frais, fin):
        c = self.e["comptes"][piste]
        f = {k: p.get(k) for k in ("id", "tok", "pf", "t0", "sens", "mise", "entree", "prix_entree", "retard_s", "milieu", "etf", "epic", "etf_entree", "jour")}
        euros = round(p["mise"] * net, 2)
        f.update(venue=p.get("contrat", {}).get("venue") or p.get("source"), sortie=quand, prix_sortie=prix, motif=motif, reconstitue=bool(reconstitue),
                 net_pct=round(100 * net, 3), frais_pct=round(100 * frais, 3), financement_pct=round(100 * fin, 3), euros=euros, controle=None)
        c["ouverts"].remove(p)
        c["fermes"].insert(0, f)
        c["capital"] = round(R.CAPITAL + sum(x["euros"] for x in c["fermes"]), 2)
        self.e["courbe"][piste].append([int(self.h()), self.valeur(piste)])
        chiffres = f"{100 * net:+.2f} % soit {euros:+.2f} €".replace(".", ",")
        self.noter(f"{R.PISTES[piste]['nom']} : {p['tok']} fermé ({motif}), {chiffres}."
                   + (" Prix recalculé sur les bougies car le robot était absent." if reconstitue else ""))

    # ------------------------------------------------------------ Wall Street
    def wallstreet(self):
        g, e, c = R.PISTES["wallstreet"], self.e, self.e["comptes"]["wallstreet"]
        for etf, (epic, nom) in g["marches"].items():
            suivi = e["ws"]["dernier"].setdefault(etf, {})
            t = self.h()
            proche = suivi.get("fin") and -60 < t - suivi["fin"] < 3600 and e["ws"]["fait"].get(etf) != suivi.get("jour_fin")
            if t - suivi.get("lu", 0) < (20 if proche else 300):
                continue
            suivi["lu"] = t
            try:
                L, p = self.source("Yahoo", lambda: self.src.seances(etf))
            except Indisponible:
                continue
            fin = p["fin"]
            if p["jour"] in R.DEMI_SEANCES:
                fin = min(fin, datetime.fromisoformat(p["jour"] + "T13:00").replace(tzinfo=NY).timestamp())
            x = L[-1]
            suivi.update(jour=x["jour"], cloture=x["cloture"], haut=x["haut"], bas=x["bas"], fin=fin, jour_fin=p["jour"],
                         position=round((x["cloture"] - x["bas"]) / (x["haut"] - x["bas"]), 3) if x["haut"] > x["bas"] else None)
            # une séance n'est jugée qu'une fois terminée : clôture officielle reçue et délai de sécurité passé
            finies = [s for s in L if s["jour"] < p["jour"] or (s["jour"] == p["jour"] and t >= fin + g["attente_s"] and (s["maj"] or 0) >= fin - 5)]
            if not finies:
                continue
            if etf not in e["ws"]["fait"]:
                e["ws"]["fait"][etf] = finies[-1]["jour"]  # premier tour : on part de la prochaine clôture
                continue
            for i, s in enumerate(finies):
                if s["jour"] <= e["ws"]["fait"][etf] or i == 0:
                    continue
                direct = s["jour"] == p["jour"] and t - fin <= g["retard_max_s"]
                if self.cloture(etf, epic, nom, finies, i, direct, fin if s["jour"] == p["jour"] else None):
                    e["ws"]["fait"][etf] = s["jour"]
                    self.urgent = True
                else:
                    break
            pos = next((o for o in c["ouverts"] if o["etf"] == etf), None)
            if pos:
                pos["prix"] = pos["prix_entree"] * x["cloture"] / pos["etf_entree"]
                nuits = (datetime.fromtimestamp(t, NY).date() - datetime.fromisoformat(pos["jour"]).date()).days
                pos["latent_pct"] = round(100 * (x["cloture"] / pos["etf_entree"] - 1 - pos["ecart"] - pos["nuit"] * nuits), 3)

    def cotation(self, epic):
        """(acheteur, vendeur, coût d'une nuit) chez Capital.com, lecture seule."""
        def lire():
            api = self.src.capital()
            if api is None:
                raise Indisponible("clés absentes")
            try:
                m = api.marche(epic)
            finally:
                api.deconnexion()
            x = m["snapshot"]
            if x["marketStatus"] != "TRADEABLE" or not 0 < x["bid"] < x["offer"]:
                raise Indisponible(f"{epic} fermé")
            n = -float((m["instrument"].get("overnightFee") or {}).get("longRate") or 0) / 100
            return float(x["bid"]), float(x["offer"]), n if 0.00005 < n < 0.001 else R.NUIT
        try:
            return self.source("Capital.com", lire)
        except Indisponible:
            raise
        except Exception as err:
            self.e["sources"]["Capital.com"].update(ko=int(self.h()), erreur=type(err).__name__)
            raise Indisponible(f"Capital.com : {type(err).__name__}") from err

    def cloture(self, etf, epic, nom, L, i, direct, fin):
        """Juge une séance terminée. Rend False s'il faut réessayer dans quelques secondes."""
        g, c, s, veille = R.PISTES["wallstreet"], self.e["comptes"]["wallstreet"], L[i], L[i - 1]
        t = self.h()
        pos = next((o for o in c["ouverts"] if o["etf"] == etf), None)
        haut = veille["haut"] * (1 - s["dividende"] / veille["cloture"])  # le dividende du jour fait baisser le cours sans perte réelle
        sortir = False
        if pos:
            seances = sum(pos["jour"] < x["jour"] <= s["jour"] for x in L)
            sortir = s["cloture"] > haut or seances >= g["seances"]
        place = (s["cloture"] - s["bas"]) / (s["haut"] - s["bas"]) if s["haut"] > s["bas"] else 1
        entrer = place < g["seuil"] and (pos is None or sortir)
        q = None
        if direct and (sortir or entrer):
            try:
                q = self.cotation(epic)
            except Indisponible:
                if t - fin < g["retard_max_s"] - 60:
                    return False
        if sortir:
            nuits = (datetime.fromisoformat(s["jour"]) - datetime.fromisoformat(pos["jour"])).days
            ref = pos["prix_entree"] * s["cloture"] / pos["etf_entree"]
            prix = q[0] if q and pos["source"] == "Capital.com" else ref * (1 - R.FRAIS_ETF)
            taux = q[2] if q else pos["nuit"]
            net = prix / pos["prix_entree"] - 1 - taux * nuits
            milieu = (q[0] + q[1]) / 2 if q and pos["source"] == "Capital.com" else ref
            ecart = pos["ecart_entree"] + (milieu - prix) / milieu
            self.solder("wallstreet", pos, prix, t if direct else datetime.fromisoformat(s["jour"] + "T16:00").replace(tzinfo=NY).timestamp(),
                        "au-dessus du plus haut de la veille" if s["cloture"] > haut else "5 séances", not direct or prix != (q[0] if q else None), net, ecart, -taux * nuits)
            c["fermes"][0].update(jour_sortie=s["jour"], etf_sortie=s["cloture"])
        if place < g["seuil"]:
            id_ = f"{etf}:{s['jour']}"
            k = dict(id=id_, piste="wallstreet", pf="Wall Street", tok=nom, t0=int(fin or datetime.fromisoformat(s["jour"] + "T16:00").replace(tzinfo=NY).timestamp()),
                     position=round(place, 3), etf=etf, cloture=s["cloture"])
            if not entrer:
                self.signal(**k, statut="hors", raison="déjà acheté sur cet indice")
            elif not direct:
                self.signal(**k, statut="manque", raison="robot absent à la clôture")
                self.noter(f"{nom} : signal d'achat MANQUÉ le {s['jour']}. Il n'entre pas dans les résultats.")
            else:
                source, prix = ("Capital.com", q[1]) if q else ("ETF", s["cloture"] * (1 + R.FRAIS_ETF))
                milieu = (q[0] + q[1]) / 2 if q else s["cloture"]
                mise = round(min(g["part"] * c["capital"], self.libre("wallstreet")), 2)
                e1 = (prix - milieu) / milieu
                c["ouverts"].append({"id": id_, "tok": nom, "pf": "Wall Street", "t0": k["t0"], "etf": etf, "epic": epic, "sens": 1, "mise": mise, "entree": t,
                                     "prix_entree": prix, "milieu": milieu, "retard_s": round(t - fin, 1), "etf_entree": s["cloture"], "jour": s["jour"], "source": source,
                                     "nuit": q[2] if q else R.NUIT, "ecart_entree": e1, "ecart": 2 * e1, "fin": None, "stop": None, "prix": prix,
                                     "latent_pct": round(-200 * e1, 3)})
                self.signal(**k, statut="pris", raison="")
                self.noter(f"ACHAT fictif {nom} ({source}) à {prix:.2f}, {mise:.2f} € engagés : clôture à {100 * place:.0f} % de la hauteur du jour.")
        return True

    # ------------------------------------------------------------ un tour
    def controles(self):
        """Vérifications des comptes à chaque tour. Une ligne fausse s'affiche en rouge sur la page."""
        e, t, r = self.e, self.h(), []
        for piste, c in e["comptes"].items():
            g = R.PISTES[piste]
            r.append([f"{g['nom']} : capital = 1 000 € + somme des trades", abs(c["capital"] - R.CAPITAL - sum(x["euros"] for x in c["fermes"])) < 0.01])
            r.append([f"{g['nom']} : jamais plus d'argent engagé que disponible", sum(p["mise"] for p in c["ouverts"]) <= c["capital"] + 0.02 and len(c["ouverts"]) <= g["max"]])
        ids = [x["id"] for c in e["comptes"].values() for x in c["ouverts"] + c["fermes"]]
        pris = [s["id"] for s in e["signaux"] if s["statut"] == "pris"]
        r.append(["Aucun trade compté deux fois", len(ids) == len(set(ids))])
        r.append(["Chaque trade correspond à un signal", set(ids) == set(pris)])
        r.append(["Frais comptés sur chaque trade", all(x["frais_pct"] > 0 for c in e["comptes"].values() for x in c["fermes"])])
        r.append(["Aucune position en retard de sortie", not any(p["fin"] and t > p["fin"] + 900 for c in e["comptes"].values() for p in c["ouverts"])])
        e["controles"] = r

    def tour(self):
        self.urgent = False
        e, t = self.e, self.h()
        trou = t - e["battement"]
        if trou > 180:
            e["pannes"].insert(0, [int(e["battement"]), int(t)])
            del e["pannes"][200:]
            e["secondes_panne"] += int(trou)
            self.noter(f"Robot absent pendant {trou / 60:.0f} min. Je vérifie ce qui s'est passé entre-temps.")
        self.entrees()  # d'abord ce qui est à l'heure près, ensuite la surveillance
        self.positions_crypto()
        self.ouvertures()
        self.entrees()
        self.wallstreet()
        for piste in e["comptes"]:
            L = e["courbe"][piste]
            if self.h() - L[-1][0] >= 3600:
                L.append([int(self.h()), self.valeur(piste)])
        self.controles()
        e["regles"] = {k: {"nom": g["nom"], "regle": g["regle"], "test": g["test"], "part": g["part"], "max": g["max"]} for k, g in R.PISTES.items()}
        e["battement"] = self.h()
        return self.urgent


class Refus(Exception):
    """L'ouverture ne correspond pas à la règle testée."""


class Manque(Exception):
    """L'ouverture correspondait à la règle, mais le robot n'a pas pu entrer à temps."""
