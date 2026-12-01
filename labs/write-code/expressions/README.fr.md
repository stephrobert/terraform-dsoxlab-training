# Générer du texte, prévoir une conversion, lire les valeurs nommées

La leçon présente les expressions : références, types et conversions, `null`,
opérateurs et valeurs inconnues au plan. Ce cours vous fait pratiquer trois
gestes qu'elle ne détaille pas : générer un fichier texte avec les directives
`%{ for }` et `%{ if }`, prévoir quand Terraform convertit une valeur d'un type
à l'autre, et lire les valeurs nommées `path.module`, `path.root` et
`terraform.workspace`.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
une configuration `[upstream]` générée et un module `sonde`, sans aucun
provider. Le challenge porte sur d'autres expressions, que vous écrirez seul, à
la fin.

Page associée : [Les expressions en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/expressions-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-expressions
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2 et
jq 1.7.

## 📝 Exercice 1 : générer un fichier avec des directives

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
terraform init -input=false | grep successfully
terraform apply -auto-approve > /dev/null; terraform output -raw config
```

```text
Terraform has been successfully initialized!
[upstream]
server lyon.interne:8080
server nantes.interne:8080
server lille.interne:8080
mode = normal
```

Une ligne `server` par site, et le mode choisi par la variable. Changez la
variable :

```bash
terraform apply -auto-approve -var maintenance=true > /dev/null; terraform output -raw config
```

```text
[upstream]
server lyon.interne:8080
server nantes.interne:8080
server lille.interne:8080
mode = maintenance
```

Le `~` avant l'accolade fermante retire le saut de ligne qui suit la
directive. Retirez-le sur la ligne du `for`, pour voir son effet :

```bash
sed -i 's/^%{ for s in var.sites ~}/%{ for s in var.sites }/' main.tf
terraform apply -auto-approve > /dev/null; terraform output -raw config
```

```text
[upstream]

server lyon.interne:8080

server nantes.interne:8080

server lille.interne:8080
mode = normal
```

Sans le `~`, le saut de ligne de la directive reste dans le texte à chaque
tour de boucle. D'où les lignes vides. Pour un fichier qu'un autre programme
va lire, ces lignes peuvent suffire à le rendre invalide.

## 🧮 Exercice 2 : quand Terraform convertit une valeur

Terraform convertit seul une valeur quand une opération attend un autre type.
Testez-le dans la console, qui n'a besoin d'aucune configuration :

```bash
echo '"5" + 1' | terraform console
echo '"cinq" + 1' | terraform console
```

```text
6

Error: Invalid operand

  on <console-input> line 1:
  (source code not available)

Unsuitable value for left operand: a number is required.

```

`+` attend des nombres. La chaîne `"5"` se convertit, `"cinq"` ne le peut pas.
Même logique pour les collections. Une liste entre crochets qui mélange les
types est en fait un tuple :

```bash
echo 'type(["a", 1, true])' | terraform console
echo 'tolist(["a", 1, true])' | terraform console
```

```text
tuple([
    string,
    number,
    bool,
])
tolist([
  "a",
  "1",
  "true",
])
```

Un tuple accepte un type par position. Une liste n'en accepte qu'un seul pour
tous ses éléments. Pour passer de l'un à l'autre, Terraform cherche un type
commun : ici `string`, et `1` devient `"1"`. Sans type commun, il refuse :

```bash
echo 'tolist(["a", {nom = "b"}])' | terraform console
```

```text

Error: Invalid function argument

  on <console-input> line 1:
  (source code not available)

Invalid value for "v" parameter: cannot convert tuple to list of any single
type.

```

C'est la même conversion qui s'applique quand vous passez un tuple à une
variable typée `list(string)` : elle réussit ou elle échoue selon ce que
contient le tuple.

## 📍 Exercice 3 : path.module, path.root et terraform.workspace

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
terraform init -input=false | grep -E "sonde in|successfully"
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
- sonde in modules/sonde
Terraform has been successfully initialized!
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
projet de l'appelant. `terraform.workspace` donne le workspace courant.
Créez-en un autre :

```bash
terraform workspace new recette | head -1
terraform apply -auto-approve > /dev/null; terraform output -json racine | jq -r .workspace
terraform workspace list
```

```text
Created and switched to workspace "recette"!
recette
  default
* recette
```

La même configuration lit maintenant `recette`. C'est ce qui permet de varier
un nom ou une taille selon le workspace.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les deux répertoires d'essai,
workspaces compris. Supprimez-les. La dernière commande compte les répertoires
d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-gabarit ~/essai-chemins; ls -d ~/essai-* 2>/dev/null | wc -l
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

À vous, seul cette fois : rendre un argument optionnel sans écrire de chaîne
vide, référencer une ressource, prévoir le résultat d'une comparaison entre
types, et respecter la priorité des opérateurs.

```bash
dsoxlab run write-code-expressions
dsoxlab challenge write-code-expressions
```
