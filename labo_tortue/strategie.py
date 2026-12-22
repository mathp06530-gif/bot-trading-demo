"""Les Tortues (Richard Dennis, 1983), règle pour règle comme dans la vidéo de Leo Trading-Algo
(https://youtu.be/y22zAjWOOj0, prompt complet affiché à 7:54).

1. Entrée   : Système 1 = cassure du plus haut / plus bas 20 jours ; Système 2 = 55 jours. Bougies terminées.
2. Filtre S1: cassure ignorée si la précédente aurait été gagnante (prise ou non) ; secours sur la cassure 55 jours.
3. Taille   : N = ATR 20 jours (moyenne simple, comme MetaTrader 5) ; 1 unité = 1N vaut 1 % du compte.
4. Stop     : 2N du prix d'entrée.
5. Ajouts   : +1 unité tous les 0,5N en notre faveur, 4 maximum ; stop de tout à 2N de la dernière entrée.
6. Sortie   : canal opposé 10 jours (S1) ou 20 jours (S2). Aucun objectif de gain.

Une bougie d'un jour ne dit pas dans quel ordre les prix sont passés. On suppose le chemin
ouverture -> plus bas -> plus haut -> clôture si le jour finit en hausse, l'inverse sinon.
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Reglages:
    systeme: int = 1
    filtre: bool = True
    secours: bool = True
    periode_n: int = 20
    stop_n: float = 2.0
    pas_n: float = 0.5
    unites_max: int = 4
    risque: float = 0.01      # part du compte perdue pour un mouvement de 1N, par unité
    achats: bool = True
    ventes: bool = True
    entree: int = 0           # 0 = valeur de 1983 (20 ou 55 jours)
    sortie: int = 0           # 0 = valeur de 1983 (10 ou 20 jours)

    @property
    def j_entree(self):
        return self.entree or (20 if self.systeme == 1 else 55)

    @property
    def j_sortie(self):
        return self.sortie or (10 if self.systeme == 1 else 20)


@dataclass(frozen=True)
class Frais:
    aller_retour: float = 0.0     # part du montant échangé, entrée + sortie
    nuit_achat: float = 0.0       # coût par an, part du montant tenu
    nuit_vente: float = 0.0


def canal(h, b, n):
    """Plus haut / plus bas des n bougies AVANT la bougie en cours."""
    hh, bb = np.full(len(h), np.nan), np.full(len(h), np.nan)
    if len(h) > n:
        v = np.lib.stride_tricks.sliding_window_view
        hh[n:], bb[n:] = v(h, n)[:-1].max(1), v(b, n)[:-1].min(1)
    return hh, bb


def volatilite(h, b, c, n):
    """N de la veille : moyenne simple des n derniers « true range »."""
    tr = np.empty(len(h))
    tr[0] = h[0] - b[0]
    tr[1:] = np.maximum(h[1:], c[:-1]) - np.minimum(b[1:], c[:-1])
    r = np.full(len(h), np.nan)
    s = np.concatenate([[0], np.cumsum(tr)])
    r[n + 1:] = (s[n + 1:-1] - s[1:-n - 1]) / n
    return r


class Marche:
    """Un marché, avancé jour par jour. `jour(i, capital)` renvoie le gain ou la perte du jour, en argent."""

    def __init__(self, o, h, b, c, jours, reglages=Reglages(), frais=Frais(), chemins=None):
        """`chemins` (facultatif) : pour chaque jour, les vrais prix dans l'ordre (bougies 1 h)."""
        self.chemins = chemins
        self.o, self.h, self.b, self.c = (np.asarray(x, float) for x in (o, h, b, c))
        self.r, self.f = reglages, frais
        # nuits tenues jusqu'à la bougie suivante (le week-end compte 3 nuits)
        j = np.asarray(jours, "datetime64[D]").astype(int)
        self.nuits = np.append(np.diff(j), 1)
        self.n = volatilite(self.h, self.b, self.c, reglages.periode_n)
        self.eh, self.eb = canal(self.h, self.b, reglages.j_entree)
        self.sh, self.sb = canal(self.h, self.b, reglages.j_sortie)
        self.lh, self.lb = canal(self.h, self.b, 55)
        self.sens = 0
        self.unites = []          # [prix, taille]
        self.stop = self.n0 = 0.0
        self.virtuel = None       # (sens, entrée, stop) de la cassure suivie pour le filtre
        self.derniere_gagnante = False
        self.trades = []          # un trade = la position entière (1 à 4 unités)
        self.gain_trade = self.gain_jour = self.risque0 = 0.0

    def _chemin(self, i):
        o, h, b, c = self.o[i], self.h[i], self.b[i], self.c[i]
        if self.chemins is not None and self.chemins[i] is not None:
            return self.chemins[i]
        return (o, o, b, h, c) if c >= o else (o, o, h, b, c)

    # --- filtre du Système 1 : toutes les cassures 20 jours, prises ou non ---
    def _suivre_filtre(self, i, chemin):
        haut, bas = self.eh[i], self.eb[i]
        for a, z in zip(chemin, chemin[1:]):
            if self.virtuel:
                s, e, stop = self.virtuel
                sortie = max(stop, self.sb[i]) if s > 0 else min(stop, self.sh[i])
                if (z - sortie) * s <= 0:
                    prix = sortie if (a - sortie) * s > 0 else a
                    self.derniere_gagnante = (prix - e) * s > 0
                    self.virtuel = None
            if not self.virtuel:
                if z > haut:
                    e = max(a, haut)
                    self.virtuel = (1, e, e - self.r.stop_n * self.n[i])
                elif z < bas:
                    e = min(a, bas)
                    self.virtuel = (-1, e, e + self.r.stop_n * self.n[i])

    def _ouvrir(self, i, sens, prix, capital):
        if not self.unites:
            self.sens, self.n0, self.gain_trade, self.i0 = sens, self.n[i], 0.0, i
            self.taille = capital * self.r.risque / self.n0
            self.risque0 = capital * self.r.risque * self.r.stop_n
        self.unites.append([prix, self.taille])
        self._encaisser(-self.taille * prix * self.f.aller_retour / 2)
        self.stop = prix - sens * self.r.stop_n * self.n0
        self.repere[id(self.unites[-1])] = prix

    def _encaisser(self, x):
        self.gain_jour += x
        self.gain_trade += x

    def _fermer(self, i, prix, motif):
        for u in self.unites:
            self._encaisser((prix - self.repere[id(u)]) * u[1] * self.sens
                            - u[1] * prix * self.f.aller_retour / 2)
        self.trades.append(dict(i0=self.i0, i1=i, sens=self.sens, unites=len(self.unites), motif=motif,
                                entree=self.unites[0][0], sortie=prix, gain=self.gain_trade,
                                r=self.gain_trade / self.risque0))
        self.unites, self.sens = [], 0

    def jour(self, i, capital, place=lambda sens: True):
        """`place(sens)` dit si le portefeuille accepte encore une unité dans ce sens."""
        self.gain_jour = 0.0
        if not self.n[i] > 0 or np.isnan(self.eh[i]) or np.isnan(self.lh[i]):
            return 0.0
        r = self.r
        c, chemin = self.c[i], self._chemin(i)
        self.repere = {id(u): self.c[i - 1] for u in self.unites}
        ignorer = r.systeme == 1 and r.filtre and self.derniere_gagnante
        # niveaux d'entrée du jour : cassure normale, ou secours 55 jours si le filtre bloque
        if ignorer:
            haut, bas = (self.lh[i], self.lb[i]) if r.secours else (np.inf, -np.inf)
        else:
            haut, bas = self.eh[i], self.eb[i]
        for a, z in zip(chemin, chemin[1:]):
            while True:       # plusieurs événements possibles sur le même segment
                if self.sens:
                    s = self.sens
                    canal_ = self.sb[i] if s > 0 else self.sh[i]
                    sortie = max(self.stop, canal_) if s > 0 else min(self.stop, canal_)
                    if (z - sortie) * s <= 0:
                        prix = sortie if (a - sortie) * s > 0 else a
                        self._fermer(i, prix, "stop" if sortie == self.stop else "canal")
                        a = prix
                        continue
                    ajout = self.unites[-1][0] + s * r.pas_n * self.n0
                    if len(self.unites) < r.unites_max and (z - ajout) * s >= 0 and place(s):
                        prix = ajout if (ajout - a) * s > 0 else a
                        self._ouvrir(i, s, prix, capital)
                        a = prix
                        continue
                elif r.achats and z > haut and z >= a and place(1):
                    prix = max(a, haut)
                    self._ouvrir(i, 1, prix, capital)
                    a = prix
                    continue
                elif r.ventes and z < bas and z <= a and place(-1):
                    prix = min(a, bas)
                    self._ouvrir(i, -1, prix, capital)
                    a = prix
                    continue
                break
        for u in self.unites:
            self._encaisser((c - self.repere[id(u)]) * u[1] * self.sens)
            taux = self.f.nuit_achat if self.sens > 0 else self.f.nuit_vente
            self._encaisser(-u[1] * c * taux * self.nuits[i] / 365)
        if r.systeme == 1 and r.filtre:
            self._suivre_filtre(i, chemin)
        return self.gain_jour


def seul(df, reglages=Reglages(), frais=Frais(), capital=100_000.0, debut=None):
    """Un marché seul, un compte. Renvoie (courbe du compte, trades)."""
    m = Marche(df.open, df.high, df.low, df.close, df.index.values, reglages, frais)
    d = 0 if debut is None else int(np.searchsorted(df.index.values, np.datetime64(debut)))
    courbe = np.full(len(df), capital)
    for i in range(len(df)):
        if i < d:             # avant le début on suit seulement le filtre, sans trader
            if reglages.systeme == 1 and reglages.filtre and m.n[i] > 0 and not np.isnan(m.lh[i]):
                m._suivre_filtre(i, m._chemin(i))
            continue
        capital += m.jour(i, max(capital, 0.0))
        courbe[i] = capital
    return courbe[d:], m.trades
