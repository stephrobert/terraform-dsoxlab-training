# Ranger le live repo de la boutique

## La situation

La boutique déploie ses pages d'accueil avec Terragrunt. Son live repo compte
trois units, sur deux environnements : `catalogue` et `panier` en `recette`,
`catalogue` en `production`. Chaque unit écrit un fichier texte avec le module
local `modules/message`.

Les trois units ont été écrits par copie. Chacun recopie la source du module, le
mot d'accueil `bienvenue` et le nom de son environnement. La semaine dernière,
le mot d'accueil a changé dans deux units sur trois, et le module va bientôt
changer de dossier.

## Capacité visée

Restructurer un live repo pour que chaque valeur commune ne soit écrite qu'une
fois, sans changer ce que produit chaque unit, et le prouver par ce que
Terragrunt calcule.

## 🎯 Challenge : une seule copie de chaque chose

### 📦 Le point de départ

`challenge/work` contient :

| Fichier | Ce qu'il porte |
| --- | --- |
| `modules/message/main.tf` | le module : il écrit `content` dans `filename` |
| `live/recette/catalogue/terragrunt.hcl` | un unit, qui recopie tout |
| `live/recette/panier/terragrunt.hcl` | un unit, qui recopie tout |
| `live/production/catalogue/terragrunt.hcl` | un unit, qui recopie tout |

Aucun unit n'est appliqué.

### ✅ Objectif

La source du module, le mot d'accueil et le nom de l'environnement ne sont
écrits qu'une fois chacun, et chaque unit produit exactement le même fichier
qu'avant.

### 📋 Ce qu'il faut obtenir

1. La source du module et le mot d'accueil vivent dans `live/_env/message.hcl`,
   et nulle part ailleurs.
2. Le nom de l'environnement se déduit du dossier du unit, par `live/root.hcl`.
3. Chaque unit ne garde que ce qui le distingue : le nom de son fichier et sa
   page.
4. Chaque unit écrit toujours le même texte dans le même fichier :
   `bienvenue sur <page> en <environnement>`, dans `<page>.txt`, dans le
   dossier du unit.

### ⚠️ Le cœur du sujet

| Ce que vous voulez | Ce qu'il faut |
| --- | --- |
| Une valeur partagée, que le module ne connaît pas | un `local`, pas un `input` |
| Lire une valeur d'un fichier inclus | `expose = true` sur l'`include` |
| Savoir ce qu'un unit va vraiment recevoir | `terragrunt render`, puis `terragrunt plan` |

Terragrunt choisit OpenTofu s'il le trouve. Ce lab tourne avec Terraform :
posez `export TG_TF_PATH=terraform` avant de travailler.

### 🔍 Validation

`dsoxlab check terragrunt-live-repo-root-env` travaille sur une copie de votre
dossier, jamais sur votre dossier lui-même. Dans cette copie, il fait ce que
ferait votre équipe, puis lit ce que Terragrunt en tire :

- il change le mot d'accueil dans `live/_env/message.hcl` : le contenu des
  trois units doit suivre ;
- il recopie un unit dans un nouveau dossier d'environnement : son contenu doit
  porter ce nom ;
- il change la source dans `live/_env/message.hcl` : les trois units doivent
  la prendre ;
- il déplace le module et ne corrige que `live/_env/message.hcl` : le plan de
  chaque unit doit créer le bon fichier.

Aucun test ne juge la forme de vos fichiers, seulement ce que Terragrunt et
Terraform en font. Vous n'avez rien à appliquer.

Bloqué ? `dsoxlab hint terragrunt-live-repo-root-env`.
