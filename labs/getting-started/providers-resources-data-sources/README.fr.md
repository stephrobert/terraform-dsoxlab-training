# Ce qu'une data source lit, et quand elle le lit

La leçon présente les trois blocs de base : le provider, la resource qui crée,
la data source qui lit. Ce cours vous fait constater quand la lecture a lieu.
Vous verrez une data source échouer dès le `plan`, une valeur lue déjà connue
à côté d'une valeur générée qui ne l'est pas encore, et un fichier lu qui fait
bouger le plan sans être touché par le `destroy`.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec un
fichier `consignes.txt`, un `random_pet` et un `terraform_data`. Le challenge
porte sur un autre fichier et d'autres blocs, que vous écrirez seul, à la fin.

Page associée : [Providers, resources et data sources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-providers-resources-data-sources
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et les providers `hashicorp/local` 2.9.1 et
`hashicorp/random` 3.9.1.

## 📖 Exercice 1 : une data source lit pendant le plan

Déclarez deux providers et une data source `local_file` qui lit un fichier
`consignes.txt`. Ce fichier n'existe pas encore :

```bash
mkdir -p ~/essai-data && cd ~/essai-data
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

data "local_file" "consignes" {
  filename = "${path.module}/consignes.txt"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform plan
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
data.local_file.consignes: Reading...

Planning failed. Terraform encountered an error while generating this plan.


Error: Read local file data source error

  with data.local_file.consignes,
  on main.tf line 14, in data "local_file" "consignes":
  14: data "local_file" "consignes" {

The file at given path cannot be read.

+Original Error: open ./consignes.txt: no such file or directory
```

Le `plan` échoue, avant tout `apply`. Une data source est lue pendant le
plan : l'objet qu'elle désigne doit déjà exister. Elle ne le crée jamais, même
quand il manque. Créez le fichier à la main, et relancez :

```bash
echo "porte nord" > consignes.txt
terraform plan | tail -2
```

```text
Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

La lecture réussit, et le plan ne propose rien : une data source seule ne
crée aucun objet.

## ⏳ Exercice 2 : ce qui est connu au plan, ce qui ne l'est qu'après

Ajoutez un nom tiré au hasard, et une affiche qui combine ce nom avec le
contenu lu :

```bash
cat >> main.tf <<'EOF'

resource "random_pet" "mascotte" {
  length = 1
}

resource "terraform_data" "affiche" {
  input = "${random_pet.mascotte.id} : ${trimspace(data.local_file.consignes.content)}"
}

output "affiche" {
  value = terraform_data.affiche.output
}
EOF
terraform plan | grep -E "data.local_file|^  # |id +=|input +=|affiche +="
```

```text
data.local_file.consignes: Reading...
data.local_file.consignes: Read complete after 0s [id=5f2c7a86a7a41db8055cba73d2b4d3dec94d3260]
  # random_pet.mascotte will be created
      + id        = (known after apply)
  # terraform_data.affiche will be created
      + id     = (known after apply)
      + input  = (known after apply)
  + affiche = (known after apply)
```

La data source est lue pendant le plan (`Read complete`) : son contenu est
connu. Le nom, lui, n'existera qu'une fois le `random_pet` créé : `(known after
apply)`. L'affiche dépend des deux, donc elle reste inconnue jusqu'à l'`apply`.
Appliquez :

```bash
terraform apply -auto-approve | grep -E "Apply complete|^affiche"
terraform state list
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
affiche = "squid : porte nord"
data.local_file.consignes
random_pet.mascotte
terraform_data.affiche
```

`2 added` : seules les deux resources sont créées. La data source figure aussi
dans le state, avec le préfixe `data.`, mais Terraform ne l'a pas créée. Votre
nom sera différent, il est tiré au hasard.

## 🔁 Exercice 3 : modifier le fichier lu, puis tout détruire

Changez le contenu de `consignes.txt` sans toucher au code :

```bash
echo "porte sud" > consignes.txt
terraform plan | grep -E "^  # |input +=|^Plan:"
terraform apply -auto-approve | grep -E "Apply complete|^affiche"
```

```text
  # terraform_data.affiche will be updated in-place
      ~ input  = "squid : porte nord" -> "squid : porte sud"
Plan: 0 to add, 1 to change, 0 to destroy.
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
affiche = "squid : porte sud"
```

Le code n'a pas changé, et pourtant le plan propose une modification. La data
source est relue à chaque plan, et ce qui en dépend suit. Un plan qui bouge
« tout seul » a souvent cette cause : une donnée lue a changé ailleurs.
Détruisez maintenant tout ce que Terraform gère :

```bash
terraform destroy -auto-approve | tail -1
cat consignes.txt; terraform state list | wc -l
```

```text
Destroy complete! Resources: 2 destroyed.
porte sud
0
```

`2 destroyed` : les deux resources. `consignes.txt` est toujours là, avec son
contenu, et le state est vide. Terraform ne détruit que ce qu'il a créé.

## 🧹 Nettoyage

Supprimez le répertoire d'essai. La dernière commande compte les répertoires
d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-data; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-providers-resources-data-sources
dsoxlab check getting-started-providers-resources-data-sources
```

```text
╭─ Résultat : getting-started-providers-resources-data-sources ─╮
│  0 / 100 pts                                                  │
│  ░░░░░░░░░░░░░░░░░░░░  0/7 tests                              │
╰───────────────────────────────────────────────────────────────╯
```

0 sur 7 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : déclarer trois providers, choisir pour chaque bloc
s'il crée ou s'il lit, et relier les blocs par des références.

```bash
dsoxlab run getting-started-providers-resources-data-sources
dsoxlab challenge getting-started-providers-resources-data-sources
```
