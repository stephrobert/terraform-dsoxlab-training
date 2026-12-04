# Ce que Terraform fait d'un nom de ressource, d'un plan et d'un provisioner

La leçon présente le bloc `resource`, l'adresse qui sert de clé au state, et les
quatre opérations qu'un plan peut proposer. Ce cours vous fait constater trois
conséquences que la leçon annonce sans les montrer : renommer une ressource la
recrée, `plan -detailed-exitcode` répond par un code qu'un script peut tester,
et un provisioner qui échoue laisse une ressource marquée à remplacer.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
un `local_file` et un `terraform_data`. Le challenge porte sur quatre autres
ressources et sur leurs dépendances, que vous traiterez seul, à la fin.

Page associée : [Déclarer des ressources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/declarer-ressources/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-declare-resources
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 (le 4 décembre pour
l'exercice 4) avec Terraform 1.17.2, le
provider `hashicorp/local` 2.9.1 et jq 1.7.

## 🏷️ Exercice 1 : renommer une ressource la recrée

Créez un fichier géré par une ressource nommée `carnet` :

```bash
mkdir -p ~/essai-ressources && cd ~/essai-ressources
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "carnet" {
  filename = "${path.module}/carnet.txt"
  content  = "premiere ligne\n"
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
terraform state list
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
local_file.carnet
```

Renommez la ressource en `registre`, sans rien changer d'autre. Le fichier, son
nom et son contenu restent identiques :

```bash
sed -i 's/"carnet" {/"registre" {/' main.tf
grep resource main.tf
terraform plan -out=essai.tfplan | grep -E "^  # |^Plan:"
terraform show -json essai.tfplan | jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}'
```

```text
resource "local_file" "registre" {
  # local_file.carnet will be destroyed
  # (because local_file.carnet is not in configuration)
  # local_file.registre will be created
Plan: 1 to add, 0 to change, 1 to destroy.
{"adresse":"local_file.carnet","actions":["delete"]}
{"adresse":"local_file.registre","actions":["create"]}
```

Terraform ne voit pas un renommage. Il voit une adresse qui disparaît du code,
donc un objet à détruire, et une nouvelle adresse, donc un objet à créer.
Appliquez :

```bash
terraform apply essai.tfplan | grep -E "Destroying|Creating|Apply complete"
terraform state list; cat carnet.txt
```

```text
local_file.carnet: Destroying... [id=50148a436563d7db4f65c28e98df242f3e4cb4ae]
local_file.registre: Creating...
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
local_file.registre
premiere ligne
```

Le fichier a été supprimé, puis réécrit à l'identique. Sur un fichier, c'est
sans conséquence. Sur une base de données, c'est une perte de données. Le bloc
`moved`, vu plus loin dans le parcours, sert à renommer sans détruire.

## 🔢 Exercice 2 : le code de sortie d'un plan

Dans un script ou une CI, on ne lit pas la sortie du plan, on teste son code de
sortie. `-detailed-exitcode` en donne trois. La configuration vient d'être
appliquée :

```bash
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text
code : 0
```

0 : rien à faire. Modifiez le contenu du fichier dans le code :

```bash
sed -i 's/premiere ligne/deuxieme ligne/' main.tf
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text
code : 2
```

2 : des changements attendent un `apply`. Ajoutez une ressource avec une faute
dans un nom d'argument :

```bash
cat >> main.tf <<'EOF'

resource "local_file" "casse" {
  filename = "x"
  contenu  = "y"
}
EOF
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text

Error: Unsupported argument

  on main.tf line 17, in resource "local_file" "casse":
  17:   contenu  = "y"

An argument named "contenu" is not expected here. Did you mean "content"?
code : 1
```

1 : le plan a échoué. L'erreur s'affiche malgré le `> /dev/null`, parce que
Terraform l'écrit sur la sortie d'erreur. Un script qui ne teste que « 0 ou
autre chose » confondrait une configuration cassée avec des changements en
attente. Il faut distinguer 1 et 2.

## 🪝 Exercice 3 : un provisioner qui échoue

Un provisioner `local-exec` lance une commande sur votre poste après la
création. Écrivez-en un qui exige un fichier `feu-vert.txt`, absent pour
l'instant :

```bash
mkdir -p ~/essai-provisioner && cd ~/essai-provisioner
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "v1"

  provisioner "local-exec" {
    command = "test -f feu-vert.txt"
  }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve 2>&1 | grep -E "Creating|Provisioning|Executing|Error"
```

```text
Terraform has been successfully initialized!
terraform_data.livraison: Creating...
terraform_data.livraison: Provisioning with 'local-exec'...
terraform_data.livraison (local-exec): Executing: ["/bin/sh" "-c" "test -f feu-vert.txt"]
Error: local-exec provisioner error
Error running command 'test -f feu-vert.txt': exit status 1. Output: 
```

`2>&1` envoie la sortie d'erreur dans le tube, pour que `grep` filtre aussi le
message d'erreur. L'`apply` échoue. Regardez pourtant le state :

```bash
terraform state list
terraform show -json | jq -c '.values.root_module.resources[] | {adresse: .address, tainted: .tainted}'
```

```text
terraform_data.livraison
{"adresse":"terraform_data.livraison","tainted":true}
```

La ressource a été créée, puis le provisioner a échoué. Terraform la garde dans
le state, marquée `tainted` (abîmée) : il ne sait pas dans quel état la
commande l'a laissée. Créez le fichier attendu, et regardez le plan :

```bash
touch feu-vert.txt
terraform plan | grep -E "^  # |^Plan:"
terraform apply -auto-approve | grep -E "Destroying|Creating|Provisioning|Apply complete"
terraform plan | grep -E "^Plan:|No changes"
```

```text
  # terraform_data.livraison is tainted, so must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
terraform_data.livraison: Destroying... [id=b429b9cf-ed83-7a8e-1d0b-adaf0ab22ddb]
terraform_data.livraison: Creating...
terraform_data.livraison: Provisioning with 'local-exec'...
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
No changes. Your infrastructure matches the configuration.
```

Le code n'a pas changé, et pourtant le plan remplace la ressource. Une
ressource `tainted` est toujours détruite et recréée, provisioner compris. C'est
une des raisons pour lesquelles la documentation réserve les provisioners aux
cas qu'aucune ressource ne couvre. Votre identifiant sera différent.

## 🔄 Exercice 4 : créer le remplaçant avant de détruire l'ancien

Quand une ressource doit être remplacée, Terraform détruit d'abord l'ancienne,
puis crée la nouvelle. Entre les deux, l'objet n'existe plus. Le bloc
`lifecycle` règle le comportement d'une ressource, et `create_before_destroy`
inverse cet ordre. Écrivez deux ressources remplacées par le même changement,
une seule avec la règle :

```bash
mkdir -p ~/essai-ordre && cd ~/essai-ordre
cat > main.tf <<'EOF'
variable "edition" {
  type    = number
  default = 1
}

resource "terraform_data" "affiche" {
  triggers_replace = var.edition
}

resource "terraform_data" "badge" {
  triggers_replace = var.edition

  lifecycle {
    create_before_destroy = true
  }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Passez à l'édition 2, enregistrez le plan et lisez les actions de chaque
ressource dans son JSON :

```bash
terraform plan -var edition=2 -out=ordre.tfplan | grep -E "^  # |^Plan:"
terraform show -json ordre.tfplan | jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}'
```

```text
  # terraform_data.affiche must be replaced
  # terraform_data.badge must be replaced
Plan: 2 to add, 0 to change, 2 to destroy.
{"adresse":"terraform_data.affiche","actions":["delete","create"]}
{"adresse":"terraform_data.badge","actions":["create","delete"]}
```

Le texte annonce deux remplacements identiques. Le JSON donne l'ordre :
`["delete","create"]` pour l'affiche, `["create","delete"]` pour le badge.
Appliquez et regardez les opérations :

```bash
terraform apply ordre.tfplan | grep -E "Creating|Destroying|Apply complete"
```

```text
terraform_data.affiche: Destroying... [id=35d305e8-abe1-45f6-5d83-c9831b25e8ce]
terraform_data.badge: Creating...
terraform_data.badge (deposed object fac53322): Destroying... [id=87b86fe3-86dd-161b-3e8a-09921d6e4d69]
terraform_data.affiche: Creating...
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

Les deux ressources avancent en parallèle, donc les lignes se mélangent.
Suivez-les une par une. L'affiche est détruite, puis recréée. Le nouveau badge
est créé d'abord, et l'ancien, marqué `deposed` (écarté), n'est détruit
qu'ensuite. Sur un vrai service, c'est ce qui évite une coupure. Vos
identifiants seront différents.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les deux répertoires d'essai :
les fichiers, le state et les providers téléchargés. Supprimez-les. La dernière
commande compte les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-ressources ~/essai-provisioner ~/essai-ordre; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-declare-resources
dsoxlab check write-code-declare-resources
```

```text
╭─ Résultat : write-code-declare-resources ─╮
│  0 / 100 pts                              │
│  ░░░░░░░░░░░░░░░░░░░░  0/7 tests          │
╰───────────────────────────────────────────╯
```

0 sur 7 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : déclarer quatre ressources, les relier par des
références et par un seul `depends_on` justifié, et obtenir pour chacune
l'opération voulue quand une variable change.

```bash
dsoxlab run write-code-declare-resources
dsoxlab challenge write-code-declare-resources
```
