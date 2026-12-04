# Ce que fait le cycle Terraform quand tout ne se passe pas bien

La leçon déroule le cycle `init`, `plan`, `apply`, `destroy` dans le cas où
tout marche. Ce cours regarde trois situations qu'elle ne montre pas : un
`apply` qui échoue à mi-chemin, un `apply` lancé sans personne pour répondre
`yes`, et un objet supprimé hors de Terraform, que l'on veut seulement
enregistrer, avec `-refresh-only`.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
ressources `terraform_data` et des fichiers `local_file`. Le challenge porte
sur une autre configuration et une autre question, que vous traiterez seul, à
la fin.

Page associée : [Le workflow Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-terraform-workflow
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours.

Les sorties ont été relevées le 4 décembre 2026 avec Terraform 1.17.2 et le
provider `hashicorp/local` 2.9.1. Les identifiants affichés changent à chaque
création : les vôtres seront différents.

## 💥 Exercice 1 : un apply qui échoue à mi-chemin

Écrivez trois ressources. La troisième doit écrire un fichier dans un dossier
`archives`. Créez ensuite, à la place de ce dossier, un simple fichier qui
porte le même nom :

```bash
mkdir -p ~/essai-workflow && cd ~/essai-workflow
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "terraform_data" "ticket" {
  input = "ouvert"
}

resource "local_file" "accueil" {
  filename = "${path.module}/accueil.txt"
  content  = "bienvenue\n"
}

resource "local_file" "consigne" {
  filename = "${path.module}/archives/consigne.txt"
  content  = "ne pas toucher\n"
}
EOF
echo "pas un dossier" > archives
terraform init -input=false | grep -E "Installed|successfully"
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Le plan ne voit aucun problème : il ne regarde pas le disque à l'avance.
Appliquez, en ne gardant que les lignes utiles :

```bash
terraform apply -auto-approve 2>&1 | grep -E "complete|Error|not a directory"
```

```text
terraform_data.ticket: Creation complete after 0s [id=ac4bb65e-951d-ab47-9c24-c5bc617a8e5e]
local_file.accueil: Creation complete after 0s [id=7ab47ee546d06b64fe545793dab7c7bfba841d0c]
│ Error: Create local file error
│ +Original Error: open ./archives/consigne.txt: not a directory
```

Deux ressources sont créées, la troisième échoue. Terraform ne revient pas en
arrière : un `apply` n'est pas tout ou rien. Le state garde ce qui a réussi :

```bash
terraform state list
```

```text
local_file.accueil
terraform_data.ticket
```

Corrigez la cause, puis demandez un plan :

```bash
rm archives
terraform plan | grep -E "^  # |^Plan:"
```

```text
  # local_file.consigne will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

Le plan ne propose que la ressource manquante. Les deux autres sont déjà dans
le state, Terraform ne les recrée pas. Relancez l'apply :

```bash
terraform apply -auto-approve | tail -1
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Après un apply en échec, on ne nettoie pas à la main ce qui a été créé : on
corrige la cause et on relance. Le state sait où reprendre.

## 🤖 Exercice 2 : un apply sans personne pour répondre

Sans `-auto-approve`, `terraform apply` affiche le plan puis attend que
quelqu'un tape `yes`. Dans une CI ou un script, personne ne répond. Ajoutez une
ressource, puis lancez l'apply en lui donnant une entrée vide, comme le fait
une CI :

```bash
cat >> main.tf <<'EOF'

resource "terraform_data" "rappel" {
  input = "lundi"
}
EOF
terraform apply < /dev/null 2>&1 | grep Error
```

```text
│ Error: error asking for approval: EOF
```

`EOF` veut dire que l'entrée s'est terminée sans réponse. Terraform s'arrête
en erreur, avec le code de sortie 1, et ne crée rien. Essayez maintenant une
réponse qui n'est pas `yes` :

```bash
echo non | terraform apply | tail -2
```

```text
  Enter a value: 
Apply cancelled.
```

Terraform l'annonce juste avant la question : `Only 'yes' will be accepted to
approve`. Toute autre réponse annule l'apply, là aussi avec le code 1.
Vérifiez que la ressource n'existe pas :

```bash
terraform state list
```

```text
local_file.accueil
local_file.consigne
terraform_data.ticket
```

`terraform_data.rappel` n'y est pas. Envoyez enfin la bonne réponse :

```bash
echo yes | terraform apply | tail -1
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Dans un script, ne comptez pas sur ce `echo yes` : il approuve un plan que
personne n'a lu. Les deux voies propres sont `-auto-approve`, quand le plan a
été relu ailleurs, ou un plan enregistré, que montre la leçon.

## 🔍 Exercice 3 : enregistrer une suppression sans la corriger

Supprimez à la main un fichier que Terraform gère :

```bash
rm accueil.txt
```

Un `plan` normal proposerait de recréer le fichier. Parfois, vous voulez
seulement que Terraform prenne acte de la réalité, par exemple pour un objet
supprimé volontairement. C'est le rôle de `-refresh-only` :

```bash
terraform plan -refresh-only | grep -E "has been deleted|refresh-only"
```

```text
  # local_file.accueil has been deleted
This is a refresh-only plan, so Terraform will not take any actions to undo
```

Le plan constate la suppression et ne propose aucune action pour la défaire.
Appliquez-le, puis regardez le state et un plan normal :

```bash
terraform apply -refresh-only -auto-approve | tail -1
terraform state list
terraform plan | grep -E "^  # |^Plan:"
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
local_file.consigne
terraform_data.rappel
terraform_data.ticket
  # local_file.accueil will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`local_file.accueil` a quitté le state : Terraform a enregistré la suppression
sans rien toucher. Mais le fichier est toujours décrit dans le code, donc le
plan suivant propose de le créer. `-refresh-only` met le state à jour, il ne
change pas ce que vous avez déclaré. Pour que le fichier disparaisse pour de
bon, il faut aussi retirer son bloc du code.

## 🧹 Nettoyage

Toutes les ressources de l'essai sont locales : supprimer le répertoire
supprime aussi les fichiers créés et le state. La dernière commande compte les
répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-workflow; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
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
