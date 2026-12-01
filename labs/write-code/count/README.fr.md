# Un count connu au plan, un module multiplié, un count ajouté sans rien détruire

La leçon présente `count`, l'adressage par index, le splat, le piège du
décalage d'index, la migration vers `for_each` et le `count` conditionnel. Elle
cite aussi trois cas sans les faire pratiquer : un `count` qui dépend d'une
valeur inconnue au plan, un `count` posé sur un module, et l'ajout de
`count = 1` à une ressource déjà créée. Ce cours vous les fait jouer.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
disques, des volumes et un journal matérialisés par des fichiers. Le challenge
porte sur des services, des workers et un rapport, que vous traiterez seul, à
la fin.

Page associée : [count en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/count-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-count
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et les providers `hashicorp/local` 2.9.1 et
`hashicorp/random` 3.9.1.

## 🎲 Exercice 1 : un count que Terraform ne peut pas prévoir

Le nombre de disques est tiré au hasard par une ressource `random_integer` :

```bash
mkdir -p ~/essai-compteurs && cd ~/essai-compteurs
cat > tirage.tf <<'EOF'
resource "random_integer" "nb_disques" {
  min = 1
  max = 3
}

resource "local_file" "disque" {
  count    = random_integer.nb_disques.result
  filename = "${path.module}/disques/disque-${count.index}.img"
  content  = "vide\n"
}
EOF
terraform init -input=false | grep successfully
terraform version | grep provider
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Terraform has been successfully initialized!
+ provider registry.terraform.io/hashicorp/local v2.9.1
+ provider registry.terraform.io/hashicorp/random v3.9.1
Error: Invalid count argument

  on tirage.tf line 7, in resource "local_file" "disque":
   7:   count    = random_integer.nb_disques.result

The "count" value depends on resource attributes that cannot be determined
until apply, so Terraform cannot predict how many instances will be created.
To work around this, use the -target argument to first apply only the
resources that the count depends on.
```

Le tirage n'a lieu qu'à l'apply, et le plan doit savoir combien d'instances il
crée. Le message propose `-target`, qui contourne le problème en appliquant en
deux fois. La vraie correction est de fonder `count` sur une valeur connue au
plan, comme une variable :

```bash
cat > tirage.tf <<'EOF'
variable "nb_disques" {
  type    = number
  default = 2
}

resource "local_file" "disque" {
  count    = var.nb_disques
  filename = "${path.module}/disques/disque-${count.index}.img"
  content  = "vide\n"
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
local_file.disque[0]
local_file.disque[1]
```

## 🧩 Exercice 2 : trois instances d'un module

`count` se pose aussi sur un bloc `module`. Écrivez un petit module local qui
crée une étiquette de volume et expose son chemin :

```bash
mkdir -p modules/volume
cat > modules/volume/main.tf <<'EOF'
variable "nom" {
  type = string
}

resource "local_file" "etiquette" {
  filename = "${path.root}/volumes/${var.nom}.txt"
  content  = "volume=${var.nom}\n"
}

output "chemin" {
  value = local_file.etiquette.filename
}
EOF
```

Appelez-le trois fois avec `count`, et exposez les trois chemins par un splat
sur le module :

```bash
cat > volumes.tf <<'EOF'
module "volume" {
  source = "./modules/volume"
  count  = 3
  nom    = "vol-${count.index}"
}

output "chemins_volumes" {
  value = module.volume[*].chemin
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve -input=false | sed -n '/^Apply/,$p'
terraform state list | grep module
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.

Outputs:

chemins_volumes = [
  "./volumes/vol-0.txt",
  "./volumes/vol-1.txt",
  "./volumes/vol-2.txt",
]
module.volume[0].local_file.etiquette
module.volume[1].local_file.etiquette
module.volume[2].local_file.etiquette
```

Un nouveau module demande un `init`. L'index se place sur le module,
`module.volume[1]`, et chaque instance porte sa propre copie des ressources du
module. Le splat `module.volume[*].chemin` lit un output de chaque instance,
comme `ressource[*].attribut` le fait pour une ressource.

## ➕ Exercice 3 : ajouter count à une ressource existante

Créez un journal sans `count` :

```bash
cat > journal.tf <<'EOF'
resource "local_file" "journal" {
  filename = "${path.module}/journal.log"
  content  = "demarrage\n"
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Son adresse est `local_file.journal`. Ajoutez-lui `count = 1`, qui la fait
passer à `local_file.journal[0]` :

```bash
sed -i 's|^resource "local_file" "journal" {|resource "local_file" "journal" {\n  count    = 1|' journal.tf
cat journal.tf
terraform plan -input=false | grep -E "has moved|^Plan"
```

```text
resource "local_file" "journal" {
  count    = 1
  filename = "${path.module}/journal.log"
  content  = "demarrage\n"
}
  # local_file.journal has moved to local_file.journal[0]
Plan: 0 to add, 0 to change, 0 to destroy.
```

L'adresse change, et pourtant rien n'est détruit : Terraform fait le lien seul
entre `journal` et `journal[0]`, sans bloc `moved`. Appliquez :

```bash
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list | grep journal
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
local_file.journal[0]
```

Ce déplacement automatique ne vaut que pour ce cas, une adresse sans index
vers l'index 0. Quand il faut deviner une clé, comme en passant à `for_each`,
Terraform ne fait plus le lien seul.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-compteurs; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-count
dsoxlab check write-code-count
```

```text
╭─── Résultat : write-code-count ───╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : constater le décalage d'index sur une liste de
services, migrer sans rien détruire, et choisir pour chaque ressource le bon
moyen d'en créer plusieurs, ou aucune.

```bash
dsoxlab run write-code-count
dsoxlab challenge write-code-count
```
