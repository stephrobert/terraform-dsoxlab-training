# Monter les versions de la facturation, dev d'abord

## La situation

**Sous-objectifs d'examen visés : 3a (contraintes de version, Professional) et
5b (mise à jour des providers, Professional).**

Le service de facturation tourne dans deux environnements, `dev` et `preprod`.
Chacun est une racine Terraform avec son state et son lock file. Les deux
utilisent le provider hashicorp/vault en 5.9.0, hashicorp/random, et le module
`coffre` de l'équipe plateforme, au tag `v1.0.0`.

L'équipe plateforme demande deux montées :

- le provider Vault en **5.10.0** ;
- le module `coffre` au tag **v2.0.0**, qu'elle vient de publier. Son interface
  a changé.

Rien d'autre ne doit bouger. Le service tourne : ses objets dans Vault doivent
rester ceux d'aujourd'hui.

Un poste de l'équipe a encore Terraform 1.16 (`ancien/terraform`). Une fois les
montées faites, cette version ne doit plus pouvoir toucher aux deux racines.

## Capacité visée

Monter un cycle de version à la fois sur un environnement, avant de promouvoir
sur le suivant, en gardant une photo du state avant chaque changement, sans
recréer les objets, et en faisant refuser l'ancien binaire par la
configuration.

## 🎯 Challenge : monter dev, puis preprod

### 📦 Le point de départ

`challenge/work` contient :

| Chemin | Ce qu'il porte |
| --- | --- |
| `dev/`, `preprod/` | les deux racines, appliquées, avec leur state et leur lock file |
| `depots/coffre.git` | le dépôt Git du module `coffre`, avec ses tags `v1.0.0` et `v2.0.0` |
| `ancien/terraform` | Terraform 1.16, l'ancien binaire |

Le serveur Vault répond sur `http://127.0.0.1:8200`, jeton `root`. Le registre
Terraform doit être joignable.

### ✅ Objectif

`dev` puis `preprod` utilisent hashicorp/vault 5.10.0 et le module `coffre` au
tag `v2.0.0`, sans autre changement de version, avec les mêmes objets dans
Vault, et refusent Terraform 1.16.

### 📋 Ce qu'il faut obtenir, dans chaque racine

1. Le lock file retient hashicorp/vault 5.10.0. hashicorp/random garde la
   version qu'il a aujourd'hui.
2. Le module `coffre` est installé au tag `v2.0.0`.
3. Le montage `facturation-<env>` et le jeton du service sont ceux
   d'aujourd'hui : rien n'a été recréé.
4. Le dossier `photos/` de la racine contient au moins une photo du state,
   prise avant un changement.
5. Le state est le même state, qui a avancé : pas un state neuf.
6. `ancien/terraform` est refusé par la configuration.
7. Un nouveau `terraform plan` n'annonce aucun changement.

### ⚠️ Le cœur du sujet

| Ce que vous voulez | Ce qu'il faut |
| --- | --- |
| Monter un provider sans en monter d'autre | savoir ce que `init -upgrade` reprend |
| Monter un module dont l'interface change | lire ce qui a changé entre les deux tags avant de corriger l'appel |
| Pouvoir revenir en arrière | une photo du state avant de muter |
| Promouvoir sur `preprod` | reproduire ce qui a été validé sur `dev`, pas le refaire au hasard |

### 🔍 Validation

`dsoxlab check environments-upgrade-compatibility` vérifie, par exécution :

- les versions retenues par le lock file de chaque racine ;
- le tag du module installé, lu dans `.terraform/modules/modules.json` ;
- l'accessor du montage et du jeton, lus dans Vault ;
- le lineage et le serial du state, et ceux des photos ;
- la réponse de `ancien/terraform` dans chaque racine ;
- un nouveau plan dans chaque racine, qui ne doit rien annoncer.

Aucun test n'ouvre vos fichiers `.tf`.

Une erreur irréparable, comme un montage recréé ou un state perdu, se rattrape
par `dsoxlab reset environments-upgrade-compatibility`, qui remet le terrain à
neuf.

Bloqué ? `dsoxlab hint environments-upgrade-compatibility`.
