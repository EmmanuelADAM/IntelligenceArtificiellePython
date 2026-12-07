"""Module fourni pour le TP « Recharge d'une flotte de véhicules électriques » (OR-Tools CP-SAT).

Ce module contient tout ce que les étudiants n'ont PAS à écrire :
  - les données : graphe de la ville, véhicules, stations des instances A et B ;
  - la classe Instance : une instance du problème et ses tables précalculées (dist, duree, horizon) ;
  - la classe ModeleCharge : le conteneur du modèle CP-SAT et de ses variables ;
  - la résolution (optimiser, resoudre) et la vérification des résultats (verifier) ;
  - les affichages : tableau texte, diagramme de Gantt, carte du graphe ;
  - un générateur d'instances aléatoires (bonus).

Utilisation dans les carnets :   from flotte import *

Conventions de numérotation :
  - les véhicules sont numérotés 0, 1, 2... dans l'ordre de la liste des véhicules ;
  - les stations sont numérotées 0, 1, 2... dans l'ordre de la liste des stations ;
  - un numéro de station N'EST PAS un numéro de noeud : chaque station est placée sur un noeud du graphe.
"""
import math
import random
from ortools.sat.python import cp_model

# Noms des trois critères d'optimisation (utilisés comme clés dans tout le module)
TEMPS = "TEMPS"      # minimiser la date de fin de la dernière charge (makespan)
COUT = "COUT"        # minimiser la distance totale parcourue par la flotte
EQUITE = "EQUITE"    # minimiser l'écart entre la première et la dernière fin de charge

# Libellé affiché pour chaque critère
LIBELLES = {TEMPS: "minimiser la fin de la derniere charge (makespan)",
            COUT: "minimiser la distance totale parcourue",
            EQUITE: "minimiser l'ecart entre premiere et derniere fin de charge"}


# ----------------------------------------------------------------------------------
#  Données
# ----------------------------------------------------------------------------------
# Valeur utilisée comme « distance infinie » (pas d'arête directe) avant le calcul
# des plus courts chemins.
INFINI = 999_999

# Nombre de noeuds du graphe de la ville (noeuds numérotés de 0 à 7).
NB_NOEUDS = 8

# Arêtes du graphe non orienté : (noeud u, noeud v, distance en km).
ARETES = [(0, 1, 5), (0, 2, 8), (1, 3, 7), (1, 4, 4), (2, 4, 6), (2, 5, 9),
          (3, 6, 5), (4, 6, 3), (4, 7, 8), (5, 7, 4), (6, 7, 6)]

# Véhicules : (noeud de départ, charge restante en kWh, capacité de la batterie en kWh).
# Exemple : (0, 20, 60) = véhicule placé au noeud 0, avec 20 kWh sur 60 ; il lui manque 40 kWh.
VEHICULES = [(0, 20, 60), (1, 10, 75), (3, 30, 50), (4, 15, 80), (7, 25, 65)]

# Stations : (noeud où se trouve la station, nombre de bornes, puissance d'une borne en kW).
# Exemple : (5, 2, 150) = station au noeud 5, avec 2 bornes de 150 kW.
STATIONS_A = [(2, 2, 50), (5, 2, 150), (6, 2, 22)]     # instance A : 6 bornes pour 5 véhicules
STATIONS_B = [(2, 2, 50), (5, 1, 150)]                 # instance B : 3 bornes pour 5 véhicules


def plus_courts_chemins(nb_noeuds, aretes):
    """Calcule la distance minimale entre tous les couples de noeuds (algorithme de Floyd-Warshall,
    en O(n^3) : acceptable pour de petits graphes).
    - param nb_noeuds : nombre de noeuds du graphe (numérotés de 0 à nb_noeuds - 1).
    - param aretes : liste de triplets (u, v, km) ; le graphe est non orienté.
    - return : matrice d (liste de listes) telle que d[i][j] = distance minimale en km entre
      les noeuds i et j (INFINI si j n'est pas accessible depuis i)."""
    # au départ : 0 sur la diagonale, la longueur de l'arête si elle existe, INFINI sinon
    d = [[0 if i == j else INFINI for j in range(nb_noeuds)] for i in range(nb_noeuds)]
    for u, v, km in aretes:
        d[u][v] = d[v][u] = km
    # on autorise successivement chaque noeud k comme intermédiaire possible
    for k in range(nb_noeuds):
        for i in range(nb_noeuds):
            for j in range(nb_noeuds):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    return d


class Instance:
    """Une instance du problème (graphe, stations, véhicules) et ses tables précalculées.

    Attributs (tous constants : ils ne changent pas pendant la résolution) :
    - nom : nom de l'instance, pour l'affichage ;
    - nb_noeuds, aretes : le graphe de la ville ;
    - stations : liste de (noeud, nombre de bornes, puissance en kW) ; stations[s] = station numéro s ;
    - vehicules : liste de (noeud, charge restante en kWh, capacité en kWh) ; vehicules[v] = véhicule v ;
    - dist[v][s] : distance en km du véhicule v jusqu'à la station s par le plus court chemin,
      égale au temps de trajet en minutes (vitesse de 60 km/h) ;
    - duree[v][s] : durée en minutes de la charge complète du véhicule v S'IL charge à la station s
      = ceil(60 * (capacité - charge restante) / puissance de la station) ;
    - horizon : borne supérieure de toutes les dates (début et fin de charge) utilisées dans le modèle
      = plus long trajet + somme, sur les véhicules, de leur plus longue durée de charge ;
    - nb_bornes : nombre total de bornes, toutes stations confondues.
    """

    def __init__(self, nom, nb_noeuds, aretes, stations, vehicules):
        """Crée l'instance et précalcule dist, duree, horizon et nb_bornes.
        - param nom : nom de l'instance (texte).
        - param nb_noeuds : nombre de noeuds du graphe.
        - param aretes : liste de (u, v, km).
        - param stations : liste de (noeud, nombre de bornes, puissance en kW).
        - param vehicules : liste de (noeud, charge restante en kWh, capacité en kWh)."""
        self.nom, self.nb_noeuds, self.aretes = nom, nb_noeuds, aretes
        self.stations, self.vehicules = stations, vehicules
        d = plus_courts_chemins(nb_noeuds, aretes)
        # dist[v][s] : distance entre le noeud du véhicule v et le noeud de la station s
        self.dist = [[d[nv][ns] for (ns, _, _) in stations] for (nv, _, _) in vehicules]
        # duree[v][s] : énergie manquante (kWh) * 60 / puissance (kW), arrondie à la minute supérieure
        self.duree = [[math.ceil(60 * (cap - charge) / kw) for (_, _, kw) in stations]
                      for (_, charge, cap) in vehicules]
        # pire cas : le plus long trajet, puis toutes les charges l'une après l'autre sur une seule borne
        self.horizon = max(max(l) for l in self.dist) + sum(max(l) for l in self.duree)
        self.nb_bornes = sum(b for (_, b, _) in stations)

    def __repr__(self):
        """- return : une ligne de description de l'instance (utilisée par print)."""
        return (f"Instance {self.nom} : {len(self.vehicules)} vehicules, {len(self.stations)} stations, "
                f"{self.nb_bornes} bornes, horizon {self.horizon} min")


def instance_a():
    """- return : l'instance A (cas idéal) : 3 stations, 6 bornes pour 5 véhicules."""
    return Instance("A (cas ideal)", NB_NOEUDS, ARETES, STATIONS_A, VEHICULES)


def instance_b():
    """- return : l'instance B (cas restreint) : 2 stations, 3 bornes pour 5 véhicules."""
    return Instance("B (cas restreint)", NB_NOEUDS, ARETES, STATIONS_B, VEHICULES)


# ----------------------------------------------------------------------------------
#  Conteneur du modèle
# ----------------------------------------------------------------------------------
class ModeleCharge:
    """Regroupe le modèle CP-SAT et ses variables, pour pouvoir lire la solution après la résolution.
    La fonction construire_modele (écrite par les étudiants) remplit ces attributs.

    Attributs :
    - model : le modèle CP-SAT (cp_model.CpModel) dans lequel on crée variables et contraintes ;
    - affect[v][s] : variable booléenne, vaut 1 si et seulement si le véhicule v charge à la station s ;
    - trajet[v] : variable entière, temps de trajet (min) du véhicule v jusqu'à sa station ;
    - duree[v] : variable entière, durée (min) de la charge du véhicule v à sa station ;
    - debut[v] : variable entière, date (min) à laquelle le véhicule v commence à charger ;
    - fin[v] : variable entière, date (min) à laquelle le véhicule v a fini de charger ;
    - makespan : variable entière, date de fin de la dernière charge = max des fin[v] ;
    - fin_min : variable entière, date de fin de la première charge terminée = min des fin[v] ;
    - distance_totale : variable entière, somme des trajets de tous les véhicules ;
    - ecart : variable entière, makespan - fin_min (critère d'équité).
    Les attributs valent [] ou None tant que le modèle n'est pas construit.
    """

    def __init__(self):
        """Crée un modèle CP-SAT vide et des attributs vides."""
        self.model = cp_model.CpModel()
        self.affect = []
        self.trajet = []
        self.duree = []
        self.debut = []
        self.fin = []
        self.makespan = None
        self.fin_min = None
        self.distance_totale = None
        self.ecart = None

    def objectif(self, critere):
        """Donne la variable à minimiser pour un critère.
        - param critere : TEMPS, COUT ou EQUITE.
        - return : la variable correspondante (makespan, distance_totale ou ecart),
          ou None si construire_modele ne l'a pas encore définie."""
        return {TEMPS: self.makespan, COUT: self.distance_totale, EQUITE: self.ecart}[critere]


# ----------------------------------------------------------------------------------
#  Résolution
# ----------------------------------------------------------------------------------
def nouveau_solveur(limite=30, nb_threads=1):
    """Crée un solveur CP-SAT.
    - param limite : temps maximum de recherche, en secondes.
    - param nb_threads : nombre de fils d'exécution ; avec 1 seul fil, les résultats
      sont reproductibles à l'identique d'une exécution à l'autre.
    - return : le solveur (cp_model.CpSolver), prêt à appeler solver.solve(model)."""
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = nb_threads
    solver.parameters.max_time_in_seconds = limite
    return solver


def optimiser(m, critere, limite=30):
    """Minimise un critère sur un modèle déjà construit.
    Remarque : model.minimize remplace l'objectif précédent s'il y en avait un.
    - param m : un ModeleCharge complet (retourné par construire_modele).
    - param critere : TEMPS, COUT ou EQUITE.
    - param limite : temps maximum de recherche, en secondes.
    - return : le couple (solver, statut).
      solver permet de lire les valeurs de la solution : solver.value(variable) ;
      statut vaut cp_model.OPTIMAL, FEASIBLE (solution trouvée sans preuve d'optimalité),
      INFEASIBLE (aucune solution) ou UNKNOWN (limite de temps atteinte sans solution)."""
    m.model.minimize(m.objectif(critere))
    solver = nouveau_solveur(limite)
    statut = solver.solve(m.model)
    return solver, statut


def resoudre(construire_modele, inst, attente, critere, details=True):
    """Construit le modèle, optimise un critère et affiche la solution.
    - param construire_modele : la fonction écrite par les étudiants,
      construire_modele(inst, attente) -> ModeleCharge.
    - param inst : l'instance à résoudre (Instance).
    - param attente : False = charge dès l'arrivée (partie 1) ; True = attente autorisée (partie 2).
    - param critere : TEMPS, COUT ou EQUITE.
    - param details : True pour afficher le tableau de la solution.
    - return : la valeur optimale du critère (entier), ou None si le modèle est incomplet
      ou s'il n'y a aucune solution."""
    print(f"=== {LIBELLES[critere]} ({'avec' if attente else 'sans'} attente) ===")
    m = construire_modele(inst, attente)
    if m.objectif(critere) is None:
        print("Modele incomplet : completez la fonction construire_modele.\n")
        return None
    solver, statut = optimiser(m, critere)
    if statut == cp_model.INFEASIBLE:
        print("AUCUNE SOLUTION : le probleme est insatisfiable.\n")
        return None
    if details:
        afficher(inst, m, solver)
    valeur = solver.value(m.objectif(critere))
    print(f"Valeur optimale du critere {critere} : {valeur}"
          f"{'' if statut == cp_model.OPTIMAL else ' (optimalite non prouvee)'}\n")
    return valeur


def verifier(nom, obtenu, attendu):
    """Compare une valeur obtenue à la valeur attendue et affiche OK ou ECHEC.
    - param nom : nom de la valeur vérifiée (texte affiché).
    - param obtenu : valeur calculée (entier, tuple...).
    - param attendu : valeur attendue.
    - return : rien (affichage seulement)."""
    if obtenu == attendu:
        print(f"OK     {nom} = {obtenu}")
    else:
        print(f"ECHEC  {nom} = {obtenu}, attendu : {attendu}")


# ----------------------------------------------------------------------------------
#  Affichages
# ----------------------------------------------------------------------------------
def station_de(m, solver, v):
    """Lit dans la solution la station choisie par un véhicule.
    - param m : le ModeleCharge résolu.
    - param solver : le solveur qui a résolu le modèle.
    - param v : numéro du véhicule.
    - return : le numéro s de la station telle que affect[v][s] vaut 1
      (attention : c'est un numéro de station, pas un numéro de noeud)."""
    return next(s for s, b in enumerate(m.affect[v]) if solver.value(b))


def afficher(inst, m, solver):
    """Affiche la solution sous forme de tableau (une ligne par véhicule, triées par fin de charge),
    puis les statistiques : distance totale, makespan, fin min, fin moyenne, écart.
    - param inst : l'instance résolue.
    - param m : le ModeleCharge résolu.
    - param solver : le solveur qui a résolu le modèle.
    - return : rien (affichage seulement)."""
    nb_v = len(inst.vehicules)
    ordre = sorted(range(nb_v), key=lambda v: solver.value(m.fin[v]))
    print(f"{'Veh.':>4} {'Station':>7} {'Noeud':>5} {'Trajet':>6} {'Attente':>7} {'Debut':>5} {'Duree':>5} {'Fin':>5}")
    for v in ordre:
        s = station_de(m, solver, v)
        tr, deb = solver.value(m.trajet[v]), solver.value(m.debut[v])
        du, fin = solver.value(m.duree[v]), solver.value(m.fin[v])
        print(f"{v:>4} {s:>7} {inst.stations[s][0]:>5} {tr:>6} {deb - tr:>7} {deb:>5} {du:>5} {fin:>5}")
    fins = [solver.value(f) for f in m.fin]
    print(f"Distance totale : {solver.value(m.distance_totale)} km | makespan : {solver.value(m.makespan)} min"
          f" | fin min : {solver.value(m.fin_min)} min | fin moyenne : {sum(fins) / nb_v:.1f} min"
          f" | ecart : {solver.value(m.ecart)} min")


def gantt(inst, m, solver, titre=""):
    """Dessine un diagramme de Gantt de la solution : une ligne par véhicule, avec
    le trajet en gris, l'attente éventuelle en orange et la charge colorée selon la station.
    - param inst : l'instance résolue.
    - param m : le ModeleCharge résolu.
    - param solver : le solveur qui a résolu le modèle.
    - param titre : titre du graphique (par défaut : makespan et distance de la solution).
    - return : rien (affiche la figure matplotlib)."""
    import matplotlib.pyplot as plt
    couleurs = ["tab:blue", "tab:green", "tab:purple", "tab:red", "tab:brown"]
    nb_v = len(inst.vehicules)
    fig, ax = plt.subplots(figsize=(9, 0.5 * nb_v + 1.2))
    for v in range(nb_v):
        s = station_de(m, solver, v)
        tr, deb, fin = solver.value(m.trajet[v]), solver.value(m.debut[v]), solver.value(m.fin[v])
        ax.barh(v, tr, left=0, color="lightgray", edgecolor="gray")              # trajet
        if deb > tr:
            ax.barh(v, deb - tr, left=tr, color="orange", alpha=0.6)            # attente
        ax.barh(v, fin - deb, left=deb, color=couleurs[s % len(couleurs)])     # charge
        ax.text(deb + (fin - deb) / 2, v, f"S{s}", ha="center", va="center", color="white", fontsize=9)
    ax.set_yticks(range(nb_v))
    ax.set_yticklabels([f"V{v}" for v in range(nb_v)])
    ax.invert_yaxis()
    ax.set_xlabel("temps (min)  -  gris : trajet, orange : attente, couleur : charge a la station")
    ax.set_title(titre or f"makespan {solver.value(m.makespan)} min, distance {solver.value(m.distance_totale)} km")
    plt.tight_layout()
    plt.show()


def carte(inst, m=None, solver=None):
    """Dessine le graphe de la ville : distances sur les arêtes, stations en jaune
    (étiquette « noeud » et « S + numéro de station »), véhicules en bleu.
    Si une solution est donnée, une flèche relie chaque véhicule à sa station.
    - param inst : l'instance à dessiner.
    - param m : (facultatif) le ModeleCharge résolu.
    - param solver : (facultatif) le solveur qui a résolu le modèle.
    - return : rien (affiche la figure matplotlib)."""
    import matplotlib.pyplot as plt
    import networkx as nx
    g = nx.Graph()
    g.add_nodes_from(range(inst.nb_noeuds))
    g.add_weighted_edges_from(inst.aretes)
    pos = nx.kamada_kawai_layout(g)
    fig, ax = plt.subplots(figsize=(6, 4.5))
    nx.draw_networkx_edges(g, pos, ax=ax, edge_color="lightgray")
    nx.draw_networkx_edge_labels(g, pos, ax=ax, font_size=8,
                                 edge_labels={(u, v): km for u, v, km in inst.aretes})
    noeuds_st = [ns for (ns, _, _) in inst.stations]
    nx.draw_networkx_nodes(g, pos, ax=ax, node_color=["gold" if n in noeuds_st else "white" for n in g],
                           edgecolors="black", node_size=500)
    etiquettes = {n: str(n) for n in g}
    for s, (ns, b, kw) in enumerate(inst.stations):
        etiquettes[ns] = f"{ns}\nS{s}"
    nx.draw_networkx_labels(g, pos, labels=etiquettes, ax=ax, font_size=8)
    for v, (nv, _, _) in enumerate(inst.vehicules):
        x, y = pos[nv]
        ax.annotate(f"V{v}", (x, y), xytext=(x + 0.08, y + 0.12), color="tab:blue", fontsize=9)
        if m is not None:
            ns = inst.stations[station_de(m, solver, v)][0]
            ax.annotate("", xy=pos[ns], xytext=(x, y),
                        arrowprops=dict(arrowstyle="->", color="tab:blue", alpha=0.5))
    ax.set_title(f"{inst.nom} (stations en jaune)")
    ax.axis("off")
    plt.show()


# ----------------------------------------------------------------------------------
#  Bonus : instances aléatoires
# ----------------------------------------------------------------------------------
def generer(nb_stations, nb_vehicules, cote=10, graine=42):
    """Génère une instance aléatoire reproductible.
    La ville est une grille cote x cote (rues de 1 à 4 km) ; les stations ont de 5 à 10 bornes
    de 22, 50 ou 150 kW ; les véhicules ont une batterie de 40 à 100 kWh, chargée de 10 à 50 %.
    - param nb_stations : nombre de stations (placées sur des noeuds distincts).
    - param nb_vehicules : nombre de véhicules.
    - param cote : nombre de noeuds par côté de la grille (cote x cote noeuds au total).
    - param graine : graine du générateur aléatoire ; une même graine donne la même instance.
    - return : l'instance générée (Instance)."""
    alea = random.Random(graine)          # générateur propre à cet appel : reproductible
    n = cote * cote                       # noeud (i, j) de la grille = numéro i * cote + j
    aretes = []
    for i in range(cote):
        for j in range(cote):
            u = i * cote + j
            if j + 1 < cote:                                     # rue vers le voisin de droite
                aretes.append((u, u + 1, alea.randint(1, 4)))
            if i + 1 < cote:                                     # rue vers le voisin du dessous
                aretes.append((u, u + cote, alea.randint(1, 4)))
    # stations : nb_stations noeuds distincts tirés au hasard
    stations = [(noeud, alea.randint(5, 10), alea.choice([22, 50, 150]))
                for noeud in alea.sample(range(n), nb_stations)]
    # véhicules : un noeud de départ, une capacité, une charge restante de 10 à 50 %
    vehicules = []
    for _ in range(nb_vehicules):
        noeud = alea.randrange(n)
        cap = alea.choice([40, 50, 60, 75, 80, 100])
        charge = cap * alea.randint(10, 50) // 100
        vehicules.append((noeud, charge, cap))
    return Instance(f"aleatoire (graine {graine})", n, aretes, stations, vehicules)


# ----------------------------------------------------------------------------------
#  Bonus : outils pour la montée en charge
# ----------------------------------------------------------------------------------
def taille_modele(m):
    """Compte les variables et les contraintes d'un modèle construit.
    - param m : un ModeleCharge (après construire_modele).
    - return : le couple (nombre de variables, nombre de contraintes) du modèle CP-SAT."""
    return len(m.model.proto.variables), len(m.model.proto.constraints)


def mesurer(m, critere=TEMPS, limite=10, nb_threads=1):
    """Optimise un critère sur un modèle déjà construit et affiche une ligne de mesures.
    - param m : un ModeleCharge complet.
    - param critere : TEMPS, COUT ou EQUITE.
    - param limite : temps maximum de recherche, en secondes.
    - param nb_threads : nombre de fils d'exécution du solveur.
    - return : un dictionnaire avec les clés
        'statut' (OPTIMAL, FEASIBLE, INFEASIBLE ou UNKNOWN),
        'valeur' (meilleure valeur trouvée, ou None),
        'borne' (borne inférieure prouvée par le solveur : l'optimum est entre 'borne' et 'valeur'),
        'temps' (secondes), 'variables', 'contraintes'."""
    m.model.minimize(m.objectif(critere))
    solver = nouveau_solveur(limite, nb_threads)
    statut = solver.solve(m.model)
    nb_var, nb_ctr = taille_modele(m)
    trouve = statut in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    res = {"statut": solver.status_name(statut),
           "valeur": solver.value(m.objectif(critere)) if trouve else None,
           "borne": round(solver.best_objective_bound) if trouve else None,
           "temps": round(solver.wall_time, 2), "variables": nb_var, "contraintes": nb_ctr}
    print(f"  {res['variables']:6d} var. {res['contraintes']:6d} ctr. | {res['statut']:10s} | "
          f"{critere} = {res['valeur']} (borne inf. {res['borne']}) en {res['temps']} s")
    return res


def glouton(inst):
    """Heuristique gloutonne (sans solveur) pour le cas avec attente.
    On traite les véhicules du plus long au plus court à charger ; chacun va sur la borne
    (toutes stations confondues) qui lui permet de FINIR le plus tôt, compte tenu de son trajet
    et des charges déjà placées sur cette borne.
    - param inst : l'instance (Instance).
    - return : le triplet (station, debut, makespan) où
        station[v] = numéro de la station choisie pour le véhicule v,
        debut[v]   = date de début de sa charge (min),
        makespan   = date de fin de la dernière charge (min)."""
    nb_v = len(inst.vehicules)
    libre = [[0] * b for (_, b, _) in inst.stations]    # libre[s][k] : date où la borne k de s se libère
    station, debut = [0] * nb_v, [0] * nb_v
    for v in sorted(range(nb_v), key=lambda v: -min(inst.duree[v])):
        meilleur = None
        for s in range(len(inst.stations)):
            for k, t in enumerate(libre[s]):
                deb = max(t, inst.dist[v][s])
                fin = deb + inst.duree[v][s]
                if meilleur is None or fin < meilleur[0]:
                    meilleur = (fin, s, k, deb)
        fin, s, k, deb = meilleur
        libre[s][k] = fin
        station[v], debut[v] = s, deb
    makespan = max(debut[v] + inst.duree[v][station[v]] for v in range(nb_v))
    return station, debut, makespan
