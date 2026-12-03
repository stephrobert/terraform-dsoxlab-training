# Installer Terraform et vérifier ce qu'on installe

La leçon présente plusieurs façons d'installer Terraform, et la méthode
binaire avec sa vérification. Ce cours vous les fait pratiquer : une version
par dossier avec mise, une archive vérifiée par sa signature puis par sa
somme, une archive modifiée que la vérification refuse, et un cache de
providers que vous voyez servir.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
Terraform 1.16.7 et 1.17.2. Le challenge demande une autre version, dans un
autre dossier, que vous installerez seul à la fin.

Page associée : [Installer Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-install-and-verify-terraform
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours.

Il vous faut `curl`, `unzip`, `gpg` et `sha256sum`, ainsi que mise installé et
activé dans votre shell, comme l'explique la méthode 1 de la leçon. Vérifiez
votre version de Terraform :

```bash
terraform version | head -2
```

```text
Terraform v1.17.2
on linux_amd64
```

Le `head -2` coupe le message qui annonce une version plus récente : il dépend
du jour où vous lancez la commande. Les sorties de ce cours ont été relevées le
3 décembre 2026 avec Terraform 1.17.2, mise 2026.11.14 et le provider
`hashicorp/random` 3.9.1.

## 📌 Exercice 1 : une version de Terraform pour un seul dossier

mise peut imposer une version de Terraform dans un dossier, sans toucher à
celle du reste du poste. Créez un dossier d'essai et demandez-y la 1.16.7 :

```bash
mkdir -p ~/essai-mise && cd ~/essai-mise
mise use --quiet terraform@1.16.7
cat mise.toml
```

```text
[tools]
terraform = "1.16.7"
```

`--quiet` retire la barre de progression ; une erreur s'afficherait quand
même. mise a installé la version et l'a écrite dans `mise.toml`. Comparez maintenant la version dans le
dossier et en dehors :

```bash
terraform version | head -2
cd ~
terraform version | head -2
```

```text
Terraform v1.16.7
on linux_amd64
Terraform v1.17.2
on linux_amd64
```

La même commande `terraform` répond 1.16.7 dans `~/essai-mise` et 1.17.2 dans
votre dossier personnel. C'est ce qui permet à deux projets de vivre sur des
versions différentes. Votre propre version peut être autre que 1.17.2.

## 🔐 Exercice 2 : vérifier une archive avant de l'installer

Téléchargez la 1.17.2 par la méthode binaire, avec la liste des sommes, sa
signature et la clé de HashiCorp :

```bash
mkdir -p ~/essai-binaire && cd ~/essai-binaire
VERSION="1.17.2"
BASE="https://releases.hashicorp.com/terraform/${VERSION}"
curl -fsSLO "${BASE}/terraform_${VERSION}_linux_amd64.zip"
curl -fsSLO "${BASE}/terraform_${VERSION}_SHA256SUMS"
curl -fsSLO "${BASE}/terraform_${VERSION}_SHA256SUMS.sig"
curl -fsSL https://www.hashicorp.com/.well-known/pgp-key.txt -o hashicorp.asc
ls
```

```text
hashicorp.asc
terraform_1.17.2_linux_amd64.zip
terraform_1.17.2_SHA256SUMS
terraform_1.17.2_SHA256SUMS.sig
```

La leçon importe la clé dans votre trousseau gpg personnel. Ici, vous créez un
trousseau à part, dans le dossier d'essai : votre trousseau reste intact, et le
nettoyage final efface tout. La variable `GNUPGHOME` indique à gpg quel
trousseau utiliser. Affichez d'abord l'empreinte de la clé :

```bash
mkdir -m 700 gnupg
export GNUPGHOME=~/essai-binaire/gnupg
gpg --show-keys --with-fingerprint hashicorp.asc
```

```text
gpg: keybox '/home/<vous>/essai-binaire/gnupg/pubring.kbx' created
pub   rsa4096 2021-04-19 [SC] [expires: 2030-03-01]
      C874 011F 0AB4 0511 0D02  1055 3436 5D94 72D7 468F
uid                      HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>
sub   rsa4096 2021-04-19 [E] [expires: 2030-03-01]
sub   rsa4096 2021-04-19 [S] [expired: 2022-04-20]
sub   rsa4096 2021-04-21 [S] [expires: 2030-03-01]
```

La première ligne porte le chemin de votre dossier personnel. L'empreinte
`C874 011F … 72D7 468F` doit être celle que HashiCorp publie sur sa
[page de sécurité](https://www.hashicorp.com/security). Si elle diffère,
arrêtez-vous là. Importez la clé, puis vérifiez la signature de la liste des
sommes :

```bash
gpg --import hashicorp.asc
gpg --verify "terraform_${VERSION}_SHA256SUMS.sig" "terraform_${VERSION}_SHA256SUMS"
```

```text
gpg: /home/<vous>/essai-binaire/gnupg/trustdb.gpg: trustdb created
gpg: key 34365D9472D7468F: public key "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" imported
gpg: Total number processed: 1
gpg:               imported: 1
gpg: Signature made mer. 11 nov. 2026 12:06:16 CET
gpg:                using RSA key 374EC75B485913604A831CC7C820C6D5CD27AB87
gpg: Good signature from "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" [unknown]
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: C874 011F 0AB4 0511 0D02  1055 3436 5D94 72D7 468F
     Subkey fingerprint: 374E C75B 4859 1360 4A83  1CC7 C820 C6D5 CD27 AB87
```

La ligne à lire est `Good signature`. Le `WARNING` qui suit est normal : vous
n'avez pas signé la clé vous-même. La date s'affiche dans la langue de votre
système. La liste des sommes vient donc bien de HashiCorp. Il reste à
contrôler l'archive avec cette liste :

```bash
sha256sum -c --ignore-missing "terraform_${VERSION}_SHA256SUMS"
echo "code retour : $?"
```

```text
terraform_1.17.2_linux_amd64.zip: OK
code retour : 0
```

`--ignore-missing` saute les lignes des autres plateformes, dont vous n'avez
pas téléchargé l'archive. `OK` et le code retour 0 : l'archive est celle que
HashiCorp a publiée.

## 🧨 Exercice 3 : une archive modifiée, et une liste refaite

La leçon dit qu'un fichier modifié donne `FAILED`. Provoquez-le sur une copie,
dans un sous-dossier `suspect`. `printf 'x' >>` ajoute un seul octet à la fin
de l'archive :

```bash
mkdir suspect
cp "terraform_${VERSION}_linux_amd64.zip" "terraform_${VERSION}_SHA256SUMS.sig" suspect/
cd suspect
printf 'x' >> "terraform_${VERSION}_linux_amd64.zip"
cp ../"terraform_${VERSION}_SHA256SUMS" .
sha256sum -c --ignore-missing "terraform_${VERSION}_SHA256SUMS"
echo "code retour : $?"
```

```text
terraform_1.17.2_linux_amd64.zip: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
sha256sum: terraform_1.17.2_SHA256SUMS: no file was verified
code retour : 1
```

Un octet suffit : la somme ne correspond plus, et le code retour vaut 1.
Quelqu'un qui modifie l'archive peut aussi refaire la liste des sommes.
Simulez-le, puis relancez les deux contrôles :

```bash
sha256sum "terraform_${VERSION}_linux_amd64.zip" > "terraform_${VERSION}_SHA256SUMS"
sha256sum -c --ignore-missing "terraform_${VERSION}_SHA256SUMS"
gpg --verify "terraform_${VERSION}_SHA256SUMS.sig" "terraform_${VERSION}_SHA256SUMS"
echo "code retour : $?"
```

```text
terraform_1.17.2_linux_amd64.zip: OK
gpg: Signature made mer. 11 nov. 2026 12:06:16 CET
gpg:                using RSA key 374EC75B485913604A831CC7C820C6D5CD27AB87
gpg: BAD signature from "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" [unknown]
code retour : 1
```

`sha256sum` répond `OK`, puisque la liste a été refaite pour l'archive
modifiée. Seule la signature voit la fraude : `BAD signature`. C'est pourquoi
on vérifie la signature d'abord, et la somme ensuite. Une somme seule prouve
qu'un fichier n'est pas abîmé, pas qu'il vient de HashiCorp.

Revenez à l'archive saine, qui a passé les deux contrôles, et installez son
binaire dans un dossier `bin` du dossier d'essai. Vous n'avez pas besoin de
`sudo` pour un dossier qui vous appartient :

```bash
cd ~/essai-binaire
unzip -q "terraform_${VERSION}_linux_amd64.zip" terraform -d bin
bin/terraform version | head -2
```

```text
Terraform v1.17.2
on linux_amd64
```

Le nom `terraform` après l'archive demande à `unzip` d'extraire ce seul
fichier, sans le `LICENSE.txt`. Le binaire garde son droit d'exécution.

## 🗄️ Exercice 4 : un cache de providers qui sert

Sans cache, chaque `terraform init` télécharge les providers dans le
`.terraform/` du projet. Créez un cache et un petit projet qui utilise le
provider `random` :

```bash
mkdir -p ~/essai-cache/cache ~/essai-cache/meteo && cd ~/essai-cache/meteo
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
  }
}

resource "random_integer" "temperature" {
  min = -5
  max = 30
}
EOF
```

La leçon configure le cache dans `~/.terraformrc`. Ici, vous passez par la
variable `TF_PLUGIN_CACHE_DIR`, qui ne vaut que pour ce terminal et ne laisse
rien derrière vous. Lancez un premier `init`, puis regardez le cache :

```bash
export TF_PLUGIN_CACHE_DIR=~/essai-cache/cache
terraform init | grep '^- '
cd ~/essai-cache && find cache -type f
```

```text
- Finding hashicorp/random versions matching "3.9.1"...
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/LICENSE.txt
cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/terraform-provider-random_v3.9.1_x5
```

Le premier `init` a téléchargé le provider et l'a rangé dans le cache. Effacez
`.terraform/` et relancez `init`. La commande `stat -c '%F'` affiche le type
du fichier que `init` a posé dans le projet :

```bash
cd ~/essai-cache/meteo
rm -r .terraform
terraform init | grep '^- '
stat -c '%F' .terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
```

```text
- Reusing version 3.9.1 of hashicorp/random from the dependency lock file
- Using hashicorp/random v3.9.1 from the shared cache directory
symbolic link
```

`from the shared cache directory` : rien n'a été téléchargé. Dans le projet,
le provider n'est qu'un lien vers le cache. Retirez la variable et refaites la
même chose, pour voir la différence :

```bash
unset TF_PLUGIN_CACHE_DIR
rm -r .terraform
terraform init | grep '^- '
stat -c '%F' .terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
```

```text
- Reusing version 3.9.1 of hashicorp/random from the dependency lock file
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
directory
```

Sans cache, `init` télécharge de nouveau, et le provider est une vraie copie
dans le projet. Le lien vers le cache est la preuve que le cache a servi.

## 🗑️ Exercice 5 : désinstaller la version d'essai

Retirez la 1.16.7 installée par mise à l'exercice 1 :

```bash
cd ~/essai-mise
mise uninstall --quiet terraform@1.16.7
mise ls terraform
```

```text
terraform  1.16.7 (missing)  ~/essai-mise/mise.toml  1.16.7
```

La version a quitté le disque, mais `mise.toml` la demande toujours : mise la
marque `(missing)`. Il faut retirer la ligne du fichier, ou le fichier
lui-même, pour que le dossier ne demande plus rien. Si d'autres versions de
Terraform sont installées par mise sur votre poste, `mise ls` les affiche
aussi.

## 🧹 Nettoyage

Supprimez les répertoires d'essai, et avec eux le trousseau gpg et le cache.
La dernière commande compte les répertoires d'essai qui restent :

```bash
cd ~
unset GNUPGHOME
rm -rf ~/essai-mise ~/essai-binaire ~/essai-cache; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-install-and-verify-terraform
dsoxlab check getting-started-install-and-verify-terraform
```

```text
╭─ Résultat : getting-started-install-and-verify-terraform ─╮
│  0 / 100 pts                                              │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests                          │
╰───────────────────────────────────────────────────────────╯
```

0 sur 6 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : installer la version de Terraform qu'impose un
projet, par la méthode binaire et avec ses deux vérifications, alors qu'une
archive non vérifiée attend déjà dans le dossier. Puis faire servir un cache
de providers à ce projet.

```bash
dsoxlab run getting-started-install-and-verify-terraform
dsoxlab challenge getting-started-install-and-verify-terraform
```
