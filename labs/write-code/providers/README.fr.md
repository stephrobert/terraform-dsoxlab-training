# D'où vient un provider, et quelle configuration sert une ressource

La leçon explique l'adresse source, la différence entre nom local et alias, et
le passage d'une configuration à un module. Ce cours vous fait constater ce que
Terraform fait de chacun. Vous verrez l'adresse qu'il complète quand la source
manque, la configuration qu'il choisit quand le nom local ne correspond pas au
type de ressource, et l'erreur qu'il rend quand un module attend une
configuration qu'on ne lui passe pas.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
le provider `hashicorp/local` et des fichiers `memo.txt`, `original.txt` et
`double.txt`. Le challenge porte sur un autre provider et d'autres ressources,
que vous traiterez seul, à la fin.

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

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2, le
provider `hashicorp/local` 2.9.1 et jq 1.7.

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

All modules should specify their required_providers so that external
consumers will get the correct providers when using a module. To see which
modules are currently depending on hashicorp/fichier, run the following
command:
    terraform providers
```

Sans `source`, Terraform fabrique l'adresse à partir du nom local : il ajoute
le registre public `registry.terraform.io` et l'espace de noms `hashicorp`.
`hashicorp/fichier` n'existe pas, donc l'`init` échoue. Ce complément ne marche
que par chance, quand le nom local tombe sur un provider HashiCorp. Écrivez la
source :

```bash
cat > main.tf <<'EOF'
terraform {
  required_providers {
    fichier = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}
EOF
terraform init -input=false | grep -E "Finding|Installed|successfully"
terraform version -json | jq .provider_selections
```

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
vraiment ? ».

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
terraform plan -out=essai.tfplan | grep -E "Warning|^Plan:|implicitly|resource name"
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
Warning: Duplicate required provider
Provider "registry.terraform.io/hashicorp/local" was implicitly required via
Either the local name in required_providers must match the resource name, or
{"adresse":"local_file.memo","config":"local"}
```

Le plan passe, avec un avertissement. Terraform rattache la ressource par son
préfixe : il crée un provider implicite de nom local `local`, et ignore votre
`fichier`. Le JSON le confirme avec `"config":"local"`. Rattachez la ressource
explicitement :

```bash
cat > main.tf <<'EOF'
terraform {
  required_providers {
    fichier = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "memo" {
  provider = fichier

  filename = "${path.module}/memo.txt"
  content  = "relire le plan\n"
}
EOF
terraform plan -out=essai.tfplan | grep -E "Warning|^Plan:"
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
terraform apply essai.tfplan | tail -1
cat memo.txt
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
{"adresse":"local_file.memo","config":"fichier"}
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
relire le plan
```

L'avertissement a disparu et la ressource pointe sur `fichier`. Avec un nom
local différent du type, il faut ce `provider =` sur chaque ressource. C'est
pourquoi on garde en général le nom local égal au type.

## 📦 Exercice 3 : passer une configuration à un module

Écrivez un module `archive` qui écrit deux fichiers. Le second doit passer par
une configuration supplémentaire, que le module déclare attendre avec
`configuration_aliases`. La racine définit une configuration aliasée
`secours`, mais ne la passe pas encore au module :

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
Initializing the backend...

Initializing modules...
- archive in modules/archive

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

Le module hérite seul de la configuration par défaut, mais pas d'une
configuration aliasée. Terraform refuse dès l'`init`, et le message nomme
l'entrée manquante. Passez les deux configurations avec `providers` :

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

provider "local" {}

provider "local" {
  alias = "secours"
}

module "archive" {
  source = "./modules/archive"

  providers = {
    local       = local
    local.copie = local.secours
  }
}
EOF
terraform init -input=false | grep -E "archive in|successfully"
terraform plan -out=essai.tfplan | grep -E "^  # |^Plan:"
```

```text
- archive in modules/archive
Terraform has been successfully initialized!
  # module.archive.local_file.double will be created
  # module.archive.local_file.original will be created
Plan: 2 to add, 0 to change, 0 to destroy.
```

Le nom `copie` n'existe que dans le module. La racine décide quelle
configuration se cache derrière. Le plan JSON montre le résultat :

```bash
terraform show -json essai.tfplan | jq -c '.configuration.root_module.module_calls.archive.module.resources[] | {adresse: .address, config: .provider_config_key}'
terraform apply essai.tfplan | tail -1
ls *.txt
```

```text
{"adresse":"local_file.double","config":"local.secours"}
{"adresse":"local_file.original","config":"local"}
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
double.txt
original.txt
```

`double` utilise `local.secours`, la configuration de la racine, et non un nom
propre au module. Pour la diriger ailleurs, on modifie `providers` dans la
racine, sans toucher au module.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les deux répertoires d'essai :
les fichiers, le state et les providers téléchargés. Supprimez-les. La dernière
commande compte les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-providers ~/essai-modules; ls -d ~/essai-* 2>/dev/null | wc -l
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
