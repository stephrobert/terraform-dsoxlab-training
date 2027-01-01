# Le piège de count = 0, self après la création, un check qui ne bloque jamais

La leçon présente les quatre niveaux de validation : `validation`,
`precondition`, `postcondition` et bloc `check`. Ce cours vous les fait écrire
un par un et vous fait constater ce que chacun arrête, ou n'arrête pas : une
`precondition` muette quand il n'y a aucune instance, une validation qui lit une
autre variable, un `terraform validate` qui ne juge aucune valeur, une
`postcondition` qui lit `self`, la `precondition` d'un output, et un bloc
`check` qui rend un plan « jamais à jour ».

Vous travaillez dans deux répertoires d'essai de votre dossier personnel, avec
des réplicas, une zone, un port et un tirage au sort. Le challenge porte sur
d'autres variables et d'autres ressources : vous l'écrirez seul, à la fin.

Page associée : [Les conditions personnalisées](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/custom-conditions/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-validation-check-preconditions
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les exemples utilisent `terraform_data` et les
providers `random` et `local`, qui ne créent que des valeurs et des fichiers
sur votre disque.

## 🕳️ Exercice 1 : une precondition muette à zéro instance

Une `precondition` se vérifie pour chaque instance d'une ressource. Cet
exercice montre ce qu'il se passe quand il n'y en a aucune. Créez le
répertoire d'essai et son fichier :

```bash
mkdir -p ~/essai-garde && cd ~/essai-garde
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 1
}

variable "zone" {
  type    = string
  default = ""
}

resource "terraform_data" "replica" {
  count = var.replicas
  input = "replica-${count.index}"

  lifecycle {
    precondition {
      condition     = var.zone != ""
      error_message = "La zone doit être renseignée."
    }
  }
}
EOF
terraform init -input=false
```

La dernière ligne utile de l'`init` :

```text
Terraform has been successfully initialized!
```

Avec un réplica et une zone vide, le plan est refusé :

```bash
terraform plan -input=false
```

```text
Planning failed. Terraform encountered an error while generating this plan.

│ Error: Resource precondition failed
│
│   on main.tf line 17, in resource "terraform_data" "replica":
│   17:       condition     = var.zone != ""
│     ├────────────────
│     │ var.zone is ""
│
│ La zone doit être renseignée.
```

Demandez zéro réplica, la zone toujours vide :

```bash
terraform plan -input=false -var replicas=0
```

```text
No changes. Your infrastructure matches the configuration.
```

Le plan passe : sans instance, la règle n'est vérifiée nulle part. Une règle
qui porte sur une entrée, et qui doit tenir quel que soit le nombre
d'instances, va dans la `validation` de la variable.

Ouvrez `main.tf` dans votre éditeur. Supprimez le bloc `lifecycle` de la
ressource, et placez ses deux lignes `condition` et `error_message` dans un
bloc `validation` de la variable `zone`, sous `default`. Relancez le même plan :

```bash
terraform plan -input=false -var replicas=0
```

```text
│ Error: Invalid value for variable
│
│   on main.tf line 6:
│    6: variable "zone" {
│     ├────────────────
│     │ var.zone is ""
│
│ La zone doit être renseignée.
│
│ This was checked by the validation rule at main.tf:10,3-13.
```

À zéro réplica, la zone vide est maintenant refusée. Le numéro de ligne dépend
de votre fichier. Vérifiez qu'une zone renseignée passe :

```bash
terraform plan -input=false -var replicas=0 -var zone=eu
```

```text
No changes. Your infrastructure matches the configuration.
```

## 🔗 Exercice 2 : une validation qui lit une autre variable

Une validation peut comparer sa variable à une autre : c'est une validation
croisée. Le nombre de réplicas ne doit pas dépasser un maximum, lui-même
réglable.

Créez un fichier `limites.tf` qui déclare une variable `replicas_max`, de type
`number`, valeur par défaut `3`. Puis ajoutez à la variable `replicas` de
`main.tf` ce bloc, et complétez la condition :

```hcl
  validation {
    condition     = ___
    error_message = "${var.replicas} réplicas demandés, le maximum est ${var.replicas_max}."
  }
```

Avant de lancer la commande, prévoyez : `-var replicas=5` est-il refusé ? Et si
vous ajoutez `-var replicas_max=8` ?

```bash
terraform plan -input=false -var zone=eu -var replicas=5
```

<details>
<summary>La condition et la sortie</summary>

La condition est `var.replicas <= var.replicas_max`.

```text
│ Error: Invalid value for variable
│
│   on main.tf line 1:
│    1: variable "replicas" {
│     ├────────────────
│     │ var.replicas is 5
│     │ var.replicas_max is 3
│
│ 5 réplicas demandés, le maximum est 3.
```

Terraform affiche les deux valeurs que la condition a lues. Avec
`-var replicas_max=8` en plus, le plan passe et annonce
`Plan: 5 to add, 0 to change, 0 to destroy.`

</details>

Passez maintenant la valeur par défaut de `replicas` à `5` dans `main.tf`. La
règle est violée sans aucun `-var`. Avant de lancer `terraform validate -json`,
prévoyez : que vaut `valid` ?

```bash
terraform validate -json
```

```text
{
  "format_version": "1.0",
  "valid": true,
  "error_count": 0,
  "warning_count": 0,
  "diagnostics": []
}
```

`validate` contrôle la syntaxe et les types. Il ne juge aucune valeur, pas même
une valeur par défaut écrite dans le fichier. Le plan, lui, refuse :

```bash
terraform plan -input=false -var zone=eu
```

```text
│ 5 réplicas demandés, le maximum est 3.
```

Un `validate` vert ne dit donc rien des règles de vos variables. Remettez la
valeur par défaut de `replicas` à `1`.

## 💬 Exercice 3 : deux règles, un message par règle

Une variable peut porter plusieurs blocs `validation`, chacun avec son message.
Créez `port.tf` avec une variable `port` et sa première règle :

```hcl
variable "port" {
  type    = number
  default = 8080

  validation {
    condition     = var.port >= 1024
    error_message = "Le port ${var.port} est privilégié : choisissez 1024 ou plus."
  }
}
```

Ajoutez vous-même un second bloc `validation` : le port doit être un entier,
avec le message `Le port doit être un entier, pas ${var.port}.` La fonction
`floor()` arrondit un nombre à l'entier inférieur.

Prévoyez combien d'erreurs affiche chacun de ces trois plans : port `80`, port
`80.5`, port `8080.5`.

```bash
terraform plan -input=false -var zone=eu -var port=80.5
```

<details>
<summary>La règle et les sorties</summary>

La condition est `floor(var.port) == var.port`. Pour `80.5`, les deux règles
sont violées :

```text
│ Error: Invalid value for variable
│ Le port 80.5 est privilégié : choisissez 1024 ou plus.
│ This was checked by the validation rule at port.tf:5,3-13.

│ Error: Invalid value for variable
│ Le port doit être un entier, pas 80.5.
│ This was checked by the validation rule at port.tf:10,3-13.
```

Le port `80` n'affiche que la première erreur, et `8080.5` que la seconde.
Terraform évalue toutes les règles et affiche une erreur par règle violée. Une
seule condition qui testerait tout n'aurait qu'un message, sans dire ce qui
cloche.

</details>

## 🎲 Exercice 4 : une postcondition lit self

Une `postcondition` se vérifie après la création, sur l'objet créé, que
Terraform nomme `self`. Elle sert pour une valeur qu'on ne connaît qu'une fois
la ressource créée : ici le résultat d'un tirage au sort. Avec une graine
(`seed`), le tirage donne toujours le même nombre.

```bash
mkdir -p ~/essai-tirage && cd ~/essai-tirage
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
  }
}

resource "random_integer" "tirage" {
  min  = 1
  max  = 100
  seed = "lundi"

  lifecycle {
    postcondition {
      condition     = self.result % 2 == 0
      error_message = "Le tirage ${self.result} est impair."
    }
  }
}
EOF
terraform init -input=false
terraform apply -auto-approve -input=false
```

La fin de l'apply :

```text
random_integer.tirage: Creating...
random_integer.tirage: Creation complete after 0s [id=37]

│ Error: Resource postcondition failed
│
│   on main.tf line 17, in resource "random_integer" "tirage":
│   17:       condition     = self.result % 2 == 0
│     ├────────────────
│     │ self.result is 37
│
│ Le tirage 37 est impair.
```

L'apply échoue. La ressource a pourtant été créée. Est-elle dans le state ?

```bash
terraform state list
```

```text
random_integer.tirage
```

Oui : une `postcondition` ne défait pas ce qui vient d'être créé. Elle arrête
l'apply, et marque le résultat comme refusé. Dans `main.tf`, changez la graine
en `mercredi`, puis relancez l'apply. Lisez dans la sortie ce que Terraform fait
du tirage 37 et le nouveau tirage.

```text
  ~ seed   = "lundi" -> "mercredi" # forces replacement
random_integer.tirage: Destroying... [id=37]
random_integer.tirage: Creation complete after 0s [id=80]
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

Changer la graine remplace la ressource, et 80 est pair. Dernier essai : dans
`main.tf`, remplacez le mot `postcondition` par `precondition`, puis lancez
`terraform validate`. Lisez l'erreur : elle dit dans quels blocs `self` est
permis.

```text
│ Error: Invalid "self" reference
│
│   on main.tf line 17, in resource "random_integer" "tirage":
│   17:       condition     = self.result % 2 == 0
│
│ The "self" object is not available in this context. This object can be used
│ only in resource provisioner, connection, and postcondition blocks.
```

Avant la création, l'objet n'existe pas encore : une `precondition` ne peut pas
lire `self`. Remettez `postcondition`.

## 📤 Exercice 5 : la precondition d'un output

Un `output` peut porter une `precondition` : elle refuse de publier une valeur
qui ne respecte pas une règle. Créez `sorties.tf` : une variable `seuil` de type
`number`, valeur par défaut `50`, et un output `tirage` qui publie
`random_integer.tirage.result`. Dans l'output, ajoutez un bloc `precondition` :
le tirage doit être supérieur ou égal au seuil, avec le message
`Tirage ${random_integer.tirage.result} sous le seuil ${var.seuil}.`

Appliquez. La sortie doit se terminer par :

```text
Outputs:

tirage = 80
```

Prévoyez le résultat d'un plan avec `-var seuil=90`, puis lancez-le :

```bash
terraform plan -input=false -var seuil=90
```

<details>
<summary>Le bloc et la sortie</summary>

```hcl
output "tirage" {
  value = random_integer.tirage.result

  precondition {
    condition     = random_integer.tirage.result >= var.seuil
    error_message = "Tirage ${random_integer.tirage.result} sous le seuil ${var.seuil}."
  }
}
```

```text
│ Error: Module output value precondition failed
│
│   on sorties.tf line 10, in output "tirage":
│   10:     condition     = random_integer.tirage.result >= var.seuil
│     ├────────────────
│     │ random_integer.tirage.result is 80
│     │ var.seuil is 90
│
│ Tirage 80 sous le seuil 90.
```

Le plan est refusé. Le tirage, lui, n'a pas bougé : la règle porte sur ce que
le module publie, pas sur la ressource.

</details>

## 🩺 Exercice 6 : un check avertit, et le plan n'est jamais à jour

Un bloc `check` surveille sans bloquer. Celui-ci vérifie qu'un rapport de
sauvegarde existe et n'est pas vide, en le lisant avec un data source placé dans
le `check`. Créez `sante.tf` :

```hcl
check "rapport_present" {
  data "local_file" "rapport" {
    filename = "${path.module}/rapport.txt"
  }

  assert {
    condition     = length(data.local_file.rapport.content) > 0
    error_message = "Le rapport est vide."
  }
}
```

Le data source vient du provider `local`. Ajoutez-le dans `required_providers`,
écrit comme `random`, source `hashicorp/local`, version `2.9.1`. Puis relancez
`terraform init -input=false` et appliquez, alors que `rapport.txt` n'existe
pas :

```bash
terraform apply -auto-approve -input=false
```

```text
│ Warning: Read local file data source error
│
│   with data.local_file.rapport,
│   on sante.tf line 2, in check "rapport_present":
│    2:   data "local_file" "rapport" {
│
│ The file at given path cannot be read.

Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

Hors d'un `check`, ce data source ferait échouer le plan. Dans un `check`, son
erreur devient un avertissement, et l'apply réussit. Le verdict des conditions
se lit dans le state, dans le tableau `checks` de `terraform show -json` :

```bash
terraform show -json | jq -c '.checks[] | [.address.kind, .status]'
```

```text
["check","fail"]
["output_value","pass"]
["resource","pass"]
```

Chaque ligne donne un niveau et son état : le `check` en échec, la
`precondition` de l'output et la `postcondition` de la ressource en succès. La
variable `seuil` n'a pas de `validation`, donc pas de ligne `var`.

Créez le rapport avec `echo "sauvegarde OK" > rapport.txt`, appliquez, et
relisez le tableau : le `check` passe en `pass`. Puis ouvrez `rapport.txt` dans
votre éditeur, effacez son contenu, enregistrez et appliquez encore : cette fois l'avertissement cite le message
de l'`assert`, et l'apply réussit quand même.

```text
│ Warning: Check block assertion failed
│     │ data.local_file.rapport.content is ""
│
│ Le rapport est vide.

Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

Remettez `sauvegarde OK` dans le rapport et appliquez. Tout est en place.
Une chaîne d'intégration demande souvent `terraform plan -detailed-exitcode`,
qui rend 0 quand il n'y a rien à faire et 2 quand il reste des changements.
Prévoyez le code, puis lancez le plan et lisez-le :

```bash
terraform plan -input=false -detailed-exitcode
echo $?
```

```text
 <= data "local_file" "rapport" {
Plan: 0 to add, 0 to change, 0 to destroy.
2
```

Le plan n'annonce aucun changement, et le code vaut pourtant 2. Le data source
d'un `check` est relu à chaque plan : le plan contient toujours cette lecture.
Pour le vérifier, renommez `sante.tf` en `sante.tf.off`, relancez les deux
commandes : le code tombe à 0. Remettez ensuite le nom `sante.tf`.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les deux répertoires
d'essai. Supprimez-les, puis comptez les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-garde ~/essai-tirage
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-validation-check-preconditions
dsoxlab check write-code-validation-check-preconditions
```

```text
╭─ Résultat : write-code-validation-check-preconditions ─╮
│  0 / 100 pts                                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests                       │
╰────────────────────────────────────────────────────────╯
```

0 sur 5 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : faire coexister les quatre niveaux dans une même
configuration, et prouver, sur du JSON et des codes retour, lequel arrête
l'opération et lequel se contente d'avertir.

```bash
dsoxlab run write-code-validation-check-preconditions
dsoxlab challenge write-code-validation-check-preconditions
```
