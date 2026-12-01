# Le piège de count = 0, des messages qui citent la valeur, un check qui ne lit rien

La leçon présente les quatre niveaux de validation : `validation`,
`precondition`, `postcondition` et bloc `check`. Elle signale qu'une
`precondition` n'est jamais évaluée sur une ressource à zéro instance, sans le
faire constater. Ce cours vous fait vivre ce piège et sa correction, écrire
plusieurs règles sur une même variable avec des messages qui citent la valeur
refusée, et voir ce que fait un bloc `check` quand son data source ne peut rien
lire.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
variables `replicas`, `zone` et `port` et des ressources `terraform_data`. Le
challenge porte sur d'autres variables et fait coexister les quatre niveaux :
vous l'écrirez seul, à la fin.

Page associée : [Les conditions personnalisées](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/custom-conditions/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-validation-check-preconditions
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

## 🕳️ Exercice 1 : une precondition muette à zéro instance

Une ressource en `count` porte une `precondition` : la zone doit être
renseignée.

```bash
mkdir -p ~/essai-garde && cd ~/essai-garde
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 1
}

variable "zone" {
  type    = string
  default = ""
}

resource "terraform_data" "replica" {
  count = var.replicas
  input = "replica-${count.index}"

  lifecycle {
    precondition {
      condition     = var.zone != ""
      error_message = "La zone doit être renseignée."
    }
  }
}
EOF
terraform init -input=false | grep successfully
terraform plan -input=false 2>&1 | grep -E "^Error|renseignée"
```

```text
Terraform has been successfully initialized!
Error: Resource precondition failed
La zone doit être renseignée.
```

Avec un réplica, la zone vide est refusée. Passez à zéro réplica, la zone
toujours vide :

```bash
terraform plan -input=false -var replicas=0 2>&1 | grep -E "^(Error|No changes)"
```

```text
No changes. Your infrastructure matches the configuration.
```

Le plan passe. La `precondition` est évaluée pour chaque instance, et il n'y en
a aucune : la règle n'est plus vérifiée du tout. Quand une règle porte sur une
entrée et doit tenir quel que soit le nombre d'instances, sa place est dans la
`validation` de la variable. Réécrivez `main.tf` :

```bash
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 1
}

variable "zone" {
  type    = string
  default = ""

  validation {
    condition     = var.zone != ""
    error_message = "La zone doit être renseignée."
  }
}

resource "terraform_data" "replica" {
  count = var.replicas
  input = "replica-${count.index}"
}
EOF
terraform plan -input=false -var replicas=0 2>&1 | grep -E "^(Error|No changes)|renseignée"
terraform plan -input=false -var replicas=0 -var zone=eu 2>&1 | grep -E "^(Error|No changes)"
```

```text
Error: Invalid value for variable
La zone doit être renseignée.
No changes. Your infrastructure matches the configuration.
```

À zéro réplica, la zone vide est maintenant refusée. Avec une zone, le plan
passe.

## 💬 Exercice 2 : plusieurs règles, un message par règle

Une variable peut porter plusieurs blocs `validation`. Chaque bloc a son
message, et ce message peut citer la valeur refusée. Ajoutez une variable
`port` avec deux règles, et une ressource qui l'utilise :

```bash
cat > port.tf <<'EOF'
variable "port" {
  type    = number
  default = 8080

  validation {
    condition     = var.port >= 1024
    error_message = "Le port ${var.port} est privilégié : choisissez 1024 ou plus."
  }

  validation {
    condition     = floor(var.port) == var.port
    error_message = "Le port doit être un entier, pas ${var.port}."
  }
}

resource "terraform_data" "service" {
  input = var.port
}
EOF
terraform plan -input=false -var zone=eu -var port=80 2>&1 | grep -E "^Error|Le port"
```

```text
Error: Invalid value for variable
Le port 80 est privilégié : choisissez 1024 ou plus.
```

Le message dit quelle valeur a été refusée. Donnez maintenant une valeur qui
viole les deux règles :

```bash
terraform plan -input=false -var zone=eu -var port=80.5 2>&1 | grep -E "^Error|Le port"
terraform plan -input=false -var zone=eu 2>&1 | grep -E "^(Error|Plan)"
```

```text
Error: Invalid value for variable
Le port 80.5 est privilégié : choisissez 1024 ou plus.
Error: Invalid value for variable
Le port doit être un entier, pas 80.5.
Plan: 2 to add, 0 to change, 0 to destroy.
```

Terraform évalue toutes les règles et affiche une erreur par règle violée. Une
seule règle qui testerait tout à la fois ne pourrait afficher qu'un seul
message, sans dire ce qui cloche. Avec la valeur par défaut, 8080, le plan
passe.

## 🩺 Exercice 3 : un check dont le data source échoue

Un bloc `check` vérifie qu'un rapport de sauvegarde existe et n'est pas vide.
Son data source lit un fichier `rapport.txt` qui n'existe pas encore :

```bash
cat > sante.tf <<'EOF'
check "rapport_present" {
  data "local_file" "rapport" {
    filename = "${path.module}/rapport.txt"
  }

  assert {
    condition     = length(data.local_file.rapport.content) > 0
    error_message = "Le rapport est vide."
  }
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false -var zone=eu 2>&1 | sed -n '/^Warning/,$p'
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Warning: Read local file data source error

  with data.local_file.rapport,
  on sante.tf line 2, in check "rapport_present":
   2:   data "local_file" "rapport" {

The file at given path cannot be read.

+Original Error: open ./rapport.txt: no such file or directory

Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Hors d'un `check`, un data source qui ne peut pas lire son fichier fait
échouer le plan. Dans un `check`, son erreur devient un avertissement, et
l'apply crée les ressources. Le message de l'`assert` n'apparaît pas : la
condition n'a pas pu être évaluée. Le verdict reste lisible dans le state :

```bash
terraform show -json | jq -c '.checks[] | {kind: .address.kind, status}'
```

```text
{"kind":"check","status":"fail"}
{"kind":"var","status":"pass"}
{"kind":"var","status":"pass"}
```

Créez le rapport, puis appliquez à nouveau :

```bash
echo "sauvegarde OK" > rapport.txt
terraform apply -auto-approve -input=false -var zone=eu 2>&1 | grep -E "^(Warning|Apply)"
terraform show -json | jq -c '.checks[] | {kind: .address.kind, status}'
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
{"kind":"check","status":"pass"}
{"kind":"var","status":"pass"}
{"kind":"var","status":"pass"}
```

L'avertissement disparaît et le `check` passe en `pass`. Un `check` peut donc
surveiller une chose qui n'existe pas encore, ou plus, sans jamais bloquer le
déploiement : c'est son rôle. Pour le suivre, lisez son `status` plutôt que la
sortie de l'apply.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-garde; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-validation-check-preconditions
dsoxlab check write-code-validation-check-preconditions
```

```text
╭─ Résultat : write-code-validation-check-preconditions ─╮
│  0 / 100 pts                                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests                       │
╰────────────────────────────────────────────────────────╯
```

0 sur 5 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : faire coexister les quatre niveaux dans une même
configuration, et prouver, sur du JSON et des codes retour, lequel arrête
l'opération et lequel se contente d'avertir.

```bash
dsoxlab run write-code-validation-check-preconditions
dsoxlab challenge write-code-validation-check-preconditions
```
