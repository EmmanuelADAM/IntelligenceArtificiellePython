# TP – Recharge d'une flotte de véhicules électriques

**OR-Tools (CP-SAT) – durée 3 h**

Ce TP utilise la programmation par contraintes pour planifier la recharge d'une flotte de véhicules électriques dans une ville : choisir une station pour chaque véhicule, puis organiser les charges quand les bornes manquent.

## Objectifs

- Modéliser un problème d'**affectation** avec des variables booléennes et des expressions linéaires ;
- passer à un problème d'**ordonnancement** avec des **intervalles optionnels** et `add_cumulative` ;
- comparer plusieurs critères d'optimisation et mettre en œuvre une **optimisation hiérarchique**.

## Déroulé

- Le problème et les données : graphe, instances, tables précalculées 
- Partie 1 : affectation, cas idéal 
- Partie 2 : ordonnancement avec attente 
- Partie 3 : optimisation hiérarchique 
- Montée en charge : 100 à 200 véhicules : mesurer, réduire le modèle, partir d'une solution gloutonne 

## Mise en route

```bash
pip install ortools matplotlib networkx
```

Les carnets importent le module `flotte.py` (données, résolution, affichages), qui doit rester dans le même dossier.   
Vous n'écrivez que le modèle, dans les cellules marquées **TODO**.
