# Terraform garde une mémoire : le state

La leçon présente les trois briques d'une configuration : le provider, la
resource que Terraform crée et la data source qu'il se contente de lire. Ce
cours vous fait constater ce que Terraform garde de chacune dans sa mémoire, le
state. Vous comparez un script et Terraform lancés deux fois, vous retirez la
mémoire pour voir ce que Terraform décide sans elle, vous modifiez un fichier à
la main, vous cherchez une valeur sensible dans le state, puis vous lisez un
fichier sans le gérer.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec un
fichier `serveurs-tf.txt`. Le challenge porte sur une autre configuration, que
vous complèterez seul, à la fin.

Page associée : [Providers, resources et data sources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-terraform-overview
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Vérifiez votre version de Terraform :

```bash
terraform version
```

```text
Terraform v1.17.2
on linux_amd64
```

Les sorties de ce cours ont été relevées les 1er et 4 décembre 2026 avec
Terraform 1.17.2 et le provider `hashicorp/local` 2.9.1. Avec une autre
version, un message peut changer légèrement de forme.

## 📜 Exercice 1 : relancer un script, puis relancer Terraform

Un script refait ce qu'on lui demande à chaque lancement, sans savoir ce qu'il
a déjà fait. Écrivez un script qui ajoute un serveur à une liste, et lancez-le
deux fois :

```bash
mkdir -p ~/essai-memoire && cd ~/essai-memoire
cat > script.sh <<'EOF'
#!/bin/sh
echo "serveur web" >> serveurs.txt
EOF
sh script.sh; sh script.sh; wc -l serveurs.txt
```

```text
2 serveurs.txt
```

Deux lancements, deux lignes : le serveur est déclaré deux fois. Écrivez
maintenant la même intention en Terraform, dans un fichier `main.tf` :

```bash
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "serveurs" {
  filename = "${path.module}/serveurs-tf.txt"
  content  = "serveur web\n"
}
EOF
terraform init -input=false | grep -E "Installing|Installed|successfully"
```

```text
- Installing hashicorp/local v2.9.1...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Appliquez deux fois de suite :

```bash
terraform apply -auto-approve | tail -1
terraform apply -auto-approve | tail -1
wc -l serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
1 serveurs-tf.txt
```

Le premier `apply` crée le fichier (`1 added`). Le second ne fait rien
(`0 added`) : Terraform sait que le fichier existe déjà, et qu'il est conforme.
Le fichier garde une seule ligne. C'est l'idempotence dont parle la leçon.

## 🧠 Exercice 2 : retirer la mémoire, et Terraform veut tout recréer

Comment Terraform sait-il que le fichier existe déjà ? Il ne parcourt pas votre
disque : il lit `terraform.tfstate`, créé par le premier `apply`. Mettez ce
fichier de côté, puis demandez un plan :

```bash
mv terraform.tfstate ~/memoire-de-cote.tfstate
ls serveurs-tf.txt
terraform plan | grep -E "will be created|^Plan:"
```

```text
serveurs-tf.txt
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

Le fichier `serveurs-tf.txt` est toujours là, et pourtant Terraform propose de
le créer. Sans state, il ne sait plus qu'il l'a déjà fait. Un `apply` à ce
moment écraserait le fichier existant. Remettez la mémoire en place :

```bash
mv ~/memoire-de-cote.tfstate terraform.tfstate
terraform plan | tail -3
```

```text

Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

Avec son state, Terraform retrouve le fichier et ne propose plus rien. Retenez
ce geste : on ne supprime jamais un state, et on le sauvegarde comme une donnée
précieuse.

## 🔍 Exercice 3 : une modification faite à la main est détectée

Modifiez maintenant le fichier sans passer par Terraform, comme le ferait un
collègue pressé. Puis demandez un plan :

```bash
echo "serveur base" >> serveurs-tf.txt
terraform plan | grep -E "Refreshing|will be created|^Plan:"
```

```text
local_file.serveurs: Refreshing state... [id=e2d02c5d2e7969e543c19199005103b4cef156f9]
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

La ligne `Refreshing state` montre que Terraform relit l'objet réel avant de
planifier. Le provider `local` compare le contenu du fichier avec l'empreinte
gardée dans le state (l'`id` affiché). Elles ne correspondent plus : le
fichier n'est plus celui que Terraform a écrit, et il propose de le recréer.
Appliquez, puis regardez le fichier :

```bash
terraform apply -auto-approve | tail -1
cat serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
serveur web
```

La ligne ajoutée à la main a disparu. Terraform remet le réel au niveau du
code : c'est le code qui fait foi, pas la dernière modification manuelle.

## 🙈 Exercice 4 : une sortie sensible reste en clair dans le state

Ajoutez une sortie marquée `sensitive`, qui fabrique un jeton à partir de
l'`id` du fichier :

```bash
cat > sorties.tf <<'EOF'
output "jeton" {
  value     = "jeton-${local_file.serveurs.id}"
  sensitive = true
}
EOF
terraform apply -auto-approve | tail -3
terraform output
```

```text
Outputs:

jeton = <sensitive>
jeton = <sensitive>
```

L'écran masque la valeur, après `apply` comme avec `terraform output`.
Demandez-la explicitement, puis cherchez-la dans le state :

```bash
terraform output -raw jeton; echo
grep -c "jeton-" terraform.tfstate
```

```text
jeton-e2d02c5d2e7969e543c19199005103b4cef156f9
1
```

`-raw` donne la valeur en clair, et `grep` la trouve dans
`terraform.tfstate`. `sensitive` règle l'affichage, pas le stockage : le
state contient les secrets en clair. C'est une raison de plus pour le protéger,
et pour ne jamais le committer.

## 📖 Exercice 5 : lire un fichier sans le gérer

Une data source lit un objet qui existe déjà. Terraform s'en sert, mais il ne
le crée pas et ne le détruira pas. Dans un second répertoire d'essai, écrivez un
fichier à la main, puis une configuration qui le lit et recopie son contenu
dans un fichier géré :

```bash
mkdir -p ~/essai-lecture && cd ~/essai-lecture
echo "Nadia, poste 4412" > astreinte.txt
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

data "local_file" "astreinte" {
  filename = "${path.module}/astreinte.txt"
}

resource "local_file" "affiche" {
  filename = "${path.module}/affiche.txt"
  content  = "Ce soir, appelez : ${data.local_file.astreinte.content}"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve | grep -E "Reading|Read complete|Creating|Creation|Apply complete"
cat affiche.txt
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
data.local_file.astreinte: Reading...
data.local_file.astreinte: Read complete after 0s [id=8807653e8416fda5aa10803236dcd29a98952f08]
local_file.affiche: Creating...
local_file.affiche: Creation complete after 0s [id=965e4b602afefdbe7a7ffec624f3f936e3e41616]
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
Ce soir, appelez : Nadia, poste 4412
```

Deux blocs, mais un seul objet créé (`1 added`). Pour la data source,
Terraform écrit `Reading` et `Read complete`, jamais `Creating`. Regardez
maintenant comment le state range les deux :

```bash
terraform state list
terraform show -json | jq -r '.values.root_module.resources[] | "\(.mode)  \(.address)"'
```

```text
data.local_file.astreinte
local_file.affiche
data  data.local_file.astreinte
managed  local_file.affiche
```

Le state garde les deux, mais pas au même titre. Le champ `mode` les sépare :
`managed` pour ce que Terraform a créé et devra détruire, `data` pour ce qu'il
a seulement lu. L'adresse de la data source commence d'ailleurs par `data.`.
`astreinte.txt` n'appartient pas à Terraform : un `destroy` le laisserait en
place.

## 🧹 Nettoyage

Détruisez ce que Terraform a créé dans le premier répertoire, puis supprimez les
deux répertoires d'essai. Le second ne contient que des fichiers locaux : le
supprimer suffit. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~/essai-memoire
terraform destroy -auto-approve | tail -1
cd ~
rm -rf ~/essai-memoire ~/essai-lecture; ls -d ~/essai-* 2>/dev/null | wc -l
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
dsoxlab reset getting-started-terraform-overview
dsoxlab check getting-started-terraform-overview
```

```text
╭─ Résultat : getting-started-terraform-overview ─╮
│  0 / 100 pts                                    │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests                │
╰─────────────────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : compléter une configuration qui génère un nom,
l'écrit dans un rapport, lit un fichier sans le gérer, et prouver par le state
que Terraform garde la mémoire de ce qu'il a créé.

```bash
dsoxlab run getting-started-terraform-overview
dsoxlab challenge getting-started-terraform-overview
```
