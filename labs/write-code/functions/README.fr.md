# Découper un réseau, éviter un diff perpétuel, voir une fonction échouer trop tard

La leçon parcourt les familles de fonctions et la façon de les tester dans
`terraform console`. Ce cours vous fait pratiquer trois points qu'elle signale
sans les faire pratiquer : dériver un plan d'adressage d'un seul préfixe,
neutraliser une fonction qui change à chaque plan, et constater qu'une fonction
appliquée à une valeur inconnue au plan n'échoue qu'à l'apply, après avoir créé
des ressources.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
un plan d'adressage et des ressources `terraform_data`, sans aucun provider à
télécharger. Le challenge porte sur d'autres fonctions, que vous combinerez
seul, à la fin.

Page associée : [Les fonctions Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fonctions-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-functions
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2 et
jq 1.7.

## 🌐 Exercice 1 : dériver un plan d'adressage d'un seul préfixe

Déclarez un réseau `/16` et trois zones. `cidrsubnet` découpe un sous-réseau
par zone, `cidrhost` donne l'adresse de la passerelle, `cidrnetmask` le masque :

```bash
mkdir -p ~/essai-reseau && cd ~/essai-reseau
cat > main.tf <<'EOF'
variable "reseau" {
  type    = string
  default = "10.40.0.0/16"
}

locals {
  zones = ["front", "back", "admin"]

  sous_reseaux = {
    for i, z in local.zones : z => cidrsubnet(var.reseau, 8, i)
  }
}

output "plan_adressage" {
  value = {
    for z, plage in local.sous_reseaux : z => {
      plage      = plage
      passerelle = cidrhost(plage, 1)
      masque     = cidrnetmask(plage)
    }
  }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

plan_adressage = {
  "admin" = {
    "masque" = "255.255.255.0"
    "passerelle" = "10.40.2.1"
    "plage" = "10.40.2.0/24"
  }
  "back" = {
    "masque" = "255.255.255.0"
    "passerelle" = "10.40.1.1"
    "plage" = "10.40.1.0/24"
  }
  "front" = {
    "masque" = "255.255.255.0"
    "passerelle" = "10.40.0.1"
    "plage" = "10.40.0.0/24"
  }
}
```

Le `8` ajoute 8 bits au préfixe : un `/16` donne des `/24`. Le numéro de la
zone dans la liste choisit le sous-réseau. Changez le réseau de départ :

```bash
terraform apply -auto-approve -var reseau=172.18.0.0/20 > /dev/null; terraform output -json plan_adressage | jq -c 'map_values(.plage)'
```

```text
{"admin":"172.18.0.32/28","back":"172.18.0.16/28","front":"172.18.0.0/28"}
```

Tout suit : un `/20` plus 8 bits donne des `/28`. Une seule valeur à changer,
au lieu de trois plages et trois passerelles écrites à la main. Attention, le
numéro vient de la position dans la liste : insérer une zone au milieu décale
les plages des zones suivantes.

## ⏰ Exercice 2 : une fonction qui change à chaque plan

`timestamp()` rend l'heure du moment. Mettez-la dans une ressource :

```bash
mkdir -p ~/essai-horodatage && cd ~/essai-horodatage
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "deploye le ${timestamp()}"
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
terraform plan -detailed-exitcode | grep -E "^  # |input|^Plan:"; echo "code : ${PIPESTATUS[0]}"
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
  # terraform_data.livraison will be updated in-place
      ~ input  = "deploye le 2026-12-01T16:38:05Z" -> (known after apply)
Plan: 0 to add, 1 to change, 0 to destroy.
code : 2
```

Juste après l'apply, le plan propose déjà une modification. `timestamp()` a
une nouvelle valeur à chaque exécution, donc le plan n'est jamais vide. En CI,
le code 2 permanent cache les vrais changements. `${PIPESTATUS[0]}` lit le code
de `terraform` et non celui de `grep`. Si la valeur ne doit être posée qu'à la
création, demandez à Terraform d'ignorer ses changements :

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "deploye le ${timestamp()}"

  lifecycle {
    ignore_changes = [input]
  }
}
EOF
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text
code : 0
```

La date de la première création reste dans le state, et le plan redevient
vide. Votre date sera différente.

## 💥 Exercice 3 : une fonction qui échoue à l'apply

Convertissez en nombre la sortie d'une ressource. Cette sortie n'existe
qu'après la création :

```bash
mkdir -p ~/essai-tardif && cd ~/essai-tardif
cat > main.tf <<'EOF'
resource "terraform_data" "ticket" {
  input = "TCK-42"
}

output "numero" {
  value = tonumber(terraform_data.ticket.output)
}
EOF
terraform init -input=false | grep successfully
terraform plan -detailed-exitcode | grep -E "^  # |numero|^Plan:"; echo "code : ${PIPESTATUS[0]}"
```

```text
Terraform has been successfully initialized!
  # terraform_data.ticket will be created
Plan: 1 to add, 0 to change, 0 to destroy.
  + numero = (known after apply)
code : 2
```

Le plan réussit : il propose une création, sans erreur. `TCK-42` ne peut
pourtant pas devenir un nombre. Au plan, `terraform_data.ticket.output` est
inconnu, donc `tonumber` n'est pas encore évalué. Appliquez :

```bash
terraform apply -auto-approve 2>&1 | grep -E "Creating|Creation complete|Error|Invalid value"
terraform state list
```

```text
terraform_data.ticket: Creating...
terraform_data.ticket: Creation complete after 0s [id=ba7dc857-d19e-3ccf-f943-e76170eaa618]
Error: Invalid function argument
Invalid value for "v" parameter: cannot convert "TCK-42" to number; given
terraform_data.ticket
```

La ressource est créée, puis l'output échoue. L'apply s'arrête en erreur, mais
le state garde la ressource : sur une vraie infrastructure, vous auriez un
déploiement à moitié fait. Une `precondition` ou une `validation` sur une
valeur connue au plan arrête ce genre d'erreur avant toute création. Votre
identifiant sera différent.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les trois répertoires
d'essai. Supprimez-les. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-reseau ~/essai-horodatage ~/essai-tardif; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-functions
dsoxlab check write-code-functions
```

```text
╭─ Résultat : write-code-functions ──╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/12 tests  │
╰────────────────────────────────────╯
```

0 sur 12 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : transformer un CSV en fichiers adressés par
environnement, lire une table avec une valeur de repli, fusionner des tags,
arrondir une taille, et produire un fichier où certaines séquences restent
littérales.

```bash
dsoxlab run write-code-functions
dsoxlab challenge write-code-functions
```
