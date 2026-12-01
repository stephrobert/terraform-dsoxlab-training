# Piloter Terraform sans confirmation, comme un script

La leçon passe en revue les commandes de la CLI et leurs options, sur des
exemples libvirt. Ce cours vous fait jouer celles qu'un script ou une CI
utilise, sur des objets locaux. Vous appliquerez un plan enregistré et verrez
quand il est périmé, vous forcerez un remplacement avec `-replace`, vous
verrez l'avertissement de `-target`, et vous lirez les trois codes retour de
`plan -detailed-exitcode` depuis un autre répertoire.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec un
`random_pet` et un `terraform_data`. Le challenge porte sur une autre
configuration, avec ses propres défauts, que vous corrigerez seul, à la fin.

Page associée : [La CLI Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/cli-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-cli-terraform
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et le provider `hashicorp/random` 3.9.1.

## 🧾 Exercice 1 : appliquer un plan enregistré, une seule fois

Écrivez une petite configuration : un nom tiré au hasard, et un badge construit
à partir de ce nom.

```bash
mkdir -p ~/essai-cli && cd ~/essai-cli
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

resource "random_pet" "equipe" {
  length = 2
}

resource "terraform_data" "badge" {
  input = "badge-${random_pet.equipe.id}"
}

output "badge" {
  value = terraform_data.badge.output
}
EOF
terraform init -input=false | grep successfully
```

```text
Terraform has been successfully initialized!
```

Enregistrez le plan dans un fichier avec `-out`, puis appliquez ce fichier :

```bash
terraform plan -out=essai.tfplan | tail -2
terraform apply essai.tfplan | grep -E "Apply complete|^badge"
```

```text
To perform exactly these actions, run the following command to apply:
    terraform apply "essai.tfplan"
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
badge = "badge-wired-weasel"
```

`apply` n'a demandé aucune confirmation : appliquer un plan enregistré, c'est
déjà l'avoir validé. C'est le schéma d'une CI. Un job produit le plan, une
personne le relit, un autre job applique exactement ce fichier. Votre nom sera
différent, il est tiré au hasard. Rejouez maintenant le même fichier :

```bash
terraform apply essai.tfplan
```

```text

Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

Un plan enregistré ne s'applique qu'une fois. Il a été calculé sur un state
précis. Dès que ce state change, ici par le premier `apply`, Terraform refuse
de l'appliquer. Un plan relu le matin ne peut donc pas s'appliquer le soir sur
une infrastructure qui a bougé entre-temps.

## 🔁 Exercice 2 : forcer un remplacement, et l'avertissement de -target

`-replace` recrée une ressource sans toucher au code. C'est utile quand un
objet est abîmé alors que sa configuration est juste. Regardez d'abord le plan :

```bash
terraform plan -replace=random_pet.equipe | grep -E "will be replaced|as requested|update in-place|^Plan:"
```

```text
  ~ update in-place
  # random_pet.equipe will be replaced, as requested
Plan: 1 to add, 1 to change, 1 to destroy.
```

`as requested` : ce remplacement vient de votre option, pas d'un changement
de code. Notez la seconde action. Le badge est modifié en place
(`1 to change`), parce qu'il est construit à partir du nom. Remplacer une
ressource touche aussi tout ce qui en dépend. Comparez avec `-target`, qui
limite le plan à une seule ressource :

```bash
terraform plan -target=terraform_data.badge -replace=terraform_data.badge | grep -E "Warning|targeting|^Plan:"
```

```text
Plan: 1 to add, 0 to change, 1 to destroy.
Warning: Resource targeting is in effect
```

Terraform avertit : avec `-target`, le plan ne regarde plus toute la
configuration, et le state peut finir incohérent. Réservez-le au dépannage.
Appliquez maintenant le remplacement du nom :

```bash
terraform apply -replace=random_pet.equipe -auto-approve | grep -E "Apply complete|^badge"
```

```text
Apply complete! Resources: 1 added, 1 changed, 1 destroyed.
badge = "badge-touching-airedale"
```

Un nouveau nom a été tiré, et le badge a suivi.

## 🚦 Exercice 3 : lire le code retour d'un plan

Un script ne lit pas le texte d'un plan, il lit son code retour. Avec
`-detailed-exitcode`, `plan` sort en 0 s'il n'y a rien à faire, en 2 s'il y a
des changements, et en 1 en cas d'erreur. `-chdir` lance Terraform sur un
répertoire sans y entrer, comme le fait un script. Placez-vous dans votre
dossier personnel :

```bash
cd ~
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
sed -i 's/length = 2/length = 3/' essai-cli/main.tf
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
```

```text
code 0
code 2
```

Rien à faire : 0. Le nom passe à trois mots, ce qui demande un remplacement :
2. Provoquez maintenant une erreur, en écrivant un mot à la place d'un nombre :

```bash
sed -i 's/length = 3/length = trois/' essai-cli/main.tf
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
```

```text

Error: Invalid reference

  on main.tf line 11, in resource "random_pet" "equipe":
  11:   length = trois

A reference to a resource type must be followed by at least one attribute
access, specifying the resource name.
code 1
```

Code 1. Le message s'affiche malgré `> /dev/null`, parce que Terraform écrit
ses erreurs sur la sortie d'erreur. Il dit aussi comment Terraform a lu `trois`
: un mot sans guillemets est une référence, ici vers un type de ressource
inconnu. Sans `-detailed-exitcode`, un plan qui propose des changements sort
en 0, comme un plan vide : un script ne pourrait pas les distinguer. Remettez
la valeur de départ :

```bash
sed -i 's/length = trois/length = 2/' essai-cli/main.tf
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
```

```text
code 0
```

## 🧹 Nettoyage

Détruisez ce que Terraform a créé, puis supprimez le répertoire d'essai. La
dernière commande compte les répertoires d'essai qui restent :

```bash
terraform -chdir=essai-cli destroy -auto-approve | tail -1
rm -rf ~/essai-cli; ls -d ~/essai-* 2>/dev/null | wc -l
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
dsoxlab reset getting-started-cli-terraform
dsoxlab check getting-started-cli-terraform
```

```text
╭─ Résultat : getting-started-cli-terraform ─╮
│  0 / 100 pts                               │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests           │
╰────────────────────────────────────────────╯
```

0 sur 5 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : corriger trois défauts d'une configuration sans
changer ce qu'elle produit, puis mener toute la chaîne, de `init` à `apply`,
sans une seule confirmation.

```bash
dsoxlab run getting-started-cli-terraform
dsoxlab challenge getting-started-cli-terraform
```
