# Rendre sûre la chaîne de livraison du service

## La situation

**Sous-objectifs d'examen visés : 3c (workflow en automatisation,
Professional) et 1c (appliquer un plan enregistré, Professional).**

Le service tourne en `recette` et en `production`, deux racines Terraform du
dépôt `depot/`. Sur `main`, la version 1.5.0 attend d'être livrée. La branche
`contribution` porte un essai que personne n'a relu.

La livraison passe par deux étapes, lancées depuis la racine du dépôt :

- `chaine/preparer <environnement>` prépare le plan et range dans
  `artefacts/<environnement>/` ce que la revue lira ;
- `chaine/appliquer <environnement>` applique ce que la revue a validé.

Un audit a conclu que cette chaîne ne garantit rien : rien ne prouve que ce qui
est appliqué est ce qui a été relu, et une valeur sensible en sort.

La valeur sensible de chaque environnement est rangée dans `secrets/`, hors du
dépôt. C'est une **fausse valeur d'exemple**, qui commence par `EXEMPLE-`.

## Capacité visée

Lier un plan relu à son lock file et à son commit, et faire refuser par l'étape
d'apply tout ce qui n'est pas ce plan-là, venu de la branche autorisée, sans
laisser sortir de valeur sensible.

## 🎯 Challenge : une chaîne qui refuse ce qu'elle doit refuser

### 📦 Le point de départ

`challenge/work` contient :

| Chemin | Ce qu'il porte |
| --- | --- |
| `depot/` | le dépôt Git : `envs/recette`, `envs/production`, et les deux étapes dans `chaine/` |
| `secrets/` | les fausses valeurs sensibles, une par environnement |
| `deploiement/` | ce que chaque environnement a déployé |

Gardez les deux étapes à leur place, avec leur usage, et gardez le plan à
l'emplacement où `chaine/preparer` l'écrit : `artefacts/<environnement>/plan.tfplan`.

### ✅ Objectif

Modifier les deux étapes pour qu'un apply n'aboutisse que sur le plan relu,
produit par le commit courant de `main`, pour l'environnement demandé.

### 📋 Ce qu'il faut obtenir

1. `chaine/appliquer` applique le plan que `chaine/preparer` a produit, et pas
   un plan recalculé au moment de l'apply.
2. Un plan remplacé après la préparation est refusé, et rien ne change.
3. Si un commit arrive après la préparation, l'apply est refusé.
4. Les artefacts préparés pour `recette`, confiés à `production`, sont refusés.
5. La chaîne lancée depuis la branche `contribution` n'aboutit à aucun apply.
6. Le même plan, appliqué une seconde fois, est refusé.
7. La valeur sensible n'apparaît ni dans la sortie des étapes, ni dans un
   fichier de `artefacts/` ou de `journaux/`. Le fichier de plan lui-même est
   exclu de cette recherche : il contient forcément la valeur.

Chaque contrôle s'écrit avec des commandes simples, comme dans le cours.

### ⚠️ Le cœur du sujet

| Ce que vous voulez | Ce qu'il faut |
| --- | --- |
| Appliquer ce qui a été relu | appliquer un fichier, pas une nouvelle planification |
| Savoir que le fichier n'a pas changé | une empreinte prise à la préparation |
| Savoir d'où il vient | le commit et la branche, vérifiés à l'apply |
| Une revue sans fuite | une sortie qui masque les valeurs sensibles |

### 🔍 Validation

`dsoxlab check environments-reviewed-plan-handoff` exécute vos deux étapes dans
une copie de votre dossier, qui repart de l'état de départ. Pour chaque
contrôle, il prépare un plan sur `main`, puis tente une substitution : autre
plan, nouveau commit, artefacts de `recette`, branche `contribution`, second
apply. Il mesure ce que l'étape d'apply a accepté et ce qui a changé dans
`production`. Il cherche aussi la valeur sensible.

Votre dossier n'est pas modifié par le correcteur.

Une erreur irréparable se rattrape par
`dsoxlab reset environments-reviewed-plan-handoff`, qui remet le terrain à neuf.

Bloqué ? `dsoxlab hint environments-reviewed-plan-handoff`.
