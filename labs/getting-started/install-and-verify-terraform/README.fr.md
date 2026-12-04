# Installer Terraform et savoir ce qu'on exécute

La leçon montre comment installer Terraform et vérifier l'archive officielle.
Ce cours traite ce qui vient après : savoir quel binaire répond vraiment au nom
`terraform`, reconnaître une signature valide faite par la mauvaise clé, savoir
quel fichier de version mise lit, et faire taire la vérification en ligne de
`terraform version` dans un script.

Vous travaillez dans des répertoires d'essai de votre dossier personnel. Le
challenge demande autre chose, dans un autre dossier, que vous ferez seul à la
fin.

Page associée : [Installer Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-install-and-verify-terraform
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours.

Il vous faut `gpg` et `jq`, ainsi que mise installé, activé dans votre shell et
réglé sur Terraform 1.17.2, comme l'explique la méthode 1 de la leçon. Vérifiez
votre version de Terraform :

```bash
terraform version | head -2
```

```text
Terraform v1.17.2
on linux_amd64
```

Le `head -2` coupe le message qui annonce une version plus récente : c'est le
sujet de l'exercice 4. Les sorties de ce cours ont été relevées le
4 décembre 2026 avec Terraform 1.17.2 et mise 2026.11.14. Dans les chemins
affichés, `<vous>` remplace votre nom d'utilisateur.

## 🔎 Exercice 1 : quel binaire répond au nom `terraform` ?

Le shell lance le premier fichier `terraform` qu'il trouve en parcourant les
dossiers du `PATH`, dans l'ordre. Placez un faux `terraform` dans un dossier
d'essai, et mettez ce dossier en tête du `PATH` :

```bash
mkdir -p ~/essai-chemin/bin && cd ~/essai-chemin
cat > bin/terraform <<'EOF'
#!/bin/sh
echo "Terraform v1.17.2"
echo "on linux_amd64"
EOF
chmod +x bin/terraform
export PATH=~/essai-chemin/bin:$PATH
terraform version
```

```text
Terraform v1.17.2
on linux_amd64
```

La réponse est exactement celle du vrai binaire. `terraform version` dit ce que
le programme affiche, pas ce qu'il est. Demandez au shell tous les fichiers qui
portent ce nom, dans l'ordre où il les essaie :

```bash
type -a terraform
```

```text
terraform is /home/<vous>/essai-chemin/bin/terraform
terraform is /home/<vous>/.local/share/mise/installs/terraform/1.17.2/terraform
```

Le premier de la liste gagne : c'est le faux. Comparez la taille des deux
fichiers, en octets :

```bash
ls -lL $(type -ap terraform) | awk '{print $5, $9}'
```

```text
129310882 /home/<vous>/.local/share/mise/installs/terraform/1.17.2/terraform
57 /home/<vous>/essai-chemin/bin/terraform
```

`type -ap` donne seulement les chemins, et `-L` suit un éventuel lien
symbolique jusqu'au vrai fichier. Le vrai Terraform pèse environ 129 Mo, le
faux 57 octets. Retirez le faux, puis vérifiez que le vrai reprend la main.
`hash -r` vide la mémoire où bash garde le chemin des commandes déjà lancées :

```bash
rm bin/terraform
hash -r
type -a terraform
```

```text
terraform is /home/<vous>/.local/share/mise/installs/terraform/1.17.2/terraform
```

Quand une version inattendue répond, `type -a` est la première commande à
lancer : elle montre quel fichier s'exécute, et les autres qu'il masque.

## 🪪 Exercice 2 : une signature valide, faite par la mauvaise clé

`gpg --verify` vérifie qu'un fichier a été signé par une clé de votre
trousseau. Il ne sait pas qui a créé cette clé. Jouez le faussaire : créez une
clé au nom de HashiCorp dans un trousseau à part, et signez une liste de sommes
inventée :

```bash
mkdir -p ~/essai-cle && cd ~/essai-cle
export GNUPGHOME=~/essai-cle/faussaire; mkdir -m 700 "$GNUPGHOME"
gpg --batch --passphrase '' --quick-gen-key \
  "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" rsa3072 sign 1d 2>/dev/null
echo "6f0e1d2c3b4a  terraform_1.17.2_linux_amd64.zip" > SHA256SUMS
gpg --batch --detach-sign SHA256SUMS
gpg --armor --export security@hashicorp.com > cle-recue.asc
ls
```

```text
cle-recue.asc
faussaire
SHA256SUMS
SHA256SUMS.sig
```

La variable `GNUPGHOME` indique à gpg quel trousseau utiliser. Passez
maintenant du côté de la victime, avec un trousseau vide. Elle importe la clé
qu'on lui a fournie, puis vérifie la signature :

```bash
export GNUPGHOME=~/essai-cle/victime; mkdir -m 700 "$GNUPGHOME"
gpg --import cle-recue.asc
gpg --verify SHA256SUMS.sig SHA256SUMS
```

```text
gpg: keybox '/home/<vous>/essai-cle/victime/pubring.kbx' created
gpg: /home/<vous>/essai-cle/victime/trustdb.gpg: trustdb created
gpg: key CD72589FB829EC18: public key "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" imported
gpg: Total number processed: 1
gpg:               imported: 1
gpg: Signature made ven. 04 déc. 2026 15:57:16 CET
gpg:                using RSA key 024FCCB3695C16414F9C39DECD72589FB829EC18
gpg: Good signature from "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" [unknown]
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: 024F CCB3 695C 1641 4F9C  39DE CD72 589F B829 EC18
```

`Good signature`, le nom de HashiCorp, et le même `WARNING` qu'avec la vraie
clé : rien dans ces lignes ne distingue la fraude. Seule la dernière ligne le
fait. L'empreinte `024F CCB3 … B829 EC18` n'est pas celle que HashiCorp publie
sur sa [page de sécurité](https://www.hashicorp.com/security), qui finit par
`72D7 468F`. Votre clé à vous a une autre empreinte encore : elle est tirée au
hasard à chaque création.

Un nom et une adresse se recopient. Une empreinte ne se fabrique pas : on la
compare avec la source officielle avant de faire confiance à une clé.

## 🗂️ Exercice 3 : quel fichier de version mise lit-il ?

Deux fichiers servent couramment à fixer la version de Terraform d'un projet :
`mise.toml`, écrit par mise, et `.terraform-version`, le format de tfenv.
Créez un dossier qui ne contient que le second, et demandez à mise quelle
version il retient :

```bash
mkdir -p ~/essai-version && cd ~/essai-version
echo "1.16.7" > .terraform-version
mise current terraform
mise exec -- terraform version | head -1
```

```text
1.17.2
Terraform v1.17.2
```

mise 2026.11 ignore `.terraform-version` : il garde votre version globale.
Un projet qui ne fixe sa version que dans ce fichier tourne donc avec celle de
chaque poste. La lecture de ces fichiers hérités s'active outil par outil.
Pour ce terminal seulement, une variable suffit :

```bash
MISE_IDIOMATIC_VERSION_FILE_ENABLE_TOOLS=terraform mise current terraform
MISE_IDIOMATIC_VERSION_FILE_ENABLE_TOOLS=terraform mise ls terraform | grep 1.16.7
```

```text
1.16.7
terraform  1.16.7 (missing)  ~/essai-version/.terraform-version  1.16.7
```

mise lit maintenant le fichier, et signale que la 1.16.7 n'est pas installée
(`missing`). Ajoutez un `mise.toml` dans le même dossier, puis reposez la
question :

```bash
printf '[tools]\nterraform = "1.17.2"\n' > mise.toml
mise trust --quiet .
MISE_IDIOMATIC_VERSION_FILE_ENABLE_TOOLS=terraform mise current terraform
```

```text
1.17.2
```

Quand les deux fichiers coexistent, `mise.toml` l'emporte. `mise trust`
approuve ce fichier, que vous venez d'écrire. Pour un projet, gardez un seul
fichier de version, et vérifiez avec `mise current` que c'est bien lui qui
compte.

## 🤫 Exercice 4 : la vérification en ligne de `terraform version`

À chaque `terraform version`, Terraform interroge un service de HashiCorp pour
savoir si une version plus récente existe. Lancez la commande sans `head` :

```bash
cd ~
terraform version
```

```text
Terraform v1.17.2
on linux_amd64

Your version of Terraform is out of date! The latest version
is 1.17.3. You can update by downloading from https://developer.hashicorp.com/terraform/install
```

Sur un serveur sans accès sortant, ou dans une CI qui compare des sorties,
cet appel réseau et ce message gênent. La variable `CHECKPOINT_DISABLE` les
supprime :

```bash
CHECKPOINT_DISABLE=1 terraform version
```

```text
Terraform v1.17.2
on linux_amd64
```

Le message a disparu. La sortie JSON, faite pour les scripts, montre la même
différence dans le champ `terraform_outdated` :

```bash
terraform version -json | jq .terraform_outdated
CHECKPOINT_DISABLE=1 terraform version -json | jq .terraform_outdated
```

```text
true
false
```

Attention : avec la vérification coupée, `false` veut dire « pas vérifié »,
pas « à jour ». Un script qui surveille les mises à jour doit laisser la
vérification active.

## 🧹 Nettoyage

Supprimez les répertoires d'essai, et avec eux les deux trousseaux gpg. La
dernière commande compte les répertoires d'essai qui restent :

```bash
cd ~
unset GNUPGHOME
rm -rf ~/essai-chemin ~/essai-cle ~/essai-version; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab, ce qui remet aussi votre `PATH` d'origine,
et remettez le lab à zéro. `dsoxlab reset` recopie les fichiers de départ du
challenge dans `challenge/work`. Il vous demande de confirmer : répondez `y`.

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
projet, par la méthode binaire et avec ses vérifications, alors qu'une archive
non vérifiée attend déjà dans le dossier. Puis faire servir un cache de
providers à ce projet.

```bash
dsoxlab run getting-started-install-and-verify-terraform
dsoxlab challenge getting-started-install-and-verify-terraform
```
