# Mettre au point un local, et ce qu'un local refuse

La leçon présente les locals, la fusion des blocs, le piège du ternaire, le
local inconnu au plan et la sensibilité qui se propage. Ce cours vous fait
pratiquer trois gestes autour : tester une expression dans `terraform console`
avant de l'écrire, constater ce qu'un local n'accepte pas (une valeur passée en
ligne de commande, un nom en double), et lire l'erreur que rend un cycle entre
deux locals.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec une
variable `ville` et des locals `site`, `nom_complet` et `suffixe`, sans aucun
provider. Le challenge porte sur d'autres locals, que vous écrirez seul, à la
fin.

Page associée : [Les locals en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/locals-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-locals
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2.

## 🧪 Exercice 1 : tester un local dans la console

Déclarez une variable `ville` et un local qui la nettoie :

```bash
mkdir -p ~/essai-locals && cd ~/essai-locals
cat > main.tf <<'EOF'
variable "ville" {
  type    = string
  default = "  saint-malo  "
}

locals {
  site = upper(trimspace(var.ville))
}
EOF
terraform init -input=false | grep successfully
echo "local.site" | terraform console
```

```text
Terraform has been successfully initialized!
"SAINT-MALO"
```

`terraform console` charge la configuration du répertoire et évalue une
expression, sans plan ni apply. Les locals et les variables y sont disponibles.
Essayez d'autres expressions sur ce local :

```bash
echo 'length(local.site)' | terraform console
echo 'substr(local.site, 0, 5)' | terraform console
```

```text
10
"SAINT"
```

La console accepte aussi `-var`, pour voir ce que devient le local avec une
autre valeur d'entrée :

```bash
echo 'local.site' | terraform console -var 'ville= brest '
```

```text
"BREST"
```

C'est la façon la plus rapide de mettre au point une expression : on l'essaie
dans la console, puis on la recopie dans le bloc `locals`.

## 🚫 Exercice 2 : ce qu'un local refuse

Un local se calcule dans le code. Essayez de lui donner une valeur en ligne de
commande :

```bash
terraform plan -var 'site=autre'
```

```text

Error: Value for undeclared variable

A variable named "site" was assigned on the command line, but the root module
does not declare a variable of that name. To use this value, add a "variable"
block to the configuration.
```

`-var` ne connaît que les variables. Une valeur que l'utilisateur doit pouvoir
changer est une variable, pas un local. Ajoutez maintenant un second bloc
`locals` qui redéfinit `site` :

```bash
cat >> main.tf <<'EOF'

locals {
  site = "doublon"
}
EOF
terraform validate
```

```text

Error: Duplicate local value definition

  on main.tf line 11, in locals:
  11:   site = "doublon"

A local value named "site" was already defined at main.tf:7,3-37. Local value
names must be unique within a module.
```

Les blocs `locals` fusionnent, mais un nom ne s'y définit qu'une fois par
module. Le message donne les deux emplacements. Revenez à la version sans
doublon :

```bash
cat > main.tf <<'EOF'
variable "ville" {
  type    = string
  default = "  saint-malo  "
}

locals {
  site = upper(trimspace(var.ville))
}
EOF
terraform validate
```

```text
Success! The configuration is valid.
```

## 🔁 Exercice 3 : un cycle entre deux locals

Ajoutez deux locals qui dépendent l'un de l'autre. `nom_complet` utilise
`suffixe`, et `suffixe` se calcule sur la longueur de `nom_complet` :

```bash
cat >> main.tf <<'EOF'

locals {
  nom_complet = "${local.site}-${local.suffixe}"
  suffixe     = length(local.nom_complet) > 10 ? "long" : "court"
}
EOF
terraform validate
```

```text

Error: Cycle:
  local.suffixe (expand)
  local.nom_complet (expand)
```

Terraform calcule les locals dans l'ordre de leurs références. Ici, chacun
attend l'autre, et le message liste les éléments du cycle. Pour le casser,
`suffixe` doit se calculer sur une valeur qui ne dépend pas de lui, par exemple
`site` :

```bash
sed -i 's/length(local.nom_complet)/length(local.site)/' main.tf
terraform validate
echo "local.nom_complet" | terraform console
```

```text
Success! The configuration is valid.

"SAINT-MALO-court"
```

`site` fait 10 caractères, ce qui n'est pas plus que 10 : le suffixe vaut
`court`.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-locals; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-locals
dsoxlab check write-code-locals
```

```text
╭── Résultat : write-code-locals ───╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests  │
╰───────────────────────────────────╯
```

0 sur 9 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : écrire des locals répartis sur trois blocs, qui
normalisent un nom, numérotent des noeuds, gardent un nombre bien typé dans un
ternaire, et dérivent un nom de fichier d'une ressource.

```bash
dsoxlab run write-code-locals
dsoxlab challenge write-code-locals
```
