# Lire un plan avant de l'appliquer

La leçon déroule le cycle `init`, `plan`, `apply`, `destroy` quand tout
marche. Ce cours vous fait lire un plan qui annonce deux sortes de changement :
un objet modifié en place, un autre détruit puis recréé. Vous enregistrez ce
plan, vous le relisez, vous retrouvez ses actions en JSON, puis vous
l'appliquez tel quel. L'apply échoue en route, et vous regardez ce qui reste.

Deux exercices plus courts suivent : un `apply` sans personne pour répondre
`yes`, et un fichier supprimé hors de Terraform, que l'on veut seulement
enregistrer avec `-refresh-only`.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec un
fichier d'horaires et une date de relecture. Le challenge porte sur une autre
configuration, que vous traiterez seul, à la fin.

Page associée : [Le workflow Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-terraform-workflow
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours : sortez-en tout de suite.

```bash
cd ~
```

Les identifiants affichés changent à chaque création : les vôtres seront
différents.

## 🔎 Exercice 1 : lire un plan, l'enregistrer, l'appliquer

### Préparer l'essai

Créez le répertoire d'essai et placez-vous dedans :

```bash
mkdir essai-horaires
cd essai-horaires
```

Créez aussi un dossier `archives`, puis retirez-vous le droit d'y écrire.
Un dossier d'archives où l'on n'a pas le droit d'écrire, cela se rencontre ;
il servira plus loin.

```bash
mkdir archives
chmod 555 archives
ls -l
```

```text
dr-xr-xr-x 2 ... archives
```

Ouvrez un fichier `main.tf` dans votre éditeur (`vim main.tf` ou
`nano main.tf`) et écrivez-y ce contenu :

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }
}

resource "local_file" "horaires" {
  filename = "horaires.txt"
  content  = "Ouvert du lundi au vendredi, de 9 h à 18 h\n"
}

resource "time_offset" "relecture" {
  offset_days = 30
}
```

Deux ressources : `local_file.horaires` écrit un fichier d'horaires, et
`time_offset.relecture` calcule la date à laquelle relire ces horaires, 30
jours plus tard.

### Poser l'état de départ

```bash
terraform init
terraform apply
```

L'apply affiche le plan, `Plan: 2 to add, 0 to change, 0 to destroy.`, puis
attend votre réponse. Tapez `yes`.

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

**À vous** : vérifiez avec `ls` et `cat horaires.txt` que le fichier existe,
puis listez ce que Terraform suit avec `terraform state list`. Vous devez y
voir les deux adresses.

### Changer deux valeurs et prédire

Dans `main.tf`, faites deux retouches :

- `offset_days` passe de `30` à `60` ;
- `filename` passe de `"horaires.txt"` à `"archives/horaires.txt"`.

Avant de lancer quoi que ce soit, prédisez la ligne `Plan:` : combien d'objets
ajoutés, modifiés, détruits ? Puis lancez le plan :

```bash
terraform plan
```

Extrait de la sortie, les lignes d'empreintes `content_*` retirées. Les valeurs
entre chevrons remplacent des dates qui dépendent du jour où vous jouez le lab :

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place
-/+ destroy and then create replacement

Terraform will perform the following actions:

  # local_file.horaires must be replaced
-/+ resource "local_file" "horaires" {
      ~ filename             = "horaires.txt" -> "archives/horaires.txt" # forces replacement
      ~ id                   = "dc6a37a4..." -> (known after apply)
        # (3 unchanged attributes hidden)
    }

  # time_offset.relecture will be updated in-place
  ~ resource "time_offset" "relecture" {
        id           = "<date de création>"
      ~ offset_days  = 30 -> 60
      ~ rfc3339      = "<création + 30 jours>" -> "<création + 60 jours>"
        # (...)
    }

Plan: 1 to add, 1 to change, 1 to destroy.
```

Le plan sépare clairement les deux cas :

- `~` et `will be updated in-place` : la date de relecture reste le même
  objet, avec le même `id`. Seules des valeurs changent ;
- `-/+` et `must be replaced` : le fichier ne sera pas déplacé. L'ancien est
  supprimé, un nouveau est créé. Son futur `id` est inconnu,
  `(known after apply)`.

Un remplacement compte deux fois dans la ligne `Plan:` : une fois dans
`to add`, une fois dans `to destroy`.

**À vous** : quel argument a provoqué le remplacement ? Cherchez la mention
`# forces replacement` dans votre sortie.

### Enregistrer le plan et le relire

Un plan affiché à l'écran n'engage à rien : l'apply suivant recalcule le sien.
Pour appliquer exactement ce que vous avez lu, enregistrez-le dans un fichier :

```bash
terraform plan -out=changement.tfplan
```

```text
Saved the plan to: changement.tfplan

To perform exactly these actions, run the following command to apply:
    terraform apply "changement.tfplan"
```

Le fichier n'est pas lisible tel quel. `terraform show` le relit :

```bash
terraform show changement.tfplan
```

Vous retrouvez le même plan, jusqu'à la ligne
`Plan: 1 to add, 1 to change, 1 to destroy.`

### Retrouver les actions en JSON

Le même plan se convertit en JSON, la forme que lit un programme :

```bash
terraform show -json changement.tfplan > changement.json
jq '.resource_changes[] | .address, .change.actions' changement.json
```

```text
"local_file.horaires"
[
  "delete",
  "create"
]
"time_offset.relecture"
[
  "update"
]
```

Chaque ressource touchée porte un champ `actions` :

- `["update"]` : modification en place, le `~` du plan ;
- `["delete", "create"]` : remplacement, le `-/+` du plan. Avec
  `create_before_destroy`, l'ordre s'inverse, `["create", "delete"]`, mais
  c'est toujours un remplacement.

### Appliquer le plan enregistré

**À vous** : avant de lancer la commande, rappelez-vous les droits du dossier
`archives`. Que va-t-il arriver au fichier d'horaires ?

```bash
terraform apply changement.tfplan
```

L'apply ne pose pas de question : le plan a déjà été relu. Extrait de la
sortie :

```text
local_file.horaires: Destroying... [id=dc6a37a4...]
local_file.horaires: Destruction complete after 0s
local_file.horaires: Creating...
time_offset.relecture: Modifying... [id=<date de création>]
time_offset.relecture: Modifications complete after 0s [id=<date de création>]

│ Error: Create local file error
│ +Original Error: open archives/horaires.txt: permission denied
```

L'ordre des lignes `Creating` et `Modifying` peut varier d'une fois à l'autre :
Terraform traite les deux ressources en même temps. La suppression, elle, vient
toujours avant la création.

Regardez ce qui reste :

```bash
ls
ls archives
terraform state list
```

```text
archives
changement.json
changement.tfplan
main.tf
terraform.tfstate
terraform.tfstate.backup

time_offset.relecture
```

L'ancien fichier a été supprimé, le nouveau n'a pas pu être écrit : il n'y a
plus de fichier d'horaires du tout. La date de relecture, elle, est passée à 60
jours. Un `apply` n'est pas tout ou rien : ce qui a réussi reste fait, et le
state le garde.

### Corriger et relancer

Rendez-vous le droit d'écrire dans `archives` :

```bash
chmod 755 archives
```

**À vous** : prédisez ce que va répondre Terraform si vous relancez le même
plan enregistré, puis essayez :

```bash
terraform apply changement.tfplan
```

```text
│ Error: Saved plan is stale
│
│ The given plan file can no longer be applied because the state was changed
│ by another operation after the plan was created.
```

Le plan a été calculé sur un state qui n'existe plus : Terraform refuse de
l'appliquer. Faites un nouveau plan, puis appliquez-le :

```bash
terraform plan -out=changement.tfplan
terraform apply changement.tfplan
ls archives
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
...
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

horaires.txt
```

Le nouveau plan ne propose plus que la création du fichier : la date est déjà
à jour. Après un apply en échec, on ne nettoie pas à la main : on corrige la
cause, on refait un plan, et le state sait où reprendre.

## 🤖 Exercice 2 : un apply sans personne pour répondre

Sans plan enregistré ni `-auto-approve`, `terraform apply` affiche le plan puis
attend que quelqu'un tape `yes`. Dans une CI ou un script, personne ne répond.

Dans `main.tf`, passez `offset_days` de `60` à `90`. Lancez ensuite l'apply en
lui donnant une entrée vide, comme le fait une CI :

```bash
terraform apply < /dev/null
```

```text
Plan: 0 to add, 1 to change, 0 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value:
│ Error: error asking for approval: EOF
```

`EOF` veut dire que l'entrée s'est terminée sans réponse. Terraform s'arrête en
erreur, avec le code de sortie 1, et ne change rien.

**À vous** : relancez `terraform apply` et répondez `non` au clavier.
Terraform affiche `Apply cancelled.` : toute autre réponse que `yes` annule.
Vérifiez que rien n'a changé :

```bash
terraform state show time_offset.relecture
```

La ligne `offset_days` vaut toujours `60`. Relancez `terraform apply`, répondez
`yes` cette fois, et vérifiez que la valeur est passée à `90`.

Dans un script, n'envoyez jamais un `yes` automatique : il approuve un plan que
personne n'a lu. Enregistrez le plan, relisez-le, puis appliquez ce fichier,
comme dans l'exercice 1.

## 🔍 Exercice 3 : enregistrer une suppression sans la corriger

Supprimez à la main le fichier que Terraform gère :

```bash
rm archives/horaires.txt
```

Un `plan` normal proposerait de recréer le fichier. Parfois, vous voulez
seulement que Terraform prenne acte de la réalité, par exemple pour un objet
supprimé volontairement. C'est le rôle de `-refresh-only` :

```bash
terraform plan -refresh-only
```

```text
  # local_file.horaires has been deleted
  - resource "local_file" "horaires" {
...
This is a refresh-only plan, so Terraform will not take any actions to undo
these.
```

Le plan constate la suppression et ne propose aucune action pour la défaire.

**À vous** : appliquez-le avec `terraform apply -refresh-only` (répondez
`yes`), puis lancez `terraform state list` et `terraform plan`.

```text
time_offset.relecture

  # local_file.horaires will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`local_file.horaires` a quitté le state : Terraform a enregistré la
suppression sans rien toucher. Mais le fichier est toujours décrit dans le
code, donc le plan suivant propose de le créer. `-refresh-only` met le state à
jour, il ne change pas ce que vous avez déclaré. Pour que le fichier
disparaisse pour de bon, il faut aussi retirer son bloc du code.

## 🧹 Nettoyage

Détruisez ce qui reste, en répondant `yes` :

```bash
terraform destroy
```

```text
Destroy complete! Resources: 1 destroyed.
```

`destroy` retire les ressources, pas le répertoire d'essai : le dossier
`archives`, les fichiers de plan et de state y sont encore. Supprimez le
répertoire entier :

```bash
cd ~
rm -r essai-horaires
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-terraform-workflow
dsoxlab check getting-started-terraform-workflow
```

```text
╭─ Résultat : getting-started-terraform-workflow ─╮
│  0 / 100 pts                                    │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests                │
╰─────────────────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : changer une variable dont dépendent cinq ressources,
enregistrer le plan, classer chaque ressource touchée entre modification en
place et remplacement, puis appliquer ce plan-là.

```bash
dsoxlab run getting-started-terraform-workflow
dsoxlab challenge getting-started-terraform-workflow
```
