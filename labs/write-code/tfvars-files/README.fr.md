# Cinq sources pour une variable, un nom inconnu, une map passée en fichier

La leçon présente les sources d'une variable et leur ordre de priorité, le cas
d'une variable non déclarée, les types complexes, les variables obligatoires
et le fichier passé par `-var-file`. Ce cours vous fait vérifier cet ordre
source par source, voir ce que deviennent un nom inconnu passé par `-var` et le
même nom passé par l'environnement, puis fournir une variable obligatoire et
une map par un fichier que Terraform ne charge pas tout seul.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec
une variable `taille`, un environnement et des ports. Le challenge porte sur
une région, un bucket et un nombre de réplicas, dont vous corrigerez seul les
valeurs, à la fin.

Page associée : [Les fichiers tfvars en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fichiers-tfvars/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-tfvars-files
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2.

## 🪜 Exercice 1 : l'ordre des sources, une par une

Déclarez une variable avec une valeur par défaut. `terraform console` affiche
la valeur retenue, en lisant les mêmes sources qu'un `plan` :

```bash
mkdir -p ~/essai-valeurs && cd ~/essai-valeurs
cat > main.tf <<'EOF'
variable "taille" {
  type    = string
  default = "S"
}
EOF
terraform init -input=false | grep successfully
echo 'var.taille' | terraform console
echo 'var.taille' | TF_VAR_taille=M terraform console
```

```text
Terraform has been successfully initialized!
"S"
"M"
```

Sans autre source, c'est le `default`. Une variable d'environnement
`TF_VAR_taille` passe devant. Ajoutez un `terraform.tfvars`, en gardant la
variable d'environnement :

```bash
echo "taille = \"L\"" > terraform.tfvars; echo "var.taille" | TF_VAR_taille=M terraform console
```

```text
"L"
```

Le fichier `terraform.tfvars` l'emporte sur l'environnement. Ajoutez deux
fichiers `*.auto.tfvars`, que Terraform charge aussi sans qu'on les lui
indique :

```bash
echo "taille = \"XL\"" > b.auto.tfvars; echo "taille = \"XS\"" > a.auto.tfvars; echo "var.taille" | terraform console
```

```text
"XL"
```

Les `*.auto.tfvars` passent devant `terraform.tfvars`. Entre eux, Terraform les
lit par ordre alphabétique et garde la dernière valeur lue : `b.auto.tfvars`
est lu après `a.auto.tfvars`, c'est donc `XL` qui gagne, même si
`a.auto.tfvars` a été créé en dernier. Reste la ligne de commande :

```bash
echo 'var.taille' | terraform console -var taille=XXL
rm terraform.tfvars a.auto.tfvars b.auto.tfvars; ls
```

```text
"XXL"
main.tf
```

`-var` l'emporte sur tous les fichiers. Quand une valeur vous surprend,
remontez cet ordre depuis le haut : ligne de commande, `*.auto.tfvars`,
fichiers `terraform.tfvars`, environnement, défaut.

## ⚠️ Exercice 2 : un nom inconnu, deux comportements

Passez une valeur à une variable mal orthographiée, `tialle` au lieu de
`taille`, sur la ligne de commande :

```bash
terraform plan -input=false -var tialle=L 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Value for undeclared variable

A variable named "tialle" was assigned on the command line, but the root
module does not declare a variable of that name. To use this value, add a
"variable" block to the configuration.
```

Sur la ligne de commande, un nom inconnu arrête le plan. Faites la même faute
dans une variable d'environnement :

```bash
echo 'var.taille' | TF_VAR_tialle=L terraform console
```

```text
"S"
```

Aucun message. Terraform ignore une variable d'environnement qui ne correspond
à aucune variable déclarée, et `taille` reste à son défaut. Une faute de frappe
dans un fichier d'environnement de CI passe donc inaperçue : vérifiez la valeur
retenue, pas seulement l'absence d'erreur.

## 🗂️ Exercice 3 : une variable obligatoire et une map en fichier

Ajoutez une variable `env` sans valeur par défaut, et une map de ports :

```bash
cat > env.tf <<'EOF'
variable "env" {
  type = string
}

variable "ports" {
  type = map(number)
  default = {
    web = 80
  }
}
EOF
terraform plan -input=false 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: No value for required variable

  on env.tf line 1:
   1: variable "env" {

The root module input variable "env" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

Avec `-input=false`, comme en CI, Terraform ne pose pas de question : une
variable sans valeur arrête le plan. Écrivez les valeurs de production dans un
fichier `prod.tfvars`. Son nom ne fait pas partie de ceux que Terraform charge
seul, il faut donc le passer avec `-var-file` :

```bash
cat > prod.tfvars <<'EOF'
env = "prod"
ports = {
  web   = 443
  admin = 8443
}
EOF
echo 'var.env' | terraform console -var-file=prod.tfvars
echo 'var.ports' | terraform console -var-file=prod.tfvars
```

```text
"prod"
tomap({
  "admin" = 8443
  "web" = 443
})
```

Dans un fichier, une map s'écrit sur plusieurs lignes, comme dans le code. Sur
la ligne de commande, elle tient entre apostrophes :

```bash
echo 'var.ports' | terraform console -var env=dev -var 'ports={web=8080}'
echo 'var.ports' | terraform console -var env=dev -var 'ports={web=8080}' -var-file=prod.tfvars
```

```text
tomap({
  "web" = 8080
})
tomap({
  "admin" = 8443
  "web" = 443
})
```

Deux constats. La map passée par `-var` remplace celle du défaut en entier :
la clé `web = 80` du défaut n'est pas fusionnée, elle disparaît. Et entre `-var`
et `-var-file`, c'est l'ordre sur la ligne de commande qui décide : le dernier
argument gagne, ici `prod.tfvars`.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-valeurs; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-tfvars-files
dsoxlab check write-code-tfvars-files
```

```text
╭─ Résultat : write-code-tfvars-files ─╮
│  0 / 100 pts                         │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests     │
╰──────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : trouver pourquoi une valeur écrite dans un fichier
n'est pas prise en compte, et faire gagner une autre source pour une seconde
variable.

```bash
dsoxlab run write-code-tfvars-files
dsoxlab challenge write-code-tfvars-files
```
