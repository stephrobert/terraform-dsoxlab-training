# Une map d'objets, deux refus de for_each, une ressource comme collection

La leçon présente `for_each`, `each.key` et `each.value`, ses quatre
contraintes, l'adressage par clé, le splat qui ne marche plus et la migration
depuis `count`. Ce cours vous fait parcourir une map d'objets, provoquer les
deux refus que la plupart des tutoriels passent sous silence (un set de nombres
et une valeur sensible), et donner une ressource `for_each` comme collection à
une autre.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
environnements, des ports et des badges matérialisés par des fichiers. Le
challenge porte sur une liste de services déjà en production, que vous
migrerez seul, à la fin.

Page associée : [for_each en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/for-each-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-for-each
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2, les
providers `hashicorp/local` 2.9.1 et `hashicorp/random` 3.9.1, et jq 1.7.

## 🗺️ Exercice 1 : parcourir une map d'objets

Chaque environnement a son nombre de réplicas et son mode debug. Une map
d'objets porte les deux, et `each.value` donne accès à chaque attribut :

```bash
mkdir -p ~/essai-environnements && cd ~/essai-environnements
cat > main.tf <<'EOF'
variable "environnements" {
  type = map(object({
    replicas = number
    debug    = bool
  }))
  default = {
    dev     = { replicas = 1, debug = true }
    recette = { replicas = 2, debug = true }
    prod    = { replicas = 4, debug = false }
  }
}

resource "local_file" "config" {
  for_each = var.environnements
  filename = "${path.module}/conf/${each.key}.env"
  content  = "REPLICAS=${each.value.replicas}\nDEBUG=${each.value.debug}\n"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list
cat conf/prod.env
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
local_file.config["dev"]
local_file.config["prod"]
local_file.config["recette"]
REPLICAS=4
DEBUG=false
```

`each.key` donne le nom de l'environnement, `each.value.replicas` et
`each.value.debug` ses réglages. Passez la recette à 3 réplicas, sans toucher
aux autres :

```bash
terraform plan -input=false -var 'environnements={dev={replicas=1,debug=true},recette={replicas=3,debug=true},prod={replicas=4,debug=false}}' | grep -E "^  #|^Plan"
```

```text
  # local_file.config["recette"] must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
```

Seule l'instance `recette` change. Elle est remplacée et non modifiée parce
que le provider `local` recrée un fichier dont le contenu change. `dev` et
`prod` ne bougent pas : chaque instance est rattachée à sa clé.

## 🚫 Exercice 2 : un set de nombres, une valeur sensible

`for_each` accepte une map ou un set de **chaînes**. Essayez un set de ports :

```bash
cat > ports.tf <<'EOF'
resource "local_file" "port" {
  for_each = toset([8080, 8443])
  filename = "${path.module}/ports/${each.key}.txt"
  content  = "ouvert\n"
}
EOF
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Error: Invalid for_each set argument

  on ports.tf line 2, in resource "local_file" "port":
   2:   for_each = toset([8080, 8443])

The given "for_each" argument value is unsuitable: "for_each" supports maps
and sets of strings, but you have provided a set containing type number.
```

Convertissez chaque port en chaîne avec une expression `for` :

```bash
sed -i 's/toset(\[8080, 8443\])/toset([for p in [8080, 8443] : tostring(p)])/' ports.tf
grep for_each ports.tf
terraform plan -input=false 2>&1 | grep -E "^(Error|Plan)"
```

```text
  for_each = toset([for p in [8080, 8443] : tostring(p)])
Plan: 2 to add, 0 to change, 0 to destroy.
```

Deuxième refus : une variable marquée `sensitive`. Déclarez une liste
d'équipes sensible et parcourez-la :

```bash
cat > equipes.tf <<'EOF'
variable "equipes" {
  type      = set(string)
  default   = ["ops", "dev"]
  sensitive = true
}

resource "local_file" "equipe" {
  for_each = var.equipes
  filename = "${path.module}/equipes/${each.key}.txt"
  content  = "membre\n"
}
EOF
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Error: Invalid for_each argument

  on equipes.tf line 8, in resource "local_file" "equipe":
   8:   for_each = var.equipes
    ├────────────────
    │ var.equipes has a sensitive value

Sensitive values, or values derived from sensitive values, cannot be used as
for_each arguments. If used, the sensitive value could be exposed as a
resource instance key.
```

Les clés de `for_each` apparaissent dans les adresses, donc dans chaque plan :
une valeur sensible y serait exposée. Marquer une variable `sensitive` par
prudence peut donc casser une configuration qui marchait. Retirez ce fichier :

```bash
rm equipes.tf
```

## 🔗 Exercice 3 : une ressource comme collection

Créez un nom aléatoire par environnement, puis un badge par nom. La seconde
ressource prend directement la première comme collection :

```bash
cat > identites.tf <<'EOF'
resource "random_pet" "nom" {
  for_each = var.environnements
  length   = 2
}

resource "local_file" "badge" {
  for_each = random_pet.nom
  filename = "${path.module}/badges/${each.key}.txt"
  content  = "${each.key}=${each.value.id}\n"
}

output "noms" {
  value = values(random_pet.nom)[*].id
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list | grep -E "badge|random"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 8 added, 0 changed, 0 destroyed.
local_file.badge["dev"]
local_file.badge["prod"]
local_file.badge["recette"]
random_pet.nom["dev"]
random_pet.nom["prod"]
random_pet.nom["recette"]
```

Les 8 ressources sont les 3 noms, les 3 badges et les 2 ports de l'exercice 2.
Les badges reprennent les clés des noms. Dans `badge`, `each.value` est
l'instance `random_pet` entière, d'où `each.value.id`. Les deux ressources
partagent donc leurs clés sans les répéter, et un environnement ajouté à la
variable crée son nom et son badge ensemble. Lisez un badge et comptez les
noms :

```bash
cat badges/prod.txt
terraform output -json noms | jq length
```

```text
prod=desired-snail
3
```

Le nom est tiré au hasard : le vôtre sera différent. L'output passe par
`values()`, qui transforme la map d'instances en liste. Sur cette liste, le
splat `[*].id` redevient valide.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-environnements; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-for-each
dsoxlab check write-code-for-each
```

```text
╭─ Résultat : write-code-for-each ──╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests  │
╰───────────────────────────────────╯
```

0 sur 9 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : ajouter un service au milieu d'une liste déjà en
production, sans détruire ni recréer ceux qui tournent.

```bash
dsoxlab run write-code-for-each
dsoxlab challenge write-code-for-each
```
