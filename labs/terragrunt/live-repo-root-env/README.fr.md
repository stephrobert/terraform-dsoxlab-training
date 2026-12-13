# Structurer un live repo Terragrunt sans rien recopier

Quand plusieurs units Terragrunt sont écrits par copie, chacun répète la source
du module, les valeurs communes et le nom de son environnement. Ce cours remonte
chacune de ces choses au bon niveau : le nom de l'environnement dans
`root.hcl`, la source du module et la valeur commune dans un dossier `_env`.
Vous vérifiez à chaque étape, avec `terragrunt render` et `terragrunt plan`,
d'où vient chaque valeur.

Le cours construit un petit live repo avec deux units, `api` et `cron`, dans un
environnement `staging`. Le challenge vous demandera de ranger un autre live
repo, plus grand.

Page associée : [Structurer un live repo Terragrunt](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terragrunt/structurer-live-repo/).

## 🔧 Avant de commencer

Ce lab demande Terragrunt 1.2 et Terraform 1.17 :

```bash
terragrunt --version
terraform version
```

Terragrunt lance OpenTofu s'il le trouve sur le poste, et Terraform sinon. Ce
lab tourne avec Terraform. La variable `TG_TF_PATH` impose le moteur :

```bash
export TG_TF_PATH=terraform
```

Terragrunt préfixe aussi chaque ligne du moteur par l'heure et par
`STDOUT terraform:`. La variable `TG_LOG_FORMAT` retire ce préfixe, et les
sorties de ce cours sont écrites sans lui :

```bash
export TG_LOG_FORMAT=bare
```

Ces deux variables valent pour le terminal où vous les posez. Dans un nouveau
terminal, posez-les de nouveau.

Lancez ensuite le lab depuis votre poste, s'il ne l'est pas déjà dans l'espace
de formation (TUI) :

```bash
dsoxlab run terragrunt-live-repo-root-env
```

Vous êtes dans `challenge/work`, le répertoire du challenge. N'y touchez pas
pendant le cours.

## 📚 Exercice 1 : repérer ce qui se recopie

Le cours travaille dans un répertoire à part. Créez le dossier du module et
ceux des deux units :

```bash
mkdir -p ~/essai-live/modules/write-file
mkdir -p ~/essai-live/live/staging/api
mkdir -p ~/essai-live/live/staging/cron
```

Créez `~/essai-live/modules/write-file/main.tf`. Ce module écrit le texte
`content` dans le fichier `filename` :

```hcl
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "= 2.9.1"
    }
  }
}

variable "filename" {
  type = string
}

variable "content" {
  type = string
}

resource "local_file" "this" {
  filename = var.filename
  content  = var.content
}

output "file_path" {
  value = local_file.this.filename
}

output "content" {
  value = local_file.this.content
}
```

Créez `~/essai-live/live/staging/api/terragrunt.hcl`, un unit écrit sans rien
partager. `get_terragrunt_dir()` rend le dossier du unit :

```hcl
terraform {
  source = "../../../modules/write-file"
}

inputs = {
  filename = "${get_terragrunt_dir()}/api.txt"
  content  = "coucou from api in staging"
}
```

À vous : écrivez `~/essai-live/live/staging/cron/terragrunt.hcl` sur le même
modèle. Il écrit `coucou from cron in staging` dans `cron.txt`.

**Réponse :**

```hcl
terraform {
  source = "../../../modules/write-file"
}

inputs = {
  filename = "${get_terragrunt_dir()}/cron.txt"
  content  = "coucou from cron in staging"
}
```

Lancez un plan dans chaque unit :

```bash
cd ~/essai-live/live/staging/api
terragrunt plan
cd ../cron
terragrunt plan
```

Le premier plan d'un unit télécharge le provider (`Installed hashicorp/local
v2.9.1`). Regardez la ligne `content` et la ligne `Plan` de chaque unit :

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

```text
      + content              = "coucou from cron in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

Prédisez : si le module change de dossier, combien de fichiers faut-il
corriger ? Et si `coucou` devient `salut` ?

**Réponse :**

Deux fichiers dans les deux cas : chaque unit recopie la source et le mot. Avec
dix units, ce serait dix fichiers, et un oubli passerait inaperçu. Le nom
`staging` est recopié lui aussi. Les exercices suivants remontent ces trois
choses.

## 📚 Exercice 2 : déduire l'environnement du chemin

Un fichier `root.hcl` à la racine de `live/` porte ce qui vaut pour tout le
dépôt. Le nom de l'environnement n'y est pas écrit en dur : il se lit dans le
chemin du unit.

`path_relative_to_include()` rend le chemin du unit depuis le dossier de
`root.hcl`. Pour le unit `api`, il vaut `staging/api`. `dirname()` retire le
dernier élément d'un chemin, `basename()` garde le dernier élément.

Créez `~/essai-live/live/root.hcl` et complétez les deux trous pour obtenir
`staging` à partir de `staging/api` :

```hcl
locals {
  env_name = ________(_______(path_relative_to_include()))
}
```

**Réponse :**

```hcl
locals {
  env_name = basename(dirname(path_relative_to_include()))
}
```

`dirname("staging/api")` donne `staging`, et `basename("staging")` donne
`staging`. Pour un unit `live/prod/api`, la même ligne donnerait `prod`.

Le unit `api` lit maintenant cette valeur. Un bloc `include` lui fait reprendre
`root.hcl`. `find_in_parent_folders("root.hcl")` remonte les dossiers jusqu'à
trouver ce fichier. Remplacez le contenu de `staging/api/terragrunt.hcl` :

```hcl
terraform {
  source = "../../../modules/write-file"
}

include "root" {
  path = find_in_parent_folders("root.hcl")
}

inputs = {
  filename = "${get_terragrunt_dir()}/api.txt"
  content  = "coucou from api in ${include.root.locals.env_name}"
}
```

Prédisez : que donne `terragrunt plan` dans `api` ?

```bash
cd ~/essai-live/live/staging/api
terragrunt plan
```

**Réponse :**

```text
ERRO[0000] Error: Unsupported attribute
ERRO[0000]   11:   content  = "coucou from api in ${include.root.locals.env_name}"
ERRO[0000] This object does not have an attribute named "root".
```

Le plan s'arrête. Un `include` fusionne le fichier inclus dans le unit, mais il
ne rend pas ses valeurs lisibles. Pour lire `include.root.locals`, il faut
ajouter `expose = true` au bloc :

```hcl
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}
```

Relancez le plan :

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

Le texte n'a pas changé, mais `staging` vient maintenant du dossier.

## 📚 Exercice 3 : remonter la source et le mot dans `_env`

Le dossier `_env` porte ce qui est commun à une famille de units. Son `_` dit
qu'il ne contient aucun unit à déployer. Créez
`~/essai-live/live/_env/write-file.hcl` :

```bash
mkdir ~/essai-live/live/_env
```

```hcl
terraform {
  source = "${dirname(find_in_parent_folders("root.hcl"))}/../modules/write-file"
}

locals {
  greeting = "coucou"
}
```

La source part du dossier de `root.hcl`, donc `live/`, et remonte vers
`modules/`. Le mot `coucou` devient un `local` : une valeur nommée, que les units
pourront lire.

Dans `staging/api/terragrunt.hcl`, retirez le bloc `terraform` et ajoutez un
second `include`, cette fois sans `expose` :

```hcl
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}

include "env" {
  path = "${get_terragrunt_dir()}/../../_env/write-file.hcl"
}

inputs = {
  filename = "${get_terragrunt_dir()}/api.txt"
  content  = "coucou from api in ${include.root.locals.env_name}"
}
```

Le unit n'a plus de source. Prédisez : d'où va-t-il la prendre ?
`terragrunt render` affiche la configuration du unit une fois tous les fichiers
fusionnés :

```bash
cd ~/essai-live/live/staging/api
terragrunt render
```

**Réponse :**

```hcl
terraform {
  source = "<racine>/essai-live/live/../modules/write-file"
}
inputs = {
  content  = "coucou from api in staging"
  filename = "<racine>/essai-live/live/staging/api/api.txt"
}
```

`<racine>` remplace ici votre dossier personnel. La source vient de `_env`, par
la fusion de l'`include`, même sans `expose`. `expose` ne sert qu'à lire les
valeurs du fichier inclus. `render` montre le résultat de la fusion : ni les
`include`, ni les `locals`.

À vous : faites lire le mot `coucou` dans `_env` par `api` et par `cron`. Les
deux units ont alors la même structure, et ne gardent que leur nom.

**Réponse :**

Les deux `include` portent `expose = true`, et `content` lit
`include.env.locals.greeting`. Voici `cron` :

```hcl
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}

include "env" {
  path   = "${get_terragrunt_dir()}/../../_env/write-file.hcl"
  expose = true
}

inputs = {
  filename = "${get_terragrunt_dir()}/cron.txt"
  content  = "${include.env.locals.greeting} from cron in ${include.root.locals.env_name}"
}
```

`api` est identique, avec `api` à la place de `cron`. Le plan de chaque unit
annonce toujours le même texte :

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

```text
      + content              = "coucou from cron in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

## 📚 Exercice 4 : un input que le module ne connaît pas

Un collègue veut changer le mot. Plutôt que de toucher au `local`, il ajoute à
la fin de `_env/write-file.hcl` :

```hcl
inputs = {
  greeting = "salut"
}
```

Prédisez : que va écrire le unit `api` ? Lancez `render`, puis `plan` :

```bash
cd ~/essai-live/live/staging/api
terragrunt render
terragrunt plan
```

**Réponse :**

Le bloc `inputs` de `render`, puis les lignes utiles du plan :

```hcl
inputs = {
  content  = "coucou from api in staging"
  filename = "<racine>/essai-live/live/staging/api/api.txt"
  greeting = "salut"
}
```

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

Rien ne change, et rien ne le signale. Les `inputs` du fichier inclus sont
fusionnés avec ceux du unit : `render` montre bien `greeting`, qui part vers
Terraform. Mais le module ne déclare que `filename` et `content`, et Terraform
ignore une valeur qu'aucune variable n'attend. Le texte du fichier vient de
`content`, qui lit toujours le `local`.

Un `input` sert à passer une valeur au module. Un `local` sert à construire des
valeurs dans Terragrunt. Retirez le bloc `inputs` de `_env/write-file.hcl`.

## 📚 Exercice 5 : ajouter un environnement

L'équipe veut un environnement `qa` avec son propre `api`. Créez le dossier et
recopiez le unit, sans toucher à `root.hcl` :

```bash
mkdir -p ~/essai-live/live/qa/api
cp ~/essai-live/live/staging/api/terragrunt.hcl ~/essai-live/live/qa/api/
```

Prédisez la valeur de `content` pour ce nouveau unit, puis vérifiez :

```bash
cd ~/essai-live/live/qa/api
terragrunt render
```

**Réponse :**

Dans la sortie de `render`, la ligne `content` :

```text
  content  = "coucou from api in qa"
```

Le fichier est une copie exacte de celui de `staging`, et pourtant il écrit
`qa` : le nom vient du dossier. Un nouvel environnement ne demande aucune
modification de `root.hcl` ni de `_env`.

## 📚 Exercice 6 : appliquer et vérifier

Appliquez chacun des trois units. `-auto-approve` applique sans poser de
question :

```bash
cd ~/essai-live/live/staging/api
terragrunt apply -auto-approve
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

À vous : appliquez `staging/cron` et `qa/api`.

**Réponse :**

```bash
cd ~/essai-live/live/staging/cron
terragrunt apply -auto-approve
cd ~/essai-live/live/qa/api
terragrunt apply -auto-approve
```

Chaque apply affiche la même ligne `Apply complete!`. Affichez les trois
fichiers produits. Avec plusieurs fichiers, `head` écrit le nom de chacun
avant son contenu :

```bash
cd ~/essai-live/live
head staging/api/api.txt staging/cron/cron.txt qa/api/api.txt
```

```text
==> staging/api/api.txt <==
coucou from api in staging
==> staging/cron/cron.txt <==
coucou from cron in staging
==> qa/api/api.txt <==
coucou from api in qa
```

Chaque fichier est dans le dossier de son unit. Le module n'ajoute pas de saut
de ligne à la fin du texte : la dernière ligne se colle à l'invite du terminal.

## 🧹 Nettoyage

Détruisez chaque unit, un par un :

```bash
cd ~/essai-live/live/staging/api
terragrunt destroy -auto-approve
```

```text
Plan: 0 to add, 0 to change, 1 to destroy.
Destroy complete! Resources: 1 destroyed.
```

Faites de même dans `staging/cron` et dans `qa/api`. Supprimez ensuite le
répertoire d'essai. Il porte aussi les `.terragrunt-cache` des units, où
Terraform a gardé ses states. La dernière commande compte les répertoires
d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-live
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez la session du lab et remettez le lab à zéro. `dsoxlab reset` recopie
les fichiers de départ du challenge dans `challenge/work`. Il vous demande de
confirmer : répondez `y`.

```bash
exit
dsoxlab reset terragrunt-live-repo-root-env
dsoxlab check terragrunt-live-repo-root-env
```

```text
╭─ Résultat : terragrunt-live-repo-root-env ─╮
│  0 / 100 pts                               │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests           │
╰────────────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : ranger le live repo d'une boutique, dont trois units
recopient tout, sans changer ce que chacun produit.

```bash
dsoxlab run terragrunt-live-repo-root-env
dsoxlab challenge terragrunt-live-repo-root-env
```

## Dépannage

| Symptôme | Cause | Que faire |
|---|---|---|
| `This object does not have an attribute named "root"` | l'`include` n'a pas `expose = true` | ajoutez `expose = true` au bloc `include` |
| `Could not find a root.hcl in any of the parent folders` | `root.hcl` absent, ou pas dans un dossier parent du unit | créez `live/root.hcl` |
| un plan qui ignore une valeur de `_env` | la valeur est un `input` que le module ne déclare pas | un `local`, lu par `include.<nom>.locals` |
| l'initialisation parle d'OpenTofu | `TG_TF_PATH` n'est pas posé dans ce terminal | `export TG_TF_PATH=terraform` |
