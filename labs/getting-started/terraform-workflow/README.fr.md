# Lire un plan avant de l'appliquer

La leçon déroule le cycle `init`, `plan`, `apply`, `destroy`, et conseille
d'enregistrer le plan sans montrer comment le lire. Ce cours vous fait lire les
actions d'un plan dans son JSON, inverser l'ordre d'un remplacement avec
`create_before_destroy`, et constater une modification faite hors de Terraform
sans la corriger, avec `-refresh-only`.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
ressources `terraform_data` et un `local_file`, pilotés par une variable
`palier`. Le challenge porte sur une autre configuration et une autre
variable, que vous traiterez seul, à la fin.

Page associée : [Le workflow Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-terraform-workflow
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2, le
provider `hashicorp/local` 2.9.1 et jq 1.7.

## 🔬 Exercice 1 : lire les actions d'un plan dans son JSON

Écrivez une variable `palier` et deux ressources qui en dépendent. La première
la reçoit dans `input`, la seconde dans `triggers_replace` :

```bash
mkdir -p ~/essai-workflow && cd ~/essai-workflow
cat > main.tf <<'EOF'
variable "palier" {
  type    = string
  default = "bronze"
}

resource "terraform_data" "tarif" {
  input = var.palier
}

resource "terraform_data" "carte" {
  triggers_replace = var.palier
}
EOF
terraform init -input=false | grep successfully
terraform apply -var palier=argent -auto-approve | tail -1
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Préparez le passage au palier `or`, et enregistrez le plan :

```bash
terraform plan -var palier=or -out=essai.tfplan | grep -E "^  # |^Plan:"
```

```text
  # terraform_data.carte must be replaced
  # terraform_data.tarif will be updated in-place
Plan: 1 to add, 1 to change, 1 to destroy.
```

Ce texte est fait pour un humain. Un script, lui, lit le plan converti en JSON
par `terraform show -json`. Chaque ressource touchée y figure dans
`resource_changes`, avec la liste de ses actions :

```bash
terraform show -json essai.tfplan > essai.json
jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}' essai.json
```

```text
{"adresse":"terraform_data.carte","actions":["delete","create"]}
{"adresse":"terraform_data.tarif","actions":["update"]}
```

`["update"]` est une modification en place. `["delete", "create"]` est un
remplacement : deux actions pour une seule ressource. C'est ce champ qu'un
outil de revue ou une CI interroge pour décider si un plan détruit quelque
chose. Appliquez le plan enregistré :

```bash
terraform apply essai.tfplan | tail -1
```

```text
Apply complete! Resources: 1 added, 1 changed, 1 destroyed.
```

## 🔄 Exercice 2 : créer le remplaçant avant de détruire l'ancien

Par défaut, Terraform détruit d'abord, puis crée. Pendant ce temps, l'objet
n'existe plus. `create_before_destroy` inverse l'ordre. Ajoutez une ressource
`badge` qui le demande, et revenez au palier `argent` pour la créer :

```bash
cat >> main.tf <<'EOF'

resource "terraform_data" "badge" {
  triggers_replace = var.palier

  lifecycle {
    create_before_destroy = true
  }
}
EOF
terraform apply -var palier=argent -auto-approve | tail -1
```

```text
Apply complete! Resources: 2 added, 1 changed, 1 destroyed.
```

Le badge est créé, et les deux autres ressources reviennent au palier
`argent`. Préparez maintenant le passage à `or` :

```bash
terraform plan -var palier=or -out=essai.tfplan | grep -E "^  # |^Plan:"
terraform show -json essai.tfplan | jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}'
```

```text
  # terraform_data.badge must be replaced
  # terraform_data.carte must be replaced
  # terraform_data.tarif will be updated in-place
Plan: 2 to add, 1 to change, 2 to destroy.
{"adresse":"terraform_data.badge","actions":["create","delete"]}
{"adresse":"terraform_data.carte","actions":["delete","create"]}
{"adresse":"terraform_data.tarif","actions":["update"]}
```

Le texte annonce deux remplacements identiques. Le JSON les distingue :
`["create","delete"]` pour le badge, `["delete","create"]` pour la carte.
Appliquez, et regardez l'ordre des opérations :

```bash
terraform apply essai.tfplan | grep -E "Creating|Destroying|Apply complete"
```

```text
terraform_data.carte: Destroying... [id=8251d43f-658a-6526-11b1-d434b261e23f]
terraform_data.badge: Creating...
terraform_data.carte: Creating...
terraform_data.badge (deposed object d5680d68): Destroying... [id=7454aaef-8bf9-ab99-a18a-8c2c5be37415]
Apply complete! Resources: 2 added, 1 changed, 2 destroyed.
```

La carte est détruite avant d'être recréée. Le nouveau badge est créé d'abord.
L'ancien, marqué `deposed` (écarté), n'est détruit qu'à la fin. Sur un vrai
service, c'est ce qui évite une coupure. Vos identifiants seront différents.

## 🔍 Exercice 3 : constater une dérive sans la corriger

Ajoutez un fichier géré par Terraform, puis supprimez-le à la main :

```bash
cat > fichier.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "note" {
  filename = "${path.module}/note.txt"
  content  = "palier ${var.palier}\n"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -var palier=or -auto-approve | tail -1
rm note.txt
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Un `plan` normal proposerait de recréer le fichier. Parfois, vous voulez
seulement que Terraform prenne acte de la réalité, par exemple pour un objet
supprimé volontairement. C'est le rôle de `-refresh-only` :

```bash
terraform plan -var palier=or -refresh-only | grep -E "has been deleted|^  # |would update|refresh-only"
```

```text
  # local_file.note has been deleted
This is a refresh-only plan, so Terraform will not take any actions to undo
```

Le plan constate la suppression et ne propose aucune action pour la défaire.
Appliquez-le, puis regardez le state et un plan normal :

```bash
terraform apply -var palier=or -refresh-only -auto-approve | tail -1
terraform state list
terraform plan -var palier=or | grep -E "^  # |^Plan:"
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
terraform_data.badge
terraform_data.carte
terraform_data.tarif
  # local_file.note will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`local_file.note` a quitté le state : Terraform a enregistré la suppression
sans rien toucher. Mais le fichier est toujours décrit dans le code, donc le
plan suivant propose de le créer. `-refresh-only` met le state à jour, il ne
change pas ce que vous avez déclaré.

## 🧹 Nettoyage

Détruisez ce que Terraform a créé, puis supprimez le répertoire d'essai. La
dernière commande compte les répertoires d'essai qui restent :

```bash
terraform destroy -var palier=or -auto-approve | tail -1
cd ~
rm -rf ~/essai-workflow; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 3 destroyed.
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-terraform-workflow
dsoxlab check getting-started-terraform-workflow
```

```text
╭─ Résultat : getting-started-terraform-workflow ─╮
│  0 / 100 pts                                    │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests                │
╰─────────────────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : changer une variable dont dépendent cinq ressources,
enregistrer le plan, classer chaque ressource touchée entre modification en
place et remplacement, puis appliquer ce plan-là.

```bash
dsoxlab run getting-started-terraform-workflow
dsoxlab challenge getting-started-terraform-workflow
```
