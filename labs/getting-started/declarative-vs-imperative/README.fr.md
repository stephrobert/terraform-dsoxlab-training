# Décrire l'état voulu et laisser Terraform calculer les actions

La leçon oppose le script, qui enchaîne des étapes, à Terraform, qui reçoit un
état final et calcule lui-même les actions. Ce cours vous fait voir ce calcul
sur des objets locaux. Vous verrez une modification en place et un
remplacement, une valeur aléatoire qui reste stable puis qu'on régénère, un bloc
retiré du code que Terraform détruit, et l'ordre des blocs qui ne compte pas.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
ressources `terraform_data` et un `random_integer`. Le challenge porte sur un
autre script et une autre configuration, que vous complèterez seul, à la fin.

Page associée : [Déclaratif vs impératif](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/declaratif-vs-imperatif/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-declarative-vs-imperative
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et le provider `hashicorp/random` 3.9.1.

## ✏️ Exercice 1 : modifier en place ou remplacer

La leçon montre qu'un changement de RAM se fait en place, alors qu'un
changement de nom recrée la VM. Le même partage existe sur `terraform_data`,
une ressource intégrée à Terraform qui ne demande aucun provider : changer
`input` modifie la ressource, changer `triggers_replace` la remplace.

```bash
mkdir -p ~/essai-declaratif && cd ~/essai-declaratif
cat > main.tf <<'EOF'
resource "terraform_data" "serveur" {
  input            = "1024"
  triggers_replace = "debian-13"
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Changez `input`, comme on passerait de 1024 à 2048 Mo de RAM, et demandez un
plan :

```bash
sed -i 's/"1024"/"2048"/' main.tf
terraform plan | grep -E "update in-place|^ +~ |^Plan:"
terraform apply -auto-approve | tail -1
```

```text
  ~ update in-place
  ~ resource "terraform_data" "serveur" {
      ~ input            = "1024" -> "2048"
      ~ output           = "1024" -> (known after apply)
Plan: 0 to add, 1 to change, 0 to destroy.
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
```

Le symbole `~` annonce une modification en place : `1 to change`, rien de
détruit. Vous n'avez pas écrit « modifie » : vous avez écrit la nouvelle
valeur, et Terraform a choisi l'action. Changez maintenant `triggers_replace`,
comme on changerait le système de la machine :

```bash
sed -i 's/debian-13/debian-14/' main.tf
terraform plan | grep -E "must be replaced|^Plan:"
terraform apply -auto-approve | tail -1
```

```text
  # terraform_data.serveur must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

Cette fois, `must be replaced` : Terraform détruit l'ancienne ressource et en
crée une nouvelle. Lisez toujours cette ligne avant un `apply`. Sur une vraie
VM, un remplacement veut dire une machine neuve, et les données du disque
perdues.

## 🎲 Exercice 2 : une valeur aléatoire stable, puis régénérée

Un script qui tire un nombre au hasard en tire un nouveau à chaque lancement.
Une ressource `random_integer` le tire une fois, puis le garde dans le state.
Ajoutez-en une, avec un `keepers` : c'est la liste des valeurs qui, si elles
changent, provoquent un nouveau tirage.

```bash
cat > hasard.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

resource "random_integer" "port" {
  min = 8000
  max = 8999
  keepers = {
    version = "v1"
  }
}

output "port" {
  value = random_integer.port.result
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve | grep -E "Apply complete|^port"
terraform apply -auto-approve | grep -E "Apply complete|^port"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
port = 8256
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
port = 8256
```

Votre port sera différent, c'est un tirage. Ce qui compte : il est le même
aux deux `apply`. Le provider a été installé par `init`, parce que le fichier
déclare un nouveau provider. Changez maintenant la valeur du `keepers` :

```bash
sed -i 's/"v1"/"v2"/' hasard.tf
terraform plan | grep -E "must be replaced|forces replacement|^Plan:"
terraform apply -auto-approve | grep -E "Apply complete|^port"
```

```text
  # random_integer.port must be replaced
      ~ keepers = { # forces replacement
Plan: 1 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
port = 8233
```

`# forces replacement` désigne l'argument responsable du remplacement : le
`keepers`. Un nouveau port est tiré. Tant que le `keepers` ne bouge pas, la
valeur reste stable, quel que soit le nombre d'`apply`.

## 🗑️ Exercice 3 : retirer un bloc du code, c'est demander sa destruction

Avec un script, supprimer ce qu'on a créé demande un autre script. En
déclaratif, il suffit que la ressource ne soit plus décrite. Supprimez le
fichier `hasard.tf` :

```bash
rm hasard.tf
terraform plan | grep -E "will be destroyed|not in configuration|^Plan:"
terraform apply -auto-approve | tail -1
```

```text
  # random_integer.port will be destroyed
  # (because random_integer.port is not in configuration)
Plan: 0 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 0 added, 0 changed, 1 destroyed.
```

Terraform donne la raison : la ressource est dans le state mais plus dans la
configuration. Retenez l'envers de ce geste : supprimer un fichier `.tf` par
erreur, c'est demander la destruction de tout ce qu'il décrivait. Le plan vous
l'annonce, à condition de le lire.

## 🔀 Exercice 4 : l'ordre des blocs ne compte pas

Un script s'exécute de haut en bas. Un fichier Terraform, non : Terraform
déduit l'ordre des références entre ressources. Réécrivez `main.tf` en
déclarant une application **avant** le serveur dont elle dépend :

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "application" {
  input = "app sur ${terraform_data.serveur.output}"
}

resource "terraform_data" "serveur" {
  input            = "2048"
  triggers_replace = "debian-14"
}

output "application" {
  value = terraform_data.application.output
}
EOF
terraform apply -auto-approve | grep -E "Creation complete|Apply complete|^application"
terraform plan | tail -2
```

```text
terraform_data.application: Creation complete after 0s [id=a2653ccd-c25e-4d3d-b072-ced2dc0965c8]
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
application = "app sur 2048"
Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

L'application est créée avec la valeur du serveur, `app sur 2048`, bien
qu'elle soit écrite en premier. La référence `terraform_data.serveur.output`
suffit à Terraform pour savoir que le serveur passe avant. Le serveur, lui,
n'a pas bougé : vous l'avez déplacé dans le fichier sans changer ce qu'il
décrit, et le second plan ne propose rien.

## 🧹 Nettoyage

Détruisez ce que Terraform a créé, puis supprimez le répertoire d'essai. La
dernière commande compte les répertoires d'essai qui restent :

```bash
terraform destroy -auto-approve | tail -1
cd ~
rm -rf ~/essai-declaratif; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 2 destroyed.
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-declarative-vs-imperative
dsoxlab check getting-started-declarative-vs-imperative
```

```text
╭─ Résultat : getting-started-declarative-vs-imperative ─╮
│  0 / 100 pts                                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests                       │
╰────────────────────────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : obtenir en Terraform le résultat d'un script qui
diverge à chaque lancement, puis prouver que la configuration, elle, ne bouge
plus.

```bash
dsoxlab run getting-started-declarative-vs-imperative
dsoxlab challenge getting-started-declarative-vs-imperative
```
