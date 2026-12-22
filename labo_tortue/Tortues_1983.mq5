//+------------------------------------------------------------------+
//| Tortues_1983.mq5 - la strategie de la video, regle pour regle     |
//| Regles originales des Tortues (Richard Dennis, 1983).             |
//|                                                                   |
//| A poser sur un graphique D1 (1 jour), compte DEMO.                |
//| Systeme 1 : cassure 20 jours, sortie 10 jours, filtre de la       |
//|             derniere cassure gagnante, entree de secours 55 jours |
//| Systeme 2 : cassure 55 jours, sortie 20 jours, sans filtre        |
//| Commun    : N = ATR 20 jours, 1 unite = 1 % du compte pour 1N,    |
//|             stop a 2N, ajout tous les 0,5N, 4 unites maximum.     |
//+------------------------------------------------------------------+
#property version   "1.00"

#include <Trade\Trade.mqh>

enum ENUM_SYSTEME
  {
   SYSTEME_1 = 1,   // Systeme 1 (20 jours / 10 jours)
   SYSTEME_2 = 2    // Systeme 2 (55 jours / 20 jours)
  };

input ENUM_SYSTEME InpSysteme       = SYSTEME_1; // Systeme utilise
input int          InpEntree1       = 20;        // Systeme 1 : cassure d'entree (jours)
input int          InpSortie1       = 10;        // Systeme 1 : cassure de sortie (jours)
input int          InpEntree2       = 55;        // Systeme 2 : cassure d'entree (jours)
input int          InpSortie2       = 20;        // Systeme 2 : cassure de sortie (jours)
input bool         InpFiltre        = true;      // Systeme 1 : ignorer si la cassure precedente etait gagnante
input bool         InpSecours       = true;      // Systeme 1 : entree de secours sur cassure 55 jours
input int          InpPeriodeN      = 20;        // Periode de N (volatilite, en jours)
input double       InpStopN         = 2.0;       // Stop en multiples de N
input double       InpPasN          = 0.5;       // Ajout d'une unite tous les x N
input int          InpUnitesMax     = 4;         // Nombre maximum d'unites
input double       InpRisque        = 1.0;       // % du compte perdu pour un mouvement de 1N (par unite)
input bool         InpLotMinimum    = false;     // Prendre le lot minimum si l'unite calculee est trop petite
input bool         InpAchats        = true;      // Autoriser les achats
input bool         InpVentes        = true;      // Autoriser les ventes
input long         InpMagic         = 19830001;  // Magic number

CTrade   trade;
int      hAtr = INVALID_HANDLE;
datetime jourCourant = 0;
bool     pret = false;

// niveaux du jour, calcules sur les bougies journalieres terminees
double   haut = 0, bas = 0, haut55 = 0, bas55 = 0, sortieAchat = 0, sortieVente = 0, nJour = 0;

// suivi de toutes les cassures 20 jours, prises ou non (filtre du Systeme 1)
int      vSens = 0;
double   vEntree = 0, vStop = 0;
bool     derniereGagnante = false;

//+------------------------------------------------------------------+
int JoursEntree() { return(InpSysteme == SYSTEME_1 ? InpEntree1 : InpEntree2); }
int JoursSortie() { return(InpSysteme == SYSTEME_1 ? InpSortie1 : InpSortie2); }

// memoire qui survit a un redemarrage du robot
string Cle(const string nom) { return("TORT_" + IntegerToString(InpMagic) + "_" + _Symbol + "_" + nom); }
double Lire(const string nom) { return(GlobalVariableCheck(Cle(nom)) ? GlobalVariableGet(Cle(nom)) : 0.0); }
void   Noter(const string nom, const double valeur) { GlobalVariableSet(Cle(nom), valeur); }

double PlusHaut(const int jours, const int debut)
  {
   int i = iHighest(_Symbol, PERIOD_D1, MODE_HIGH, jours, debut);
   return(i < 0 ? 0.0 : iHigh(_Symbol, PERIOD_D1, i));
  }

double PlusBas(const int jours, const int debut)
  {
   int i = iLowest(_Symbol, PERIOD_D1, MODE_LOW, jours, debut);
   return(i < 0 ? 0.0 : iLow(_Symbol, PERIOD_D1, i));
  }

double Atr(const int decalage)
  {
   double t[1];
   if(CopyBuffer(hAtr, 0, decalage, 1, t) != 1)
      return(0.0);
   return(t[0]);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpUnitesMax < 1 || InpStopN <= 0 || InpPasN <= 0 || InpRisque <= 0)
      return(INIT_PARAMETERS_INCORRECT);
   hAtr = iATR(_Symbol, PERIOD_D1, InpPeriodeN);
   if(hAtr == INVALID_HANDLE)
      return(INIT_FAILED);
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(50);
   jourCourant = 0;
   pret = false;
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int raison)
  {
   if(hAtr != INVALID_HANDLE)
      IndicatorRelease(hAtr);
   Comment("");
  }

//+------------------------------------------------------------------+
//| Filtre : rejoue une bougie terminee (numero i)                    |
//+------------------------------------------------------------------+
void SuivreCassures(const int i)
  {
   double n = Atr(i + 1);
   double h = PlusHaut(InpEntree1, i + 1), b = PlusBas(InpEntree1, i + 1);
   double sh = PlusHaut(InpSortie1, i + 1), sb = PlusBas(InpSortie1, i + 1);
   if(n <= 0 || h <= 0 || b <= 0 || sh <= 0 || sb <= 0)
      return;
   // chemin suppose : ouverture, bas, haut, cloture si le jour monte ; l'inverse s'il baisse
   double p[5];
   p[0] = iOpen(_Symbol, PERIOD_D1, i);
   p[1] = p[0];
   p[4] = iClose(_Symbol, PERIOD_D1, i);
   bool monte = (p[4] >= p[0]);
   p[2] = monte ? iLow(_Symbol, PERIOD_D1, i) : iHigh(_Symbol, PERIOD_D1, i);
   p[3] = monte ? iHigh(_Symbol, PERIOD_D1, i) : iLow(_Symbol, PERIOD_D1, i);
   for(int k = 0; k < 4; k++)
     {
      double a = p[k], z = p[k + 1];
      if(vSens != 0)
        {
         double s = (vSens > 0) ? MathMax(vStop, sb) : MathMin(vStop, sh);
         if((z - s) * vSens <= 0)
           {
            double prix = ((a - s) * vSens > 0) ? s : a;
            derniereGagnante = ((prix - vEntree) * vSens > 0);
            vSens = 0;
           }
        }
      if(vSens == 0)
        {
         if(z > h)
           {
            vSens = 1;
            vEntree = MathMax(a, h);
            vStop = vEntree - InpStopN * n;
           }
         else
            if(z < b)
              {
               vSens = -1;
               vEntree = MathMin(a, b);
               vStop = vEntree + InpStopN * n;
              }
        }
     }
  }

//+------------------------------------------------------------------+
//| Nouvelle journee : recalcule tous les niveaux                     |
//+------------------------------------------------------------------+
bool NouvelleJournee()
  {
   int besoin = (int)MathMax(MathMax(InpEntree2, JoursEntree()), InpPeriodeN) + 5;
   int barres = Bars(_Symbol, PERIOD_D1);
   if(barres < besoin || BarsCalculated(hAtr) < barres)
      return(false);

   if(!pret)
     {
      // au demarrage : rejoue l'historique pour connaitre la derniere cassure
      vSens = 0;
      derniereGagnante = false;
      int depart = (int)MathMin(1000, barres - besoin);
      for(int i = depart; i >= 1; i--)
         SuivreCassures(i);
     }
   else
     {
      // rejoue toutes les bougies terminees depuis le dernier passage
      int retard = iBarShift(_Symbol, PERIOD_D1, jourCourant);
      for(int i = (int)MathMax(retard, 1); i >= 1; i--)
         SuivreCassures(i);
     }

   nJour = Atr(1);
   haut = PlusHaut(JoursEntree(), 1);
   bas = PlusBas(JoursEntree(), 1);
   haut55 = PlusHaut(InpEntree2, 1);
   bas55 = PlusBas(InpEntree2, 1);
   sortieAchat = PlusBas(JoursSortie(), 1);
   sortieVente = PlusHaut(JoursSortie(), 1);
   pret = true;
   return(nJour > 0 && haut > 0 && bas > 0);
  }

//+------------------------------------------------------------------+
//| Position du robot sur ce marche : +1 achat, -1 vente, 0 rien      |
//+------------------------------------------------------------------+
int SensOuvert()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      return(PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1);
     }
   return(0);
  }

void ToutFermer()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      if(!trade.PositionClose(ticket))
         Print("Fermeture refusee : ", trade.ResultRetcodeDescription());
     }
  }

// remet le stop de toutes les unites au meme niveau
void PlacerStops(const double stop)
  {
   double s = NormalizeDouble(stop, _Digits);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      if(MathAbs(PositionGetDouble(POSITION_SL) - s) < _Point)
         continue;
      if(!trade.PositionModify(ticket, s, 0.0))
         Print("Stop refuse : ", trade.ResultRetcodeDescription());
     }
  }

//+------------------------------------------------------------------+
//| Taille d'une unite : un mouvement de 1N = InpRisque % du compte   |
//+------------------------------------------------------------------+
double TailleUnite(const double n)
  {
   double valeurTick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tailleTick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double pas = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double mini = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxi = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(valeurTick <= 0 || tailleTick <= 0 || pas <= 0 || n <= 0)
      return(0.0);
   double parLot = n / tailleTick * valeurTick;
   double lots = AccountInfoDouble(ACCOUNT_EQUITY) * InpRisque / 100.0 / parLot;
   lots = MathFloor(lots / pas + 1e-9) * pas;
   if(lots < mini)
     {
      if(!InpLotMinimum)
        {
         Comment("Compte trop petit : l'unite calculee est sous le lot minimum (", DoubleToString(mini, 2), ")");
         return(0.0);
        }
      lots = mini;
     }
   return(NormalizeDouble(MathMin(lots, maxi), 8));
  }

//+------------------------------------------------------------------+
//| Ouvre une unite et ramene le stop de toutes a 2N de cette entree  |
//+------------------------------------------------------------------+
bool Ouvrir(const int sens, const double n, const int dejaOuvertes)
  {
   double lots = (dejaOuvertes > 0) ? Lire("lots") : TailleUnite(n);
   if(lots <= 0)
      return(false);
   double prix = SymbolInfoDouble(_Symbol, sens > 0 ? SYMBOL_ASK : SYMBOL_BID);
   double stop = NormalizeDouble(prix - sens * InpStopN * n, _Digits);
   string note = "Tortue unite " + IntegerToString(dejaOuvertes + 1);
   bool ok = (sens > 0) ? trade.Buy(lots, _Symbol, prix, stop, 0.0, note)
                        : trade.Sell(lots, _Symbol, prix, stop, 0.0, note);
   if(!ok || (trade.ResultRetcode() != TRADE_RETCODE_DONE && trade.ResultRetcode() != TRADE_RETCODE_PLACED))
     {
      Print("Ordre refuse : ", trade.ResultRetcodeDescription());
      return(false);
     }
   double execute = trade.ResultPrice() > 0 ? trade.ResultPrice() : prix;
   Noter("unites", dejaOuvertes + 1);
   Noter("derniere", execute);
   Noter("n", n);
   Noter("lots", lots);
   PlacerStops(execute - sens * InpStopN * n);
   return(true);
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   datetime jour = iTime(_Symbol, PERIOD_D1, 0);
   if(jour == 0)
      return;
   if(jour != jourCourant)
     {
      if(!NouvelleJournee())
         return;
      jourCourant = jour;
     }

   static datetime dernierEssai = 0;      // apres un refus, on attend 60 s avant de reessayer
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0)
      return;
   int sens = SensOuvert();

   if(sens != 0)
     {
      // regle 3 : sortie sur le canal oppose, aucun objectif de gain
      if((sens > 0 && bid <= sortieAchat) || (sens < 0 && ask >= sortieVente))
        {
         ToutFermer();
         return;
        }
      // ajout d'une unite tous les 0,5N dans le bon sens
      int unites = (int)Lire("unites");
      double n0 = Lire("n"), derniere = Lire("derniere");
      if(unites < 1 || n0 <= 0 || derniere <= 0)
         return;                            // memoire perdue : on garde la position et son stop, sans ajout
      double prix = (sens > 0) ? ask : bid;
      if(unites < InpUnitesMax && (prix - derniere) * sens >= InpPasN * n0 && TimeCurrent() - dernierEssai >= 60)
         if(!Ouvrir(sens, n0, unites))
            dernierEssai = TimeCurrent();
      return;
     }

   // regle 1 : cassure, avec le filtre et l'entree de secours du Systeme 1
   bool ignorer = (InpSysteme == SYSTEME_1 && InpFiltre && derniereGagnante);
   if(ignorer && !InpSecours)
      return;
   double niveauHaut = ignorer ? haut55 : haut;
   double niveauBas = ignorer ? bas55 : bas;
   if(TimeCurrent() - dernierEssai < 60)
      return;
   if(InpAchats && ask > niveauHaut)
     {
      if(!Ouvrir(1, nJour, 0))
         dernierEssai = TimeCurrent();
     }
   else
      if(InpVentes && bid < niveauBas)
        {
         if(!Ouvrir(-1, nJour, 0))
            dernierEssai = TimeCurrent();
        }
  }
//+------------------------------------------------------------------+
