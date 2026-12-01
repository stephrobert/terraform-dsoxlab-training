# Ce que Terraform fait de la valeur que vous passez à une variable

La leçon présente le bloc `variable`, ses types, la validation, `nullable`,
`sensitive` et l'ordre de précédence des sources. Ce cours vous fait constater
trois comportements à l'entrée des valeurs : la conversion d'une valeur passée
en ligne de commande selon le type déclaré, la syntaxe qu'attend une variable
d'environnement pour une liste, et l'avertissement `deprecated` qui prévient
l'appelant d'un module.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
des variables `brut`, `taille`, `zones` et `capacite`, sans aucun provider. Le
challenge porte sur d'autres variables et d'autres règles, que vous traiterez
seul, à la fin.

Page associée : [Les variables en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/variables-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-variables
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2. `deprecated`, utilisé à l'exercice 3, demande
Terraform 1.15 ou plus récent.

## 🔢 Exercice 1 : le type décide de ce que devient la valeur

Déclarez une variable sans type, `brut`, et une variable `taille` de type
`number`. Les sorties passent leurs valeurs à `jsonencode`, qui montre si
Terraform tient une chaîne ou un nombre :

```bash
mkdir -p ~/essai-variables && cd ~/essai-variables
cat > main.tf <<'EOF'
variable "brut" {}

variable "taille" {
  type    = number
  default = 1
}

output "brut" {
  value = jsonencode(var.brut)
}

output "taille" {
  value = jsonencode(var.taille)
}

output "double" {
  value = var.taille * 2
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve -var brut=8 -var taille=8 | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

brut = "\"8\""
double = 16
taille = "8"
```

Une valeur passée par `-var` arrive toujours comme une chaîne. `taille` est
déclarée `number` : Terraform convertit `"8"` en `8`, et `jsonencode` rend `8`
sans guillemets. `brut` n'a pas de type, donc elle vaut `any` et garde la
chaîne : `jsonencode` rend `"8"` avec ses guillemets. Passez maintenant une
valeur qui ne se convertit pas :

```bash
terraform plan -var brut=8 -var taille=huit
```

```text

Planning failed. Terraform encountered an error while generating this plan.


Error: Invalid value for input variable

  on main.tf line 3:
   3: variable "taille" {

Unsuitable value for var.taille set using -var="taille=...": a number is
required.
```

Le refus arrive à l'entrée, sur la ligne de la déclaration. Une variable `any`
aurait accepté `huit`, et l'erreur serait apparue plus loin, au premier calcul
qui l'utilise.

## 📋 Exercice 2 : une variable sans défaut, et une liste en variable d'environnement

Déclarez une liste `zones` sans `default` :

```bash
mkdir -p ~/essai-requise && cd ~/essai-requise
cat > main.tf <<'EOF'
variable "zones" {
  type = list(string)
}

output "nombre" {
  value = length(var.zones)
}
EOF
terraform init -input=false | grep successfully
terraform plan -input=false
```

```text
Terraform has been successfully initialized!

Error: No value for required variable

  on main.tf line 1:
   1: variable "zones" {

The root module input variable "zones" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

Sans `default`, la variable est obligatoire. En session interactive, Terraform
vous demanderait la valeur. Avec `-input=false`, comme en CI, il refuse.
Donnez-la par la variable d'environnement `TF_VAR_zones`, d'abord comme un
simple mot :

```bash
TF_VAR_zones=nord terraform plan -input=false
```

```text

Error: Variables not allowed

  on <value for var.zones> line 1:
  (source code not available)

Variables may not be used here.

Error: No value for required variable

  on main.tf line 1:
   1: variable "zones" {

The root module input variable "zones" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

Pour un type complexe, Terraform lit la valeur comme une expression HCL. `nord`
sans guillemets y désigne une référence, d'où « Variables not allowed ». Écrivez
la liste en syntaxe HCL, entourée d'apostrophes pour le shell :

```bash
TF_VAR_zones='["nord", "sud"]' terraform apply -auto-approve -input=false | tail -1
```

```text
nombre = 2
```

La même règle vaut pour `-var` et pour une map : `-var 'tags={equipe="ops"}'`.

## 🚧 Exercice 3 : retirer une variable sans casser ses appelants

Un module `stockage` remplace sa variable `capacite` par `taille_go`. Pour ne
pas casser les appelants du jour au lendemain, il garde `capacite` et la marque
`deprecated`. La racine l'utilise encore :

```bash
mkdir -p ~/essai-deprecie/modules/stockage && cd ~/essai-deprecie
cat > modules/stockage/main.tf <<'EOF'
variable "taille_go" {
  type    = number
  default = 10
}

variable "capacite" {
  type       = number
  default    = null
  deprecated = "Utilisez taille_go. capacite sera retirée à la prochaine version majeure."
}

output "taille" {
  value = coalesce(var.capacite, var.taille_go)
}
EOF
cat > main.tf <<'EOF'
module "stockage" {
  source   = "./modules/stockage"
  capacite = 20
}

output "taille" {
  value = module.stockage.taille
}
EOF
terraform init -input=false | grep -E "stockage in|successfully"
terraform validate
```

```text
- stockage in modules/stockage
Terraform has been successfully initialized!

Warning: Deprecated variable got a value

  on main.tf line 3, in module "stockage":
   3:   capacite = 20

Utilisez taille_go. capacite sera retirée à la prochaine version majeure.
Success! The configuration is valid, but there were some validation warnings
as shown above.
```

La configuration reste valide. L'avertissement pointe la ligne de l'appelant et
affiche le message écrit par l'auteur du module. Passez à la nouvelle variable :

```bash
sed -i 's/capacite = 20/taille_go = 20/' main.tf
terraform validate
terraform apply -auto-approve | tail -1
```

```text
Success! The configuration is valid.

taille = 20
```

Plus d'avertissement, et la valeur arrive par `taille_go`. Le `coalesce` du
module prend la première valeur non nulle : il sert les anciens appelants comme
les nouveaux pendant la transition.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les trois répertoires
d'essai. Supprimez-les. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-variables ~/essai-requise ~/essai-deprecie; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-variables
dsoxlab check write-code-variables
```

```text
╭─ Résultat : write-code-variables ─╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : typer une map d'objets avec des attributs optionnels,
refuser une valeur hors liste avant tout provider, empêcher un `null` de
remplacer un défaut, et prévoir quelle source de valeur l'emporte.

```bash
dsoxlab run write-code-variables
dsoxlab challenge write-code-variables
```
