# Ce que Terraform charge dans un répertoire

La leçon propose une structure de fichiers (`terraform.tf`, `main.tf`,
`variables.tf`...) et un `.gitignore`. Ce cours vous fait vérifier les règles
qui sont derrière. Vous verrez quels fichiers Terraform lit vraiment et ce
qu'il refuse en double, comment il réagit à une variable sans valeur et à deux
`*.auto.tfvars` qui se contredisent, et ce que le `.gitignore` de la leçon
écarte réellement.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec
des ressources `terraform_data` et une variable `saison`. Le challenge porte
sur une autre configuration, à découper, et sur d'autres variables, que vous
traiterez seul, à la fin.

Page associée : [Structure d'un projet Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/structure-projet-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-terraform-project-structure
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Le dernier exercice utilise git :

```bash
git --version
```

```text
git version 2.43.0
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2, le
provider `hashicorp/random` 3.9.1 et git 2.43.0.

## 📂 Exercice 1 : les fichiers que Terraform lit, et ceux qu'il ignore

Créez un `main.tf`, une copie de sauvegarde `main.tf.bak`, et un ancien fichier
rangé dans un sous-répertoire `brouillons/` :

```bash
mkdir -p ~/essai-structure/brouillons && cd ~/essai-structure
cat > main.tf <<'EOF'
resource "terraform_data" "accueil" {
  input = "bienvenue"
}
EOF
cat > brouillons/ancien.tf <<'EOF'
resource "terraform_data" "oublie" {
  input = "jamais lu"
}
EOF
cp main.tf main.tf.bak
terraform init -input=false | grep successfully
terraform plan | grep -E "^  # |^Plan:"
```

```text
Terraform has been successfully initialized!
  # terraform_data.accueil will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

Une seule ressource. Terraform lit tous les fichiers `.tf` du répertoire
courant, et rien d'autre : ni `main.tf.bak`, dont l'extension n'est pas `.tf`,
ni `brouillons/`, qui est un autre répertoire. Le découpage en fichiers ne
compte pas pour lui : il assemble tout ce qu'il lit. Copiez maintenant
`main.tf` sous un autre nom :

```bash
cp main.tf copie.tf
terraform plan
```

```text

Error: Duplicate resource "terraform_data" configuration

  on main.tf line 1:
   1: resource "terraform_data" "accueil" {

A terraform_data resource named "accueil" was already declared at
copie.tf:1,1-36. Resource names must be unique per type in each module.
```

Les deux fichiers sont lus, et le même nom est déclaré deux fois. Un nom n'est
déclaré qu'une fois par répertoire, quel que soit le fichier. Supprimez la
copie :

```bash
rm copie.tf
```

## 🗂️ Exercice 2 : une variable sans valeur, puis deux valeurs en conflit

Déclarez une variable `saison` sans valeur par défaut :

```bash
cat > variables.tf <<'EOF'
variable "saison" {
  type = string
}

output "saison" {
  value = var.saison
}
EOF
terraform plan -input=false
```

```text

Error: No value for required variable

  on variables.tf line 1:
   1: variable "saison" {

The root module input variable "saison" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

Sans `default` et sans valeur fournie, le plan s'arrête. En session
interactive, Terraform vous l'aurait demandée. `-input=false`, comme en CI,
l'en empêche. Fournissez la valeur dans deux fichiers `*.auto.tfvars`, chargés
automatiquement, qui ne disent pas la même chose :

```bash
echo 'saison = "printemps"' > a.auto.tfvars
echo 'saison = "automne"' > b.auto.tfvars
terraform apply -auto-approve | grep -E "Apply complete|^saison"
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
saison = "automne"
```

Aucune erreur : les deux fichiers sont chargés l'un après l'autre, dans l'ordre
alphabétique de leur nom, et le dernier gagne. Renommez `b.auto.tfvars` pour
qu'il passe en premier :

```bash
mv b.auto.tfvars 0.auto.tfvars
terraform apply -auto-approve | grep -E "Apply complete|^saison"
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
saison = "printemps"
```

Même contenu, autre nom, autre résultat. Terraform ne signale pas le conflit :
une variable posée dans plusieurs `*.auto.tfvars` est un piège silencieux.

## 🙈 Exercice 3 : vérifier ce que le .gitignore écarte

Ajoutez un provider pour obtenir un fichier de verrouillage, puis le
`.gitignore` recommandé par la leçon :

```bash
cat > versions.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}
EOF
cat > .gitignore <<'EOF'
# Terraform
.terraform/
terraform.tfstate
terraform.tfstate.backup
*.tfvars
EOF
terraform init -input=false | grep -E "Installed|successfully"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Initialisez un dépôt git, et demandez ce qu'il proposerait de committer, puis
ce qu'il ignore :

```bash
git init -q && git status --short --untracked-files=all
git status --short --ignored | grep "^!!"
```

```text
?? .gitignore
?? .terraform.lock.hcl
?? brouillons/ancien.tf
?? main.tf
?? main.tf.bak
?? variables.tf
?? versions.tf
!! .terraform/
!! 0.auto.tfvars
!! a.auto.tfvars
!! terraform.tfstate
!! terraform.tfstate.backup
```

`??` marque ce que git suivrait, `!!` ce qu'il ignore. Le cache `.terraform/`,
le state et sa sauvegarde sont écartés, comme les deux `*.auto.tfvars` : le
motif `*.tfvars` les couvre. Le verrou `.terraform.lock.hcl` sera bien
committé. Mais `main.tf.bak` et `brouillons/` le seraient aussi : le
`.gitignore` n'écarte que ce qu'il nomme. Relisez toujours `git status` avant
un premier commit.

## 🧹 Nettoyage

Détruisez ce que Terraform a créé, puis supprimez le répertoire d'essai, dépôt
git compris. La dernière commande compte les répertoires d'essai qui restent :

```bash
terraform destroy -auto-approve | tail -1
cd ~
rm -rf ~/essai-structure; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 1 destroyed.
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-terraform-project-structure
dsoxlab check getting-started-terraform-project-structure
```

```text
╭─ Résultat : getting-started-terraform-project-structure ─╮
│  0 / 100 pts                                             │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests                         │
╰──────────────────────────────────────────────────────────╯
```

0 sur 9 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : découper un fichier unique en six fichiers sans
changer ce qu'il produit, puis poser les valeurs de ses variables par
plusieurs canaux, et prévoir lequel gagne.

```bash
dsoxlab run getting-started-terraform-project-structure
dsoxlab challenge getting-started-terraform-project-structure
```
