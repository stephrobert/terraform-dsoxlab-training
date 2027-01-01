# D'où vient un provider, et quelle configuration sert une ressource

La leçon explique l'adresse source, la différence entre nom local et alias, et
le passage d'une configuration à un module. Ce cours vous fait écrire chacun de
ces éléments et lire ce que Terraform en fait. Vous verrez l'adresse qu'il
complète quand la source manque, la configuration qu'il choisit quand le nom
local ne correspond pas au type, l'erreur qu'il rend pour deux configurations
sans alias, et celle qu'il rend quand un module attend une configuration qu'on
ne lui passe pas.

Vous travaillez dans trois répertoires d'essai de votre dossier personnel, avec
le provider `hashicorp/local` et des fichiers texte. Le challenge porte sur un
autre provider et d'autres ressources, que vous traiterez seul, à la fin.

Page associée : [Les providers en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/providers-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-providers
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

## 📍 Exercice 1 : l'adresse que Terraform complète

Déclarez un provider sous le nom local `fichier`, sans `source` :

```bash
mkdir -p ~/essai-providers && cd ~/essai-providers
cat > main.tf <<'EOF'
terraform {
  required_providers {
    fichier = {
      version = "~> 2.5"
    }
  }
}
EOF
terraform init -input=false
```

```text
Initializing the backend...

Initializing provider plugins...
- Finding hashicorp/fichier versions matching "~> 2.5"...

Error: Failed to query available provider packages

Could not retrieve the list of available versions for provider
hashicorp/fichier: provider registry registry.terraform.io does not have a
provider named registry.terraform.io/hashicorp/fichier
```

Sans `source`, Terraform fabrique l'adresse à partir du nom local : il ajoute
le registre public `registry.terraform.io` et l'espace de noms `hashicorp`.
`hashicorp/fichier` n'existe pas, donc l'`init` échoue. Ce complément ne marche
que par chance, quand le nom local tombe sur un provider HashiCorp.

Ouvrez `main.tf` et ajoutez, au-dessus de `version`, la ligne `source` qui
désigne le provider `local` publié par HashiCorp. Une source s'écrit
`<espace de noms>/<type>`. Avant de relancer, prévoyez l'adresse complète que
Terraform affichera :

```bash
terraform init -input=false
terraform version -json | jq .provider_selections
```

<details>
<summary>La ligne et la sortie</summary>

La ligne est `source  = "hashicorp/local"`. Les lignes à lire :

```text
- Finding hashicorp/local versions matching "~> 2.5"...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)

Terraform has been successfully initialized!
{
  "registry.terraform.io/hashicorp/local": "2.9.1"
}
```

`provider_selections` donne l'adresse complète, registre compris, et la version
retenue. C'est la réponse à la question « quel provider ce projet utilise-t-il
vraiment ? ». Votre numéro de version peut être plus récent.

</details>

## 🏷️ Exercice 2 : un nom local qui ne correspond pas au type

Ajoutez une ressource `local_file`. Son préfixe est `local`, alors que le
provider est déclaré sous le nom `fichier` :

```bash
cat >> main.tf <<'EOF'

resource "local_file" "memo" {
  filename = "${path.module}/memo.txt"
  content  = "relire le plan\n"
}
EOF
terraform plan -out=essai.tfplan
```

Le plan passe, avec un avertissement :

```text
Warning: Duplicate required provider
```

Le plan JSON dit quelle configuration sert chaque ressource, dans le champ
`provider_config_key` :

```bash
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
```

```text
{"adresse":"local_file.memo","config":"local"}
```

Terraform rattache la ressource par son préfixe. Il crée un provider implicite
de nom local `local`, et ignore votre `fichier`. Pour choisir la configuration
d'une ressource, on lui ajoute le meta-argument `provider`, qui prend un nom
local sans guillemets. Ajoutez-le en première ligne du bloc `memo`, refaites le
plan et relisez le JSON. Qu'attendez-vous dans `config` ?

<details>
<summary>La ligne et la sortie</summary>

La ligne est `provider = fichier`.

```text
Plan: 1 to add, 0 to change, 0 to destroy.
{"adresse":"local_file.memo","config":"fichier"}
```

L'avertissement a disparu et la ressource pointe sur `fichier`. Avec un nom
local différent du type, il faut ce `provider =` sur chaque ressource. C'est
pourquoi on garde en général le nom local égal au type.

</details>

Appliquez le plan :

```bash
terraform apply essai.tfplan
cat memo.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
relire le plan
```

## 🔀 Exercice 3 : deux configurations du même provider

Un même provider peut servir deux fois, par exemple sur deux régions d'un
cloud. Chaque configuration est un bloc `provider`. Déclarez-en deux pour
`local`, et deux fichiers, un journal et sa copie :

```bash
mkdir -p ~/essai-alias && cd ~/essai-alias
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

provider "local" {}

provider "local" {}

resource "local_file" "journal" {
  filename = "${path.module}/journal.txt"
  content  = "entree du jour\n"
}

resource "local_file" "copie" {
  filename = "${path.module}/copie.txt"
  content  = "entree du jour\n"
}
EOF
terraform init -input=false
```

Terraform refuse avant d'installer quoi que ce soit. Il affiche la même erreur
deux fois :

```text
Error: Duplicate provider configuration

  on main.tf line 12:
  12: provider "local" {}

A default (non-aliased) provider configuration for "local" was already given
at main.tf:10,1-17. If multiple configurations are required, set the "alias"
argument for alternative configurations.
```

Un provider n'a qu'une configuration par défaut. Toute autre doit porter un
nom, l'argument `alias`. Dans le second bloc `provider`, ajoutez un alias nommé
`sauvegarde`, puis relancez l'`init` et lisez les configurations que le plan
déclare :

```bash
terraform init -input=false
terraform plan -out=essai.tfplan
terraform show -json essai.tfplan | jq '.configuration.provider_config'
```

<details>
<summary>Le bloc et la sortie</summary>

```hcl
provider "local" {
  alias = "sauvegarde"
}
```

```text
{
  "local": {
    "name": "local",
    "full_name": "registry.terraform.io/hashicorp/local",
    "version_constraint": "~> 2.5"
  },
  "local.sauvegarde": {
    "name": "local",
    "full_name": "registry.terraform.io/hashicorp/local",
    "alias": "sauvegarde",
    "version_constraint": "~> 2.5"
  }
}
```

Deux configurations du même provider : la clé de la seconde est
`<nom local>.<alias>`, et elle porte son `alias`.

</details>

Quelle configuration sert la copie, à votre avis ? Vérifiez :

```bash
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
```

```text
{"adresse":"local_file.copie","config":"local"}
{"adresse":"local_file.journal","config":"local"}
```

Déclarer un alias ne suffit pas : une ressource reste sur la configuration par
défaut tant qu'elle ne désigne pas l'autre. Rattachez `local_file.copie` à la
configuration `sauvegarde` avec le meta-argument de l'exercice 2. Cette fois,
la valeur est la clé que vous venez de lire. Refaites le plan et relisez les
clés, puis appliquez et vérifiez que rien ne reste à faire :

```bash
terraform plan -out=essai.tfplan
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
terraform apply essai.tfplan
terraform plan -detailed-exitcode
echo $?
```

<details>
<summary>La ligne et la sortie</summary>

La ligne est `provider = local.sauvegarde`. Les lignes à lire :

```text
{"adresse":"local_file.copie","config":"local.sauvegarde"}
{"adresse":"local_file.journal","config":"local"}
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
No changes. Your infrastructure matches the configuration.
0
```

Le journal reste sur la configuration par défaut, la copie passe par
`sauvegarde`. Le code 0 de `-detailed-exitcode` dit qu'il n'y a plus rien à
faire.

</details>

## 📦 Exercice 4 : passer une configuration à un module

Un module hérite seul de la configuration par défaut, mais pas d'une
configuration aliasée. Écrivez un module `archive` qui écrit deux fichiers. Le
second doit passer par une configuration supplémentaire, que le module déclare
attendre avec `configuration_aliases`. La racine définit une configuration
aliasée `secours`, mais ne la passe pas encore au module :

```bash
mkdir -p ~/essai-modules/modules/archive && cd ~/essai-modules
cat > modules/archive/main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source                = "hashicorp/local"
      version               = ">= 2.5"
      configuration_aliases = [local.copie]
    }
  }
}

resource "local_file" "original" {
  filename = "${path.root}/original.txt"
  content  = "version 1\n"
}

resource "local_file" "double" {
  provider = local.copie
  filename = "${path.root}/double.txt"
  content  = "version 1\n"
}
EOF
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

provider "local" {}

provider "local" {
  alias = "secours"
}

module "archive" {
  source = "./modules/archive"
}
EOF
terraform init -input=false
```

```text
Error: Missing required provider configuration

  on main.tf line 16:
  16: module "archive" {

The child module requires an additional configuration for provider
hashicorp/local, with the local name "local.copie".

Refer to the module's documentation to understand the intended purpose of
this additional provider configuration, and then add an entry for local.copie
in the "providers" meta-argument in the module block to choose which provider
configuration the module should use for that purpose.
```

Le message nomme l'entrée qui manque. Dans le bloc `module`, sous `source`,
ajoutez ce bloc et complétez la valeur de la seconde ligne avec la clé de la
configuration aliasée de la racine :

```hcl
  providers = {
    local       = local
    local.copie = ___
  }
```

À gauche, le nom attendu par le module. À droite, la configuration de la
racine qui le remplit. Relancez l'`init`, puis le plan :

```bash
terraform init -input=false
terraform plan -out=essai.tfplan
terraform show -json essai.tfplan | jq -c '.configuration.root_module.module_calls.archive.module.resources[] | {adresse: .address, config: .provider_config_key}'
```

<details>
<summary>La valeur et la sortie</summary>

La ligne est `local.copie = local.secours`.

```text
{"adresse":"local_file.double","config":"local.secours"}
{"adresse":"local_file.original","config":"local"}
```

`double` utilise `local.secours`, la configuration de la racine. Le nom `copie`
n'existe que dans le module : pour diriger `double` ailleurs, on modifie
`providers` dans la racine, sans toucher au module.

</details>

Appliquez, puis listez les fichiers créés :

```bash
terraform apply essai.tfplan
ls *.txt
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
double.txt
original.txt
```

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les trois répertoires
d'essai : les fichiers, le state et les providers téléchargés. Supprimez-les,
puis comptez les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-providers ~/essai-alias ~/essai-modules
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-providers
dsoxlab check write-code-providers
```

```text
╭─ Résultat : write-code-providers ─╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests  │
╰───────────────────────────────────╯
```

0 sur 5 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : écrire une source explicite, ajouter une seconde
configuration du même provider, et y rattacher la bonne ressource. Les tests
le vérifient dans le JSON du plan, comme vous venez de le faire.

```bash
dsoxlab run write-code-providers
dsoxlab challenge write-code-providers
```
