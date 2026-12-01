# Tester une liste vide, placer les parenthèses, vérifier toute une liste

La leçon présente l'expression conditionnelle, la conversion des branches, la
priorité des opérateurs, le piège de l'égalité sur les collections et les
quatre niveaux de conditions. Ce cours vous fait écrire trois conditions qui
piègent en pratique : savoir si une liste est vide, combiner `||` et `&&` sans
autoriser plus que prévu, et vérifier une règle sur chaque élément d'une liste.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
variables `alias_dns`, `env`, `urgence`, `approuve` et `ports`, sans aucun
provider. Le challenge porte sur d'autres variables et sur les blocs de
contrôle, que vous écrirez seul, à la fin.

Page associée : [Les conditions en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/conditions-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-conditionals
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2.

## ⚖️ Exercice 1 : savoir si une liste est vide

Déclarez une liste d'alias DNS, vide par défaut, et testez-la de deux façons :

```bash
mkdir -p ~/essai-conditions && cd ~/essai-conditions
cat > main.tf <<'EOF'
variable "alias_dns" {
  type    = list(string)
  default = []
}

output "sans_alias_egalite" {
  value = var.alias_dns == []
}

output "sans_alias_longueur" {
  value = length(var.alias_dns) == 0
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

sans_alias_egalite = false
sans_alias_longueur = true
```

La liste est vide, et pourtant `== []` rend `false`. Regardez les deux types :

```bash
echo 'type([])' | terraform console
echo 'type(var.alias_dns)' | terraform console
```

```text
tuple([])
list(string)
```

`[]` écrit dans le code est un tuple vide. La variable est une
`list(string)`. `==` compare aussi les types, donc les deux ne sont jamais
égaux. Une condition `var.alias_dns == [] ? ... : ...` prendrait toujours la
même branche, sans erreur ni avertissement. Pour tester qu'une collection est
vide, comparez sa longueur à 0.

## 🔀 Exercice 2 : `&&` passe avant `||`

La règle voulue : un déploiement doit être approuvé, et avoir lieu en `dev` ou
en urgence. Écrivez-la sans parenthèses :

```bash
cat > garde.tf <<'EOF'
variable "env" {
  type    = string
  default = "dev"
}

variable "urgence" {
  type    = bool
  default = true
}

variable "approuve" {
  type    = bool
  default = false
}

output "deploiement_autorise" {
  value = var.env == "dev" || var.urgence && var.approuve
}
EOF
terraform apply -auto-approve -var env=dev -var urgence=false | grep "^deploiement"
```

```text
deploiement_autorise = true
```

Le déploiement n'est pas approuvé, et il est autorisé quand même. `&&` est
évalué avant `||`, donc Terraform lit `dev || (urgence && approuve)` : en
`dev`, l'approbation ne compte plus. Placez les parenthèses qui expriment la
règle :

```bash
sed -i 's/value = var.env == "dev" || var.urgence \&\& var.approuve/value = (var.env == "dev" || var.urgence) \&\& var.approuve/' garde.tf
grep "value =" garde.tf
terraform apply -auto-approve -var env=dev -var urgence=false | grep "^deploiement"
terraform apply -auto-approve -var env=dev -var urgence=false -var approuve=true | grep "^deploiement"
```

```text
  value = (var.env == "dev" || var.urgence) && var.approuve
deploiement_autorise = false
deploiement_autorise = true
```

Sans approbation, le déploiement est maintenant refusé. Avec, il passe. Dès
qu'une condition mélange `||` et `&&`, écrivez les parenthèses, même quand
l'ordre par défaut convient : la personne qui relit n'a pas à connaître la
table des priorités.

## ✅ Exercice 3 : vérifier chaque élément d'une liste

`alltrue` rend `true` si tous les éléments d'une liste sont vrais, `anytrue` si
au moins un l'est. Combinés à une expression `for`, ils vérifient une règle sur
chaque élément. Retirez le fichier de l'exercice 2 et déclarez une liste de
ports :

```bash
rm garde.tf
cat > ports.tf <<'EOF'
variable "ports" {
  type    = list(number)
  default = [8080, 8443, 9100]
}

output "tous_non_privilegies" {
  value = alltrue([for p in var.ports : p >= 1024])
}

output "expose_le_web" {
  value = anytrue([for p in var.ports : contains([80, 443, 8080, 8443], p)])
}
EOF
terraform apply -auto-approve | grep -E "^(tous|expose)"
terraform apply -auto-approve -var 'ports=[22, 9100]' | grep -E '^(tous|expose)'
```

```text
expose_le_web = true
tous_non_privilegies = true
expose_le_web = false
tous_non_privilegies = false
```

Avec le port 22, un port privilégié, `alltrue` passe à `false`, et aucun port
web n'est plus exposé. Essayez une liste vide :

```bash
terraform apply -auto-approve -var 'ports=[]' | grep -E '^(tous|expose)'
```

```text
expose_le_web = false
tous_non_privilegies = true
```

Sur une liste vide, `alltrue` rend `true` : aucun élément ne contredit la
règle. Si une liste vide doit être refusée, ajoutez la condition
`length(var.ports) > 0`. C'est ce type d'expression qu'on place ensuite dans
une `validation` ou une `precondition`.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-conditions; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-conditionals
dsoxlab check write-code-conditionals
```

```text
╭─ Résultat : write-code-conditionals ─╮
│  0 / 100 pts                         │
│  ░░░░░░░░░░░░░░░░░░░░  0/15 tests    │
╰──────────────────────────────────────╯
```

0 sur 15 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : choisir des valeurs selon l'environnement, refuser
une variable selon la valeur d'une autre, faire disparaître un output, et
placer chaque garde au bon niveau.

```bash
dsoxlab run write-code-conditionals
dsoxlab challenge write-code-conditionals
```
