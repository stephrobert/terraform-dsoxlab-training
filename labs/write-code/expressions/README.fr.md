# Prévoir ce que calcule une expression, omettre un argument, générer du texte

La leçon présente les expressions : références, types et conversions, `null`,
opérateurs, directives de gabarit et valeurs nommées. Ce cours vous fait
prévoir le résultat de chacune avant de le lire. Vous testerez les conversions,
l'égalité et la priorité des opérateurs dans la console, vous référencerez une
ressource, vous rendrez un argument facultatif avec `null`, puis vous
générerez un fichier texte et lirez les chemins d'un module.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
un serveur tiré au sort, une fiche, une configuration `[upstream]` et un module
`sonde`. Le challenge porte sur d'autres expressions, que vous écrirez seul, à
la fin.

Page associée : [Les expressions en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/expressions-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-expressions
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours.

## 🧮 Exercice 1 : conversions, égalité et priorité dans la console

`terraform console` évalue une expression et affiche son résultat. Elle n'a
besoin d'aucune configuration. Ouvrez-la dans un répertoire vide :

```bash
mkdir -p ~/essai-console && cd ~/essai-console
terraform console
```

Tapez les expressions une par une. Avant chaque `Entrée`, prévoyez le
résultat :

```text
> "5" + 1
6
> "cinq" + 1
╷
│ Error: Invalid operand
│
│   on <console-input> line 1:
│   (source code not available)
│
│ Unsuitable value for left operand: a number is required.
╵
```

`+` attend des nombres. Terraform convertit seul la chaîne `"5"` en nombre,
mais `"cinq"` ne peut pas l'être. Passez à l'égalité. Que rend `5 == "5"` ?

```text
> 5 == "5"
```

<details>
<summary>La réponse</summary>

```text
false
```

`==` ne convertit rien : un nombre et une chaîne ne sont jamais égaux, même
quand la chaîne contient ce nombre. Pour comparer, il faut convertir soi-même :

```text
> 5 == tonumber("5")
true
```

</details>

Dernière règle : la priorité des opérateurs. Prévoyez ces trois résultats,
puis tapez-les :

```text
> 2 + 3 * 4
> (2 + 3) * 4
> 10 - 4 / 2
```

<details>
<summary>Les réponses</summary>

```text
> 2 + 3 * 4
14
> (2 + 3) * 4
20
> 10 - 4 / 2
8
```

`*` et `/` passent avant `+` et `-`. Les parenthèses imposent un autre ordre.

</details>

La console donne aussi le type d'un résultat avec `type()`, une fonction qui
n'existe que dans la console. Écrivez l'expression qui vérifie le type de
`"5" + 1`. Nombre ou chaîne ?

<details>
<summary>L'expression et la réponse</summary>

```text
> type("5" + 1)
number
```

Le résultat d'une opération arithmétique est toujours un nombre, même quand
l'un des opérandes était une chaîne.

</details>

Quittez la console avec `exit`.

## 🔗 Exercice 2 : référencer une ressource

Une ressource gérée se référence par son type, son nom et l'attribut voulu.
Déclarez un serveur tiré au sort et une fiche à son nom :

```bash
mkdir -p ~/essai-fiche && cd ~/essai-fiche
cat > main.tf <<'EOF'
resource "random_pet" "serveur" {
  length = 2
}

resource "local_file" "fiche" {
  filename = "${path.module}/fiches/${random_pet.serveur.id}.txt"
  content  = "serveur=${random_pet.serveur.id}\n"
}

output "nom_serveur" {
  value = data.random_pet.serveur.id
}
EOF
terraform init -input=false
terraform validate
```

```text
Error: Reference to undeclared resource

  on main.tf line 11, in output "nom_serveur":
  11:   value = data.random_pet.serveur.id

A data resource "random_pet" "serveur" has not been declared in the root
module.
```

Le préfixe `data.` désigne une data source, pas une ressource gérée. Corrigez
la valeur de l'output pour qu'elle désigne le serveur déclaré plus haut. La
fiche vous montre déjà la forme. Validez, puis appliquez :

```bash
terraform validate
terraform apply -auto-approve -input=false
ls fiches
```

<details>
<summary>La valeur et la sortie</summary>

La valeur est `random_pet.serveur.id`. Les lignes à lire :

```text
Success! The configuration is valid.
Outputs:

nom_serveur = "wealthy-leopard"
wealthy-leopard.txt
```

Votre nom sera différent : il est tiré au sort. Terraform accepte aussi la
forme longue `resource.random_pet.serveur.id`, qui donne la même valeur. La
forme courte est celle qu'on écrit en pratique.

</details>

## 🚫 Exercice 3 : omettre un argument avec null

Une variable dont la valeur par défaut est `""` sert souvent à dire « pas de
valeur ». Passez-la aux droits du dossier de la fiche. Créez `droits.tf` :

```hcl
variable "droits_dossier" {
  type    = string
  default = ""
}
```

Dans `main.tf`, ajoutez au bloc `local_file.fiche`, juste sous la ligne
`content`, la ligne `directory_permission = var.droits_dossier`. Puis lancez
le plan :

```bash
terraform plan -input=false
```

```text
Error: Invalid File Permission String Value

  with local_file.fiche,
  on main.tf line 8, in resource "local_file" "fiche":
   8:   directory_permission = var.droits_dossier

bad mode permission: string length should be 3 or 4 digits:
```

Une chaîne vide est une valeur, et ce n'est pas des droits valides. Pour que
l'argument soit omis, comme s'il n'était pas écrit, il faut lui donner `null`.
Une expression conditionnelle s'écrit
`<condition> ? <valeur si vrai> : <valeur si faux>`. Remplacez la valeur de
`directory_permission` par une condition qui donne `null` quand la variable
vaut `""`, et la variable sinon.

Ajoutez ensuite à `droits.tf` un output `droits_appliques`, qui lit l'attribut
`directory_permission` de la fiche. Prévoyez sa valeur : que met le provider
quand l'argument est omis ? Appliquez :

```bash
terraform apply -auto-approve -input=false
```

<details>
<summary>La condition, l'output et la sortie</summary>

```hcl
  directory_permission = var.droits_dossier == "" ? null : var.droits_dossier
```

```hcl
output "droits_appliques" {
  value = local_file.fiche.directory_permission
}
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Outputs:

droits_appliques = "0777"
nom_serveur = "wealthy-leopard"
```

`0777` est la valeur par défaut du provider. La fiche n'a pas changé : avec
`null`, la configuration est la même que sans la ligne.

</details>

Forcez maintenant des droits. Avant de lancer le plan, prévoyez : la fiche
sera-t-elle modifiée sur place, ou remplacée ?

```bash
terraform plan -input=false -var droits_dossier=0750
```

Dans la sortie, lisez les lignes qui commencent par `#`, la ligne
`directory_permission` et la ligne `Plan:`.

<details>
<summary>La réponse</summary>

```text
  # local_file.fiche must be replaced
      ~ directory_permission = "0777" -> "0750" # forces replacement
Plan: 1 to add, 0 to change, 1 to destroy.
```

Le provider `local` ne sait pas changer les droits d'un fichier existant : il le
recrée. Le plan le dit avec `forces replacement`.

</details>

Vous n'avez rien appliqué avec `0750`. La configuration par défaut est donc
toujours en place. Vérifiez qu'il ne reste rien à faire :

```bash
terraform plan -input=false -detailed-exitcode
echo $?
```

```text
No changes. Your infrastructure matches the configuration.
0
```

## 📝 Exercice 4 : générer un fichier avec des directives

Un heredoc (`<<EOT` ... `EOT`) écrit un texte sur plusieurs lignes. À
l'intérieur, `%{ for }` répète des lignes et `%{ if }` en choisit une.
Générez un bloc de configuration à partir d'une liste de sites :

```bash
mkdir -p ~/essai-gabarit && cd ~/essai-gabarit
cat > main.tf <<'EOF'
variable "sites" {
  type    = list(string)
  default = ["lyon", "nantes", "lille"]
}

variable "maintenance" {
  type    = bool
  default = false
}

output "config" {
  value = <<EOT
[upstream]
%{ for s in var.sites ~}
server ${s}.interne:8080
%{ endfor ~}
%{ if var.maintenance ~}
mode = maintenance
%{ else ~}
mode = normal
%{ endif ~}
EOT
}
EOF
terraform init -input=false
terraform apply -auto-approve
terraform output -raw config
```

```text
[upstream]
server lyon.interne:8080
server nantes.interne:8080
server lille.interne:8080
mode = normal
```

Une ligne `server` par site, et le mode choisi par la variable. Quelle option
faut-il ajouter à `terraform apply` pour obtenir `mode = maintenance` ?
Essayez, puis relisez `config`.

<details>
<summary>L'option</summary>

`-var maintenance=true`. La dernière ligne devient `mode = maintenance`.

</details>

Le `~` avant l'accolade fermante retire le saut de ligne qui suit la
directive. Ouvrez `main.tf`, retirez le `~` de la ligne du `for` seulement, et
prévoyez ce qui change dans le texte. Appliquez sans option, puis relisez
`config`.

<details>
<summary>La sortie</summary>

```text
[upstream]

server lyon.interne:8080

server nantes.interne:8080

server lille.interne:8080
mode = normal
```

Sans le `~`, le saut de ligne de la directive reste dans le texte à chaque
tour de boucle. D'où une ligne vide avant chaque `server`. Pour un fichier
qu'un autre programme va lire, ces lignes peuvent suffire à le rendre invalide.

</details>

## 📍 Exercice 5 : path.module, path.root et terraform.workspace

Créez un module `sonde` qui affiche les deux chemins vus depuis l'intérieur,
et une racine qui affiche les siens :

```bash
mkdir -p ~/essai-chemins/modules/sonde && cd ~/essai-chemins
cat > modules/sonde/main.tf <<'EOF'
output "chemins" {
  value = {
    module = path.module
    root   = path.root
  }
}
EOF
cat > main.tf <<'EOF'
module "sonde" {
  source = "./modules/sonde"
}

output "racine" {
  value = {
    module    = path.module
    workspace = terraform.workspace
  }
}

output "dans_le_module" {
  value = module.sonde.chemins
}
EOF
terraform init -input=false
```

Avant d'appliquer, prévoyez les deux valeurs de `dans_le_module`. Puis :

```bash
terraform apply -auto-approve
```

<details>
<summary>La sortie</summary>

```text
Outputs:

dans_le_module = {
  "module" = "modules/sonde"
  "root" = "."
}
racine = {
  "module" = "."
  "workspace" = "default"
}
```

`path.module` désigne le répertoire du module où l'expression est écrite.
`path.root` désigne toujours la racine. Un module qui lit un fichier livré avec
lui doit donc utiliser `path.module`, sinon il cherche le fichier dans le
projet de l'appelant.

</details>

`terraform.workspace` donne le workspace courant. Créez-en un autre, appliquez
et relisez l'output `racine` :

```bash
terraform workspace new recette
terraform apply -auto-approve
terraform output racine
terraform workspace list
```

```text
{
  "module" = "."
  "workspace" = "recette"
}
  default
* recette
```

La même configuration lit maintenant `recette`. C'est ce qui permet de varier
un nom ou une taille selon le workspace.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les quatre répertoires
d'essai, workspaces compris. Supprimez-les, puis comptez les répertoires
d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-console ~/essai-fiche ~/essai-gabarit ~/essai-chemins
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
dsoxlab reset write-code-expressions
dsoxlab check write-code-expressions
```

```text
╭─ Résultat : write-code-expressions ─╮
│  0 / 100 pts                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests    │
╰─────────────────────────────────────╯
```

0 sur 6 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : rendre un argument facultatif sans écrire de chaîne
vide, référencer une ressource, prévoir le résultat d'une comparaison entre
types, et respecter la priorité des opérateurs.

```bash
dsoxlab run write-code-expressions
dsoxlab challenge write-code-expressions
```
