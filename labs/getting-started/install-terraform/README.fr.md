# Ce qu'installe `terraform init`, et ce que le verrou fige

La leçon installe la CLI Terraform et configure un cache de providers. Ce cours
regarde ce qui se passe ensuite, au premier `terraform init` d'un projet. Vous
verrez ce que la configuration demande et où le provider est rangé, comment le
verrou garde une version même quand la contrainte en autorise une plus
récente, et comment le cache évite de retélécharger un provider.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
le seul provider `hashicorp/random`. Le challenge porte sur trois autres
providers et sur une autre contrainte, que vous écrirez seul, à la fin.

Page associée : [Installer Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-install-terraform
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2. Le réseau est nécessaire : `init` télécharge les
providers depuis le registre.

## 📦 Exercice 1 : lire ce que la configuration demande

Écrivez une configuration qui exige une version exacte du provider `random`,
puis initialisez :

```bash
mkdir -p ~/essai-install && cd ~/essai-install
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "3.6.0"
    }
  }
}

resource "random_id" "badge" {
  byte_length = 4
}
EOF
terraform init -input=false | grep -E "Finding|Installed"
```

```text
- Finding hashicorp/random versions matching "3.6.0"...
- Installed hashicorp/random v3.6.0 (signed by HashiCorp)
```

`terraform providers` affiche ce que la configuration réclame, et `find`
montre où `init` a posé le binaire du provider :

```bash
terraform providers
find .terraform/providers -type f
```

```text

Providers required by configuration:
.
└── provider[registry.terraform.io/hashicorp/random] 3.6.0

.terraform/providers/registry.terraform.io/hashicorp/random/3.6.0/linux_amd64/terraform-provider-random_v3.6.0_x5
```

Le chemin se lit de gauche à droite : le registre, l'éditeur, le provider, la
version, puis la plateforme. Un provider est un programme compilé pour un
système et une architecture précis : `linux_amd64` ici. Regardez enfin ce que
le fichier de verrouillage a retenu :

```bash
grep -E "version|constraints" .terraform.lock.hcl
```

```text
  version     = "3.6.0"
  constraints = "3.6.0"
```

`version` est la version installée, `constraints` la contrainte écrite dans le
code au moment de l'`init`.

## 🧷 Exercice 2 : le verrou garde sa version

Assouplissez la contrainte : `~> 3.6` accepte toute version 3.x à partir de
3.6. Relancez `init` :

```bash
sed -i 's/"3.6.0"/"~> 3.6"/' main.tf
terraform init -input=false | grep -E "Reusing|Installed|Finding"
grep -E "version|constraints" .terraform.lock.hcl
```

```text
- Reusing version 3.6.0 of hashicorp/random from the dependency lock file
  version     = "3.6.0"
  constraints = "3.6.0"
```

Des versions plus récentes existent, et la contrainte les autorise. Pourtant
`init` réutilise la 3.6.0 inscrite dans le verrou : c'est son rôle, que tout le
monde obtienne la même version. Le verrou n'a même pas changé sa ligne
`constraints`. Pour monter de version, il faut le demander :

```bash
terraform init -upgrade -input=false | grep -E "Finding|Installed"
grep -E "version|constraints" .terraform.lock.hcl
```

```text
- Finding hashicorp/random versions matching "~> 3.6"...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
  version     = "3.9.1"
  constraints = "~> 3.6"
```

`-upgrade` cherche la version la plus récente que la contrainte autorise, la
3.9.1, et réécrit le verrou. Une montée de version est donc toujours un geste
volontaire, qui laisse une trace dans le verrou, donc dans le dépôt.

## 🗄️ Exercice 3 : le cache évite un second téléchargement

Sans cache, chaque projet télécharge sa propre copie de chaque provider. La
variable `TF_PLUGIN_CACHE_DIR` désigne un répertoire partagé. Créez-le,
supprimez le `.terraform/` du projet, et relancez `init` :

```bash
mkdir -p ~/essai-cache
export TF_PLUGIN_CACHE_DIR=~/essai-cache
rm -rf .terraform
terraform init -input=false | grep -E "Installed|Using"
(cd ~ && find essai-cache -type f)
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
essai-cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/LICENSE.txt
essai-cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/terraform-provider-random_v3.9.1_x5
```

Le provider a été téléchargé une fois, et rangé dans le cache. Créez un second
projet avec la même configuration et le même verrou, et initialisez-le :

```bash
mkdir -p ~/essai-install2 && cp main.tf .terraform.lock.hcl ~/essai-install2/ && cd ~/essai-install2
terraform init -input=false | grep -E "Installed|Using"
find .terraform/providers -type l
readlink .terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64 | grep -o "essai-cache.*"
```

```text
- Using hashicorp/random v3.9.1 from the shared cache directory
.terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
essai-cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
```

`Using ... from the shared cache directory` : rien n'a été téléchargé. Le
répertoire du provider dans le projet est un lien (`-type l`) vers le cache.
Le cache ne contourne pas le verrou : Terraform vérifie que le binaire du
cache correspond aux sommes de contrôle inscrites dans `.terraform.lock.hcl`.

## 🧹 Nettoyage

Retirez la variable du cache de votre session, puis supprimez les répertoires
d'essai. La dernière commande compte les répertoires d'essai qui restent :

```bash
unset TF_PLUGIN_CACHE_DIR
cd ~
rm -rf ~/essai-install ~/essai-install2 ~/essai-cache; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-install-terraform
dsoxlab check getting-started-install-terraform
```

```text
╭─ Résultat : getting-started-install-terraform ─╮
│  0 / 100 pts                                   │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests               │
╰────────────────────────────────────────────────╯
```

0 sur 4 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : contraindre la version de la CLI et de trois
providers, produire un verrou valable sur deux plateformes, et prouver qu'une
version impossible est refusée.

```bash
dsoxlab run getting-started-install-terraform
dsoxlab challenge getting-started-install-terraform
```
