# Une version refusée, un lock file qui résiste, des empreintes pour d'autres plateformes

La leçon présente les opérateurs de contrainte, les deux formes du pessimiste
`~>`, le lock file, la preuve par `terraform version -json` et le bloc
`terraform` qui n'accepte que des constantes. Ce cours vous fait lire l'erreur
d'une version de Terraform refusée, voir le lock file tenir tête à une
contrainte resserrée, puis y ajouter les empreintes des postes de vos
collègues sous macOS et Windows.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec le
provider `hashicorp/null`. Le challenge porte sur les providers `local` et
`random`, dont vous écrirez seul les contraintes, à la fin.

Page associée : [Les contraintes de version Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/version-constraints-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-version-constraints
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
(le 4 décembre pour l'exercice 4) avec Terraform 1.17.2. L'exercice 2 télécharge le provider `hashicorp/null`
depuis le registre public : il faut un accès à Internet.

## 🚫 Exercice 1 : une version de Terraform refusée

Relevez d'abord votre version de Terraform. La vôtre peut différer de celle du
relevé :

```bash
mkdir -p ~/essai-versions && cd ~/essai-versions
terraform version | head -1
```

```text
Terraform v1.17.2
```

Écrivez une contrainte qui n'accepte que la série 1.14 :

```bash
cat > versions.tf <<'EOF'
terraform {
  required_version = "~> 1.14.0"
}
EOF
terraform init -input=false 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Unsupported Terraform Core version

  on versions.tf line 2, in terraform:
   2:   required_version = "~> 1.14.0"

This configuration does not support Terraform version 1.17.2. To proceed,
either choose another supported Terraform version or update this version
constraint. Version constraints are normally set for good reason, so updating
the constraint may lead to other errors or unexpected behavior.
```

`~> 1.14.0` veut dire « 1.14.0 ou plus, mais moins que 1.15.0 » : seul le
dernier chiffre peut monter. Terraform refuse de travailler avant même de
télécharger quoi que ce soit, et le message cite votre version. Retirez le
dernier chiffre :

```bash
sed -i "s/~> 1.14.0/~> 1.14/" versions.tf; terraform init -input=false | grep successfully
```

```text
Terraform has been successfully initialized!
```

`~> 1.14` veut dire « 1.14 ou plus, mais moins que 2.0 ». Un seul chiffre de
moins dans la contrainte, et toutes les versions 1.x suivantes passent.

## 🔒 Exercice 2 : le lock file passe avant la contrainte

Ajoutez le provider `null` avec une contrainte large :

```bash
cat > versions.tf <<'EOF'
terraform {
  required_version = "~> 1.14"

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "~> 3.1"
    }
  }
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
grep -A2 "provider \"registry" .terraform.lock.hcl
```

```text
- Installed hashicorp/null v3.3.2 (signed by HashiCorp)
Terraform has been successfully initialized!
provider "registry.terraform.io/hashicorp/null" {
  version     = "3.3.2"
  constraints = "~> 3.1"
```

`init` a pris la version la plus récente de la série 3, 3.3.2 le jour du
relevé, et l'a notée dans `.terraform.lock.hcl`. Les prochains `init` la
réutiliseront, même si une 3.4 sort entre-temps. Resserrez maintenant la
contrainte à la série 3.1 :

```bash
sed -i "s/version = \"~> 3.1\"/version = \"~> 3.1.0\"/" versions.tf; terraform init -input=false 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Failed to query available provider packages

Could not retrieve the list of available versions for provider
hashicorp/null: locked provider registry.terraform.io/hashicorp/null 3.3.2
does not match configured version constraint ~> 3.1.0; must use terraform
init -upgrade to allow selection of new versions

To see which modules are currently depending on hashicorp/null and what
versions are specified, run the following command:
    terraform providers
```

Terraform ne choisit pas seul une autre version : la version notée dans le lock
file ne respecte plus la contrainte, et il s'arrête. Il faut le lui demander
avec `-upgrade` :

```bash
terraform init -input=false -upgrade | grep -E "Installed|successfully"
grep -A2 "provider \"registry" .terraform.lock.hcl
```

```text
- Installed hashicorp/null v3.1.1 (signed by HashiCorp)
Terraform has been successfully initialized!
provider "registry.terraform.io/hashicorp/null" {
  version     = "3.1.1"
  constraints = "~> 3.1.0"
```

Malgré son nom, `-upgrade` a installé une version plus ancienne : il choisit
la plus récente qui respecte la contrainte, ici 3.1.1. Un changement de version
de provider passe donc toujours par une modification du lock file, visible dans
une revue de code.

## 🖥️ Exercice 3 : des empreintes pour d'autres plateformes

Comptez les empreintes `h1:` du lock file :

```bash
grep -c "h1:" .terraform.lock.hcl
```

```text
1
```

Une seule : celle du paquet téléchargé pour votre système. Un collègue sous
macOS ou Windows obtient un autre paquet, dont l'empreinte `h1:` n'est pas
dans le fichier. Ajoutez celles de ces plateformes :

```bash
terraform providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=windows_amd64 2>&1 | grep "^Success"
grep -c "h1:" .terraform.lock.hcl
grep -c "zh:" .terraform.lock.hcl
```

```text
Success! Terraform has updated the lock file.
3
12
```

Trois empreintes `h1:`, une par plateforme demandée. Les douze lignes `zh:`
étaient déjà là après le premier `init` : ce sont les sommes de contrôle des
archives publiées sur le registre pour cette version, toutes plateformes
confondues. L'empreinte `h1:` porte sur le contenu du paquet une fois
décompressé. Lancez cette commande avant de committer le lock file d'une
équipe qui travaille sur plusieurs systèmes.

## 📐 Exercice 4 : une version exacte, puis un plancher sans plafond

Dans un nouveau répertoire, demandez une version précise du provider `null`,
et un plancher pour Terraform :

```bash
mkdir -p ~/essai-plancher && cd ~/essai-plancher
cat > versions.tf <<'EOF'
terraform {
  required_version = ">= 1.15.0"

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "= 3.1.1"
    }
  }
}
EOF
terraform init -input=false | grep -E "Installing|successfully"
terraform version -json | jq -r '.provider_selections'
```

```text
- Installing hashicorp/null v3.1.1...
Terraform has been successfully initialized!
{
  "registry.terraform.io/hashicorp/null": "3.1.1"
}
```

`= 3.1.1` n'accepte que cette version. `>= 1.15.0` accepte Terraform 1.17.2,
et toute version future. Remplacez maintenant l'égalité par un plancher, puis
relancez `init` :

```bash
sed -i 's/version = "= 3.1.1"/version = ">= 3.1.0"/' versions.tf
terraform init -input=false | grep -E "Installing|Using|successfully"
```

```text
- Using previously-installed hashicorp/null v3.1.1
Terraform has been successfully initialized!
```

Rien ne bouge : 3.1.1 respecte le plancher, et le lock file la garde.
Demandez la version la plus récente que la contrainte autorise :

```bash
terraform init -upgrade -input=false | grep -E "Installing|successfully"
grep -E "version|constraints" .terraform.lock.hcl
```

```text
- Installing hashicorp/null v3.3.2...
Terraform has been successfully initialized!
  version     = "3.3.2"
  constraints = ">= 3.1.0"
```

Un plancher seul n'a pas de plafond. Le jour où une 4.0 sort, avec des
changements incompatibles, le prochain `init -upgrade` la prend. C'est
acceptable pour `required_version`, qui protège d'une version trop ancienne.
Pour un provider, on borne aussi le haut de la série.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-versions ~/essai-plancher; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-version-constraints
dsoxlab check write-code-version-constraints
```

```text
╭─ Résultat : write-code-version-constraints ─╮
│  0 / 100 pts                                │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests            │
╰─────────────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : écrire la contrainte de version de Terraform et
celles de deux providers, avec un opérateur différent pour chacun, et le
prouver dans le lock file.

```bash
dsoxlab run write-code-version-constraints
dsoxlab challenge write-code-version-constraints
```
