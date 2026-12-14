# Monter Terraform, un provider et un module par étapes

Une configuration Terraform dépend de trois choses qui ont chacune leur
version : le binaire `terraform`, les providers et les modules. Chacune se
monte à son rythme, et une montée mal menée change plus que prévu. On en monte
donc une à la fois, sur un environnement témoin, avant de promouvoir la même
combinaison sur l'environnement suivant. Avant de toucher au state d'un
environnement, on en garde une photo.

Le cours travaille dans `cours/`, sur deux racines déjà appliquées :
`cours/qualif`, le témoin, et `cours/prod`. Elles utilisent le module
`montage`, tiré d'un dépôt Git local, `cours/montage.git`. Le challenge porte
sur `dev` et `preprod`, et sur un autre module.

Page associée : [Monter Terraform, un provider et un module par étapes](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/monter-versions-par-etapes/).

## 🔧 Avant de commencer

Le lab s'appuie sur un serveur Vault de développement, démarré par `dsoxlab`
dans un conteneur Docker, et sur Terraform 1.17. La montée du provider
télécharge sa nouvelle version depuis le registre Terraform : le poste doit
avoir accès à Internet. Lancez le lab depuis votre poste, s'il ne l'est pas
déjà dans l'espace de formation (TUI) :

```bash
dsoxlab run environments-upgrade-compatibility
```

Vous êtes dans le dossier du challenge. La préparation y a posé un ancien
binaire Terraform, `ancien/terraform`, en version 1.16. Ne touchez ni à `dev`
ni à `preprod` pendant le cours.

## 📚 1. Lire les trois versions en place

Passez dans la racine témoin :

```bash
cd cours/qualif
```

Quelle version du binaire tourne, et avec quels providers ?

```bash
terraform version
```

**Réponse :**

```text
Terraform v1.17.3
on linux_amd64
+ provider registry.terraform.io/hashicorp/random v3.8.1
+ provider registry.terraform.io/hashicorp/vault v5.9.0
```

`terraform version` lancé dans une racine liste aussi les providers installés
pour elle. Ces versions viennent du lock file, `.terraform.lock.hcl`, que
`terraform init` écrit et relit. L'option `-A1` de `grep` affiche aussi la ligne
qui suit chaque ligne trouvée :

```bash
grep -A1 provider .terraform.lock.hcl
```

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.8.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.9.0"
```

Ouvrez `versions.tf` : quelle contrainte laisse passer random 3.8.1 ?

**Réponse :** `version = "~> 3.8"`. Elle accepte toute version 3.8 ou plus,
tant que la majeure reste 3. Le lock file, lui, a retenu 3.8.1 : c'est lui qui
décide de la version installée, pas la contrainte.

Reste le module. Quel tag `main.tf` demande-t-il ?

```bash
grep ref= main.tf
```

**Réponse :**

```text
  source = "git::file:///…/cours/montage.git?ref=v1.0.0"
```

Le chemin complet dépend de votre poste. `?ref=` désigne le tag Git. Ce que
`main.tf` demande n'est pas forcément ce qui est installé : la version
installée se lit dans `.terraform/modules/modules.json`.

```bash
cat .terraform/modules/modules.json
```

Extrait :

```text
{"Key":"montage","Source":"git::file:///…/cours/montage.git?ref=v1.0.0","Dir":".terraform/modules/montage"}
```

## 📚 2. Monter le provider seul, sur le témoin

Avant de toucher à un environnement, on garde une photo de son state.
`terraform state pull` affiche le state courant, et `>` l'écrit dans un
fichier. À vous : gardez une photo du state de `qualif` dans le dossier
`photos/`.

**Réponse :**

```bash
mkdir photos
terraform state pull > photos/avant-provider.tfstate
```

Notez maintenant l'accessor du montage géré par le module. Vault en donne un
neuf à chaque création d'un montage : s'il ne change pas, le montage n'a pas
été recréé.

```bash
terraform state show module.montage.vault_mount.this
```

Extrait :

```text
resource "vault_mount" "this" {
    accessor                     = "kv_e49abd58"
```

Votre accessor sera différent de celui-ci : notez le vôtre, il servira de
preuve. Dans `versions.tf`, passez le provider Vault de `5.9.0` à `5.10.0`,
puis lancez un plan :

```bash
terraform plan
```

```text
Error: Inconsistent dependency lock file

The following dependency selections recorded in the lock file are
inconsistent with the current configuration:
  - provider registry.terraform.io/hashicorp/vault: locked version selection 5.9.0 doesn't match the updated version constraints "5.10.0"

To update the locked dependency selections to match a changed configuration,
run:
  terraform init -upgrade
```

Le lock file retient 5.9.0, la configuration en demande 5.10.0 : Terraform
refuse de continuer. `init -upgrade` choisit de nouvelles versions et réécrit le
lock file. Prédisez : quelles versions vont changer ?

```bash
terraform init -upgrade
grep -A1 provider .terraform.lock.hcl
```

**Réponse :**

```text
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
- Installing hashicorp/vault v5.10.0...
- Installed hashicorp/vault v5.10.0 (signed by HashiCorp)
```

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.9.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.10.0"
```

Les deux. `-upgrade` reprend **tous** les providers et prend pour chacun la
version la plus récente que sa contrainte accepte. `~> 3.8` accepte 3.9.1 :
random est monté alors que vous ne le visiez pas. La version obtenue dépend du
jour de l'essai : c'est la plus récente publiée ce jour-là. Deux changements à la fois,
c'est deux causes possibles au premier problème.

À vous : faites revenir random à 3.8.1 en ne changeant que `versions.tf`, puis
relancez `terraform init -upgrade` et relisez le lock file.

**Réponse :** épinglez random sur sa version exacte, `version = "3.8.1"`.
`init -upgrade` ne peut plus choisir que celle-là :

```text
- Finding hashicorp/random versions matching "3.8.1"...
- Installing hashicorp/random v3.8.1...
```

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.8.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.10.0"
```

Prédisez : le lock file de `prod` a-t-il changé ?

```bash
grep -A1 provider ../prod/.terraform.lock.hcl
```

**Réponse :**

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.8.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.9.0"
```

Non. Chaque racine a son propre lock file. `prod` ne bougera que quand vous le
déciderez.

## 📚 3. Lire le plan après la montée

Le CHANGELOG du provider Vault annonce pour 5.10.0, entre autres :

```text
* `vault_policy`: Added `allow_overwrite` to optionally prevent overwriting Vault policies.
* `resource/vault_token`: Added deprecation warning to guide users toward the new ephemeral `vault_token` resource for better security and batch token support.
```

Le schéma de `vault_policy` gagne un attribut, et `vault_token` devient
déconseillé. Prédisez ce que le plan va dire :

```bash
terraform plan
```

**Réponse :**

Extrait :

```text
No changes. Your infrastructure matches the configuration.

Warning: Deprecated Resource

  with vault_token.lecture,
  on main.tf line 10, in resource "vault_token" "lecture":
  10: resource "vault_token" "lecture" {

The vault_token resource is maintained for legacy persistence; for better
security and batch token support, use ephemeral "vault_token" instead.
```

Question : quelle ligne du CHANGELOG le plan répète-t-il ? Laquelle n'y
apparaît pas, et pourquoi ?

**Réponse :** le plan répète la dépréciation de `vault_token`. Il ne dit rien de
`allow_overwrite` : la `vault_policy` du module ne pose pas cet attribut, donc
aucun objet ne change.

Appliquez, puis relisez le montage. Le plan étant vide, Terraform ne demande
pas de confirmation :

```bash
terraform apply
terraform state show module.montage.vault_mount.this
```

Extrait :

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

```text
resource "vault_mount" "this" {
    accessor                     = "kv_e49abd58"
    allowed_managed_keys         = []
    allowed_response_headers     = []
```

Même accessor : le montage n'a pas été recréé. Le state, lui, a gagné des
attributs vides, comme `allowed_managed_keys` : l'apply l'a réécrit avec le
schéma de la nouvelle version du provider.

## 📚 4. Monter le module d'un tag

Un cycle à la fois : le provider est monté sur le témoin, c'est maintenant le
tour du module. Dans `main.tf`, passez le tag de `v1.0.0` à `v2.0.0`, puis
lancez un plan :

```bash
terraform plan
```

```text
Error: Module source has changed

  on main.tf line 2, in module "montage":
   2:   source = "git::file:///…/cours/montage.git?ref=v2.0.0"

The source address was changed since this module was installed. Run
"terraform init" to install all modules required by this configuration.
```

Le module installé n'est plus celui que `main.tf` demande. Installez-le :

```bash
terraform init
```

Fin de la sortie :

```text
Error: Unsupported argument

  on main.tf line 3, in module "montage":
   3:   nom    = "cours-qualif"

An argument named "nom" is not expected here.
```

Le tag v2.0.0 change l'interface du module. Avant de corriger l'appel, lisez ce
qui a changé entre les deux tags. `git -C` lance la commande dans le dépôt
indiqué, `diff` compare deux tags :

```bash
git -C ../montage.git diff v1.0.0 v2.0.0
```

Extrait :

```text
-variable "nom" {
+variable "chemin" {
   type = string
 }

+variable "proprietaire" {
+  type        = string
+  description = "Équipe propriétaire, affichée dans la description du montage."
+}
+
 resource "vault_mount" "this" {
-  path = var.nom
-  type = "kv-v2"
+  path        = var.chemin
+  type        = "kv-v2"
+  description = "Montage de ${var.proprietaire}"
 }
```

```text
-output "politique" {
+output "nom_politique" {
   value = vault_policy.lecture.name
 }
```

Question : quels changements de l'appel ce tag impose-t-il ?

**Réponse :** trois. L'argument `nom` devient `chemin`. Un argument obligatoire
apparaît, `proprietaire`, sans valeur par défaut. La sortie `politique` devient
`nom_politique`, et `main.tf` la lit pour le jeton.

À vous : dans l'appel du module, remplacez `nom` par `chemin`, avec la même
valeur, et ajoutez `proprietaire = "equipe-cours"`. Relancez `terraform init`,
puis vérifiez dans `.terraform/modules/modules.json` le tag installé.

**Réponse :** `init` se termine sans erreur, et `modules.json` porte
`?ref=v2.0.0`. Lancez maintenant un plan :

```bash
terraform plan
```

```text
Error: Unsupported attribute

  on main.tf line 13, in resource "vault_token" "lecture":
  13:   policies     = [module.montage.politique]
    ├────────────────
    │ module.montage is object with 1 attribute "nom_politique"

This object does not have an attribute named "politique".
```

`init` ne lit que l'appel du module. Le plan, lui, lit aussi ce qui utilise ses
sorties. À vous : corrigez la référence à la sortie dans `main.tf`.

**Réponse :** `module.montage.nom_politique`. Prédisez ensuite : le plan va-t-il
recréer le montage ?

```bash
terraform plan
```

**Réponse :**

Extrait :

```text
  # module.montage.vault_mount.this will be updated in-place
  ~ resource "vault_mount" "this" {
      + description                  = "Montage de equipe-cours"
        id                           = "cours-qualif"

Plan: 0 to add, 1 to change, 0 to destroy.
```

Non : une mise à jour en place. Le chemin du montage est le même, seule sa
description change, et Vault sait la changer sans recréer le montage.
Appliquez, en répondant `yes`, puis relisez le montage :

```bash
terraform apply
terraform state show module.montage.vault_mount.this
```

Extrait :

```text
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
```

L'`accessor` est celui que vous avez noté à l'étape 2 : le montage n'a pas été
recréé.

## 📚 5. Photographier avant de muter

Le témoin est validé. Avant de toucher à `prod`, même geste qu'à l'étape 2 :
passez dans `prod` (`cd ../prod`) et gardez une photo de son state dans
`photos/avant-montee.tfstate`. Puis affichez le début de la photo :

```bash
head -5 photos/avant-montee.tfstate
```

Extrait :

```text
  "terraform_version": "1.17.3",
  "serial": 5,
  "lineage": "72d5286d-290e-13de-7e40-87b7fe331342",
```

Le `lineage` identifie ce state depuis sa création, le `serial` augmente à
chaque écriture. Cette photo permet de revenir en arrière si la montée tourne
mal. Le lab `state-backup-restore-state` montre comment la remettre en place.

## 📚 6. Promouvoir

Promouvoir, c'est reproduire sur `prod` exactement ce qui a été validé sur le
témoin. Le lock file du témoin porte les versions validées : copiez-le, avec
`versions.tf`.

```bash
cp ../qualif/versions.tf ../qualif/.terraform.lock.hcl .
```

Prédisez : faut-il `init -upgrade`, ou `init` suffit-il ?

**Réponse :** `init` suffit, et c'est lui qu'il faut. Il installe ce que le
lock file retient, sans rien choisir de nouveau :

```bash
terraform init
```

Extrait :

```text
- Reusing version 5.10.0 of hashicorp/vault from the dependency lock file
- Reusing version 3.8.1 of hashicorp/random from the dependency lock file
- Installing hashicorp/vault v5.10.0...
```

À vous : montez le module de `prod` au tag `v2.0.0`, comme à l'étape 4. Relisez
le plan, puis appliquez, et comparez le début du state avec la photo.

**Réponse :** dans `main.tf`, `?ref=v2.0.0`, `chemin = "cours-prod"`,
`proprietaire = "equipe-cours"` et `module.montage.nom_politique`, puis
`terraform init`, `terraform plan`, qui modifie la description en place, et
`terraform apply`.

```bash
head -5 terraform.tfstate
```

```text
  "terraform_version": "1.17.3",
  "serial": 7,
  "lineage": "72d5286d-290e-13de-7e40-87b7fe331342",
```

Même lineage, serial plus grand : c'est le même state, qui a avancé depuis la
photo.

## 📚 7. Revenir à l'ancien binaire

Un collègue a gardé Terraform 1.16 sur son poste. Il lance un plan sur `prod`,
dont le state vient d'être écrit par 1.17.3. Prédisez sa réponse :

```bash
../../ancien/terraform version
../../ancien/terraform plan
```

**Réponse :**

```text
Terraform v1.16.7
```

```text
No changes. Your infrastructure matches the configuration.
```

L'ancien binaire accepte ce state sans un mot. Faites comme le collègue :
appliquez avec lui, puis relisez le début du state.

```bash
../../ancien/terraform apply
head -5 terraform.tfstate
```

Extrait :

```text
  "terraform_version": "1.16.7",
  "serial": 7,
  "lineage": "72d5286d-290e-13de-7e40-87b7fe331342",
```

Le state porte maintenant la version 1.16.7. Rien n'a empêché le retour en
arrière : c'est la configuration qui doit le refuser. Le bloc `terraform`
accepte une contrainte sur la version du binaire. Ajoutez dans le bloc
`terraform` de `versions.tf`, en complétant :

```hcl
  required_version = "_____"
```

Choisissez une contrainte qui accepte 1.17.3 et refuse 1.16.7, puis relancez
l'ancien binaire. `echo $?` affiche le code de sortie de la commande
précédente : 0 si elle a réussi, autre chose si elle a échoué.

```bash
../../ancien/terraform plan
echo $?
```

**Réponse :** par exemple `">= 1.17.0"`, qui accepte 1.17.3 et toute version plus
récente.

```text
Error: Unsupported Terraform Core version

  on versions.tf line 2, in terraform:
   2:   required_version = ">= 1.17.0"

This configuration does not support Terraform version 1.16.7. To proceed,
either choose another supported Terraform version or update this version
constraint. Version constraints are normally set for good reason, so updating
the constraint may lead to other errors or unexpected behavior.
```

```text
1
```

L'ancien binaire est refusé avant de lire le state. `terraform plan`, avec
1.17.3, répond toujours `No changes`. Sur un vrai projet, la contrainte se pose
dans le témoin et se promeut avec le reste.

## 📚 8. Nettoyer

Retirez les objets du cours, dans chaque racine. `apply -destroy` calcule un
plan qui retire tout ce que le state gère ; répondez `yes` :

```bash
terraform apply -destroy
cd ../qualif
terraform apply -destroy
```

Fin de chaque sortie :

```text
Apply complete! Resources: 0 added, 0 changed, 4 destroyed.
```

Puis retirez le dossier du cours, avec son dépôt. Git a créé dans
`cours/montage.git` des fichiers en lecture seule : `-f` les retire aussi, sans
demander une confirmation pour chacun.

```bash
cd ../..
rm -rf cours
```

`dev`, `preprod` et `ancien` restent : ce sont ceux du challenge.

## 🎯 Le challenge

Suivez l'énoncé (`dsoxlab challenge`). Quand vous avez fini, lancez
`dsoxlab check environments-upgrade-compatibility`.

## Dépannage

| Symptôme | Cause | Que faire |
|---|---|---|
| `Inconsistent dependency lock file` | la contrainte d'un provider ne correspond plus au lock file | `terraform init -upgrade`, après avoir épinglé ce qui ne doit pas bouger |
| un provider que vous ne visiez pas a changé de version | `init -upgrade` reprend tous les providers | épinglez sa version exacte, relancez `init -upgrade` |
| `Module source has changed` | le tag a changé depuis le dernier `init` | `terraform init` |
| `Unsupported argument` après un changement de tag | l'interface du module a changé | `git diff` entre les deux tags, puis corrigez l'appel |
| `Unsupported Terraform Core version` | le binaire ne satisfait pas `required_version` | utilisez Terraform 1.17 |
