# Prévoir ce que rend une fonction, avant que le plan ne le dise

La leçon parcourt les familles de fonctions et la façon de les tester dans
`terraform console`. Ce cours vous fait prévoir le résultat de celles qui
piègent le plus : découper et dédupliquer une liste, lire une position hors
bornes ou une clé absente, fusionner des maps, arrondir. Vous alimenterez
ensuite un `for_each`, vous rendrez un template qui contient des `$` à garder,
vous appellerez une fonction du provider intégré `terraform`, et vous
neutraliserez une fonction qui change à chaque plan.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
des villes, des fiches d'accueil, des réglages et une livraison. Le challenge
porte sur d'autres valeurs, que vous composerez seul, à la fin.

Page associée : [Les fonctions Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fonctions-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-functions
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours.

## ✂️ Exercice 1 : découper et dédupliquer une liste

Ouvrez la console dans un répertoire vide :

```bash
mkdir -p ~/essai-console && cd ~/essai-console
terraform console
```

`split` découpe une chaîne sur un séparateur. Tapez :

```text
> split(",", "lyon,nantes,lyon")
tolist([
  "lyon",
  "nantes",
  "lyon",
])
```

La liste garde le doublon et l'ordre. Que rend `split` sur une chaîne vide ?
Prévoyez la longueur, puis vérifiez :

```text
> length(split(",", ""))
```

<details>
<summary>La réponse</summary>

```text
1
```

`split(",", "")` rend une liste qui contient une chaîne vide, pas une liste
vide. Une variable CSV laissée vide produit donc un élément, vide.

</details>

Deux fonctions retirent les doublons : `toset` et `distinct`. Tapez les deux
sur la même liste et comparez le type de résultat :

```text
> toset(split(",", "lyon,nantes,lyon"))
toset([
  "lyon",
  "nantes",
])
> distinct(split(",", "lyon,nantes,lyon"))
tolist([
  "lyon",
  "nantes",
])
```

`toset` rend un set, une collection sans ordre ni doublon. `distinct` rend une
liste, dans l'ordre de première apparition. Écrivez maintenant l'expression qui
rend les villes de `"nantes,lyon,nantes"` sans doublon et dans l'ordre
alphabétique, sous forme de liste. La fonction qui trie s'appelle `sort`.

<details>
<summary>L'expression et la réponse</summary>

```text
> sort(distinct(split(",", "nantes,lyon,nantes")))
tolist([
  "lyon",
  "nantes",
])
```

</details>

## 🎯 Exercice 2 : position, clé absente, fusion et arrondi

Restez dans la console. Une liste se lit par position avec `[i]` ou avec
`element()`. Sur une liste de trois éléments, prévoyez ce que rendent ces deux
expressions avec la position 4 :

```text
> ["a", "b", "c"][4]
> element(["a", "b", "c"], 4)
```

<details>
<summary>Les réponses</summary>

```text
> ["a", "b", "c"][4]
╷
│ Error: Invalid index
│
│   on <console-input> line 1:
│   (source code not available)
│
│ The given key does not identify an element in this collection value.
╵
> element(["a", "b", "c"], 4)
"b"
```

`[4]` refuse une position qui n'existe pas. `element()` reboucle : il prend le
reste de la division, `4 % 3 = 1`, soit le deuxième élément.

</details>

Même question pour une clé absente d'une map. `lookup` lit une clé :

```text
> lookup({ lyon = 2, nantes = 3 }, "lille")
╷
│ Error: Invalid function argument
│
│   on <console-input> line 1:
│   (source code not available)
│
│ Invalid value for "inputMap" parameter: the given object has no attribute
│ "lille".
╵
```

Sans troisième argument, une clé absente est une erreur, et une erreur arrête
le plan. Ajoutez un troisième argument pour que `lille` donne `1`.

<details>
<summary>L'expression</summary>

```text
> lookup({ lyon = 2, nantes = 3 }, "lille", 1)
1
```

Le troisième argument est la valeur de repli.

</details>

`merge` fusionne des maps. Quand deux maps ont la même clé, laquelle gagne ?
Prévoyez la valeur de `env`, puis inversez l'ordre des deux maps :

```text
> merge({ env = "dev", equipe = "web" }, { env = "prod" })
```

<details>
<summary>Les deux résultats</summary>

```text
> merge({ env = "dev", equipe = "web" }, { env = "prod" })
{
  "env" = "prod"
  "equipe" = "web"
}
> merge({ env = "prod" }, { env = "dev", equipe = "web" })
{
  "env" = "dev"
  "equipe" = "web"
}
```

La dernière map gagne. Pour qu'une valeur l'emporte toujours, on la met en
dernier.

</details>

Dernier point : l'arrondi. 2500 Mio font combien de Gio ? Tapez la division,
puis prévoyez ce que rendent `floor` et `ceil` :

```text
> 2500 / 1024
2.44140625
> floor(2500 / 1024)
> ceil(2500 / 1024)
```

<details>
<summary>Les réponses</summary>

```text
> floor(2500 / 1024)
2
> ceil(2500 / 1024)
3
```

`floor` arrondit vers le bas, `ceil` vers le haut. Pour réserver assez de
mémoire, c'est `ceil`.

</details>

Quittez la console avec `exit`.

## 📄 Exercice 3 : un for_each alimenté par un CSV, et un template

Créez une fiche par ville, à partir d'une variable CSV qui contient un
doublon :

```bash
mkdir -p ~/essai-fiches && cd ~/essai-fiches
cat > main.tf <<'EOF'
variable "villes_csv" {
  type    = string
  default = "nantes,lyon,nantes"
}

resource "local_file" "fiche" {
  for_each = split(",", var.villes_csv)

  filename = "${path.module}/fiche-${each.value}.txt"
  content  = "ville = ${each.value}\n"
}
EOF
terraform init -input=false
terraform plan -input=false
```

```text
Error: Invalid for_each argument

  on main.tf line 7, in resource "local_file" "fiche":
   7:   for_each = split(",", var.villes_csv)
    ├────────────────
    │ var.villes_csv is a string

The given "for_each" argument value is unsuitable: the "for_each" argument
must be a map, or set of strings, and you have provided a value of type list
of string.
```

`for_each` refuse une liste : elle peut contenir des doublons, et deux
instances auraient la même clé. Corrigez la valeur de `for_each` avec une
fonction de l'exercice 1. Appliquez, puis listez les instances :

```bash
terraform apply -auto-approve -input=false
terraform state list
```

<details>
<summary>La valeur et la sortie</summary>

La valeur est `toset(split(",", var.villes_csv))`.

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
local_file.fiche["lyon"]
local_file.fiche["nantes"]
```

Deux fiches, pas trois, et chacune est adressée par sa ville et non par un
numéro. Retirer une ville ne décale pas les autres.

</details>

Le contenu de chaque fiche va maintenant venir d'un template. Créez le fichier
`accueil.tftpl`. Ses deux dernières lignes sont du shell, qui doit arriver
intact dans la fiche :

```text
Bienvenue a ${ville}
export PROMPT="${PS1}"
echo "connecte depuis $(hostname) en tant que $USER"
```

`templatefile(<chemin>, <map des variables>)` lit un template et remplace
chaque `${nom}` par la variable de ce nom. Dans `main.tf`, remplacez la valeur
de `content` par un appel à `templatefile`, qui lit
`"${path.module}/accueil.tftpl"` et passe `ville` avec la valeur
`each.value`. Lancez le plan :

```bash
terraform plan -input=false
```

```text
Error: Invalid function argument

  on main.tf line 10, in resource "local_file" "fiche":
  10:   content  = templatefile("${path.module}/accueil.tftpl", { ville = each.value })
    ├────────────────
    │ while calling templatefile(path, vars)

Invalid value for "vars" parameter: vars map does not contain key "PS1",
referenced at ./accueil.tftpl:2,18-21.
```

Terraform lit `${PS1}` comme une variable du template, et vous ne l'avez pas
passée. Pour écrire `${` tel quel, on double le `$` : `$${`. Corrigez la ligne
2 du template. Avant d'appliquer, prévoyez : que deviennent `$(hostname)` et
`$USER`, que vous n'avez pas touchés ?

```bash
terraform apply -auto-approve -input=false
cat fiche-lyon.txt
```

<details>
<summary>La correction et la fiche</summary>

La ligne 2 devient `export PROMPT="$${PS1}"`.

```text
Bienvenue a lyon
export PROMPT="${PS1}"
echo "connecte depuis $(hostname) en tant que $USER"
```

Seul `${` est une séquence spéciale. `$(hostname)` et `$USER` ne sont pas
suivis d'une accolade : ils passent tels quels.

</details>

Beaucoup d'exemples conseillent de doubler tous les `$`. Essayez sur la ligne
3 : écrivez `$$(hostname)` et `$$USER`, appliquez et relisez la fiche.

<details>
<summary>La fiche</summary>

```text
echo "connecte depuis $$(hostname) en tant que $$USER"
```

Les `$` doublés restent doublés dans la fiche, et le script est cassé : `$$`
est le numéro du processus en shell. Remettez la ligne 3 comme au départ et
appliquez à nouveau.

</details>

## 🧩 Exercice 4 : une fonction du provider intégré

Un provider peut fournir ses propres fonctions. Elles s'appellent
`provider::<nom local>::<fonction>`. Terraform embarque un provider nommé
`terraform`, qui sait par exemple écrire une valeur sous forme d'expression
HCL avec `encode_expr`. Essayez-la :

```bash
mkdir -p ~/essai-integre && cd ~/essai-integre
cat > main.tf <<'EOF'
locals {
  reglages = {
    region = "eu-west-3"
    taille = 2
  }
}

output "expression" {
  value = provider::terraform::encode_expr(local.reglages)
}
EOF
terraform init -input=false
terraform plan -input=false
```

```text
Error: Unknown provider function

  on main.tf line 9, in output "expression":
   9:   value = provider::terraform::encode_expr(local.reglages)
    ├────────────────
    │ local.reglages is object with 2 attributes

There is no function named "provider::terraform::encode_expr". Ensure that
provider name "terraform" is declared in this module's required_providers
block, and that this provider offers a function named "encode_expr".
```

Même intégré, le provider doit être déclaré sous un nom local. Créez
`versions.tf` avec un bloc `terraform` qui déclare, dans `required_providers`,
le nom local `terraform` avec la source `terraform.io/builtin/terraform`. Le
bloc a la même forme que pour `hashicorp/local`, sans version. Relancez le plan,
puis appliquez et lisez l'output :

```bash
terraform plan -input=false
terraform apply -auto-approve -input=false
terraform output -raw expression
```

<details>
<summary>Le fichier et la sortie</summary>

```hcl
terraform {
  required_providers {
    terraform = {
      source = "terraform.io/builtin/terraform"
    }
  }
}
```

```text
{
  region = "eu-west-3"
  taille = 2
}
```

Le plan passe sans nouvel `init` : ce provider fait partie du binaire
Terraform, il n'y a rien à télécharger. Le même provider fournit aussi
`encode_tfvars` et `decode_tfvars`, pour le format des fichiers `.tfvars`.

</details>

## ⏰ Exercice 5 : une fonction qui change à chaque plan

`timestamp()` rend l'heure du moment. Mettez-la dans une ressource :

```bash
mkdir -p ~/essai-horodatage && cd ~/essai-horodatage
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "deploye le ${timestamp()}"
}
EOF
terraform init -input=false
terraform apply -auto-approve
```

Juste après l'apply, prévoyez le code que rendra `-detailed-exitcode` : 0 si
rien ne reste à faire, 2 sinon.

```bash
terraform plan -detailed-exitcode
echo $?
```

<details>
<summary>La réponse</summary>

Les lignes à lire :

```text
  # terraform_data.livraison will be updated in-place
      ~ input  = "deploye le 2027-01-01T13:20:14Z" -> (known after apply)
Plan: 0 to add, 1 to change, 0 to destroy.
2
```

`timestamp()` a une nouvelle valeur à chaque exécution, donc le plan n'est
jamais vide. En CI, un code 2 permanent cache les vrais changements. Votre date
sera différente.

</details>

Si la valeur ne doit être posée qu'à la création, on demande à Terraform
d'ignorer ses changements. Ajoutez à la ressource un bloc `lifecycle` qui
contient `ignore_changes = [input]`, puis relancez le même plan et lisez le
code.

<details>
<summary>Le bloc et la sortie</summary>

```hcl
  lifecycle {
    ignore_changes = [input]
  }
```

```text
No changes. Your infrastructure matches the configuration.
0
```

La date de la première création reste dans le state, et le plan redevient vide.

</details>

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les quatre répertoires
d'essai. Supprimez-les, puis comptez les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-console ~/essai-fiches ~/essai-integre ~/essai-horodatage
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
dsoxlab reset write-code-functions
dsoxlab check write-code-functions
```

```text
╭─ Résultat : write-code-functions ──╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/12 tests  │
╰────────────────────────────────────╯
```

0 sur 12 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : transformer un CSV en fichiers adressés par
environnement, lire une table avec une valeur de repli, fusionner des tags,
arrondir une taille, rendre un template où certaines séquences restent
littérales, et appeler une fonction du provider intégré.

```bash
dsoxlab run write-code-functions
dsoxlab challenge write-code-functions
```
