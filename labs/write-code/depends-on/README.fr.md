# Référence ou depends_on : lire le graphe, réparer un ordre, mesurer un excès

La leçon pose le critère : une ressource qui utilise une donnée de l'amont le
référence, et `depends_on` ne sert que pour une dépendance qu'aucune référence
ne peut exprimer. Ce cours vous fait appliquer ce critère dans les deux sens.
Vous remplacerez un chemin écrit en dur par une référence, vous réparerez un
ordre qu'aucune référence ne peut dire, vous ferez attendre une data source, et
vous mesurerez ce qu'un `depends_on` de trop coûte dans un plan.

Vous travaillez dans deux répertoires d'essai de votre dossier personnel, avec
un réseau, une note, un atelier et une page web. Le challenge porte sur une
livraison dont vous trierez seul les dépendances, à la fin.

Page associée : [depends_on en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/depends-on/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-depends-on
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les exemples utilisent `terraform_data` et le
provider `local`, qui ne créent que des fichiers sur votre disque.

## 🕸️ Exercice 1 : lire le graphe des dépendances

`terraform graph` affiche les liens que Terraform a trouvés entre les blocs.
C'est la façon la plus directe de vérifier un ordre. Déclarez trois ressources :
le serveur cite la sortie du réseau, la sauvegarde ne cite rien.

```bash
mkdir -p ~/essai-ordre && cd ~/essai-ordre
cat > main.tf <<'EOF'
resource "terraform_data" "reseau" {
  input = "10.0.0.0/24"
}

resource "terraform_data" "serveur" {
  input = "rattache a ${terraform_data.reseau.output}"
}

resource "terraform_data" "sauvegarde" {
  input = "quotidienne"
}
EOF
terraform init -input=false
terraform graph | grep -- '->'
```

```text
  "terraform_data.serveur" -> "terraform_data.reseau";
```

Le graphe est au format DOT. Chaque ligne avec une flèche est une dépendance :
le serveur attend le réseau. La référence `terraform_data.reseau.output` a
suffi à créer ce lien. La sauvegarde n'a aucune flèche : Terraform la crée en
même temps que les autres.

Faites maintenant passer la sauvegarde après le serveur, avec un `depends_on`.
La sauvegarde n'utilise aucune donnée du serveur : ajoutez dans son bloc la
ligne `depends_on = [___]`, avec l'adresse du serveur. Combien de flèches
prévoyez-vous ? Relancez `terraform graph | grep -- '->'`.

<details>
<summary>La ligne et le graphe</summary>

La ligne est `depends_on = [terraform_data.serveur]`.

```text
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

Une flèche de plus. Dans le graphe, une référence et un `depends_on` donnent le
même lien. La différence se voit à l'exercice 5.

</details>

## ✏️ Exercice 2 : un chemin écrit en dur ne crée aucun lien

Une commande de provisioner est du texte. Si elle écrit un nom de fichier en
dur, Terraform ne voit pas qu'elle a besoin de la ressource qui crée ce
fichier. Ajoutez une note et une ressource qui l'archive :

```bash
cat > note.tf <<'EOF'
resource "local_file" "note" {
  filename = "${path.module}/note.txt"
  content  = "a relire lundi"
}

resource "terraform_data" "archive" {
  provisioner "local-exec" {
    command = "cp note.txt archive.txt"
  }
}
EOF
terraform init -input=false
terraform graph | grep -- '->'
```

```text
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

Aucune flèche entre `archive` et `note` : les deux seraient créées en même
temps, et `cp` pourrait chercher `note.txt` avant qu'il existe. Dans
`note.tf`, remplacez `note.txt` dans la commande par une référence au nom du
fichier de la note. Une référence dans une chaîne s'écrit `${...}`, et
l'attribut qui porte le chemin d'un `local_file` est `filename`. Relisez le
graphe, puis appliquez :

```bash
terraform graph | grep -- '->'
terraform apply -auto-approve -input=false
```

<details>
<summary>La commande, le graphe et l'apply</summary>

La commande devient `"cp ${local_file.note.filename} archive.txt"`.

```text
  "terraform_data.archive" -> "local_file.note";
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

Dans l'apply, la note est créée avant l'archive, et la commande jouée contient
le chemin réel :

```text
local_file.note: Creation complete after 0s [id=2c2b8f83575fe354d0daadec3349a4476544cb43]
terraform_data.archive: Creating...
terraform_data.archive (local-exec): Executing: ["/bin/sh" "-c" "cp ./note.txt archive.txt"]
Apply complete! Resources: 5 added, 0 changed, 0 destroyed.
```

Les 5 ressources sont les trois de l'exercice 1, la note et l'archive.

</details>

## 🚧 Exercice 3 : un ordre qu'aucune référence ne peut dire

Parfois l'amont ne fournit aucune donnée utile : il prépare seulement un
répertoire ou un fichier, par effet de bord. Rien ne peut alors être
référencé. Dans un second répertoire d'essai, un atelier met deux secondes à
s'ouvrir et écrit son état. Un inventaire copie cet état :

```bash
mkdir -p ~/essai-atelier && cd ~/essai-atelier
cat > main.tf <<'EOF'
resource "terraform_data" "atelier" {
  provisioner "local-exec" {
    command = "mkdir -p atelier && sleep 2 && echo ouvert > atelier/etat.txt"
  }
}

resource "terraform_data" "inventaire" {
  provisioner "local-exec" {
    command = "cp atelier/etat.txt inventaire.txt"
  }
}
EOF
terraform init -input=false
terraform apply -auto-approve -input=false
```

Lisez la fin de la sortie. Quelle ressource a échoué, et pourquoi ?

```text
terraform_data.inventaire (local-exec): cp: cannot stat 'atelier/etat.txt': No such file or directory
terraform_data.atelier: Creation complete after 2s [id=152175bb-0bcd-cbf9-b08e-e44b672450ff]

│ Error: local-exec provisioner error
│
│   with terraform_data.inventaire,
│   on main.tf line 8, in resource "terraform_data" "inventaire":
│    8:   provisioner "local-exec" {
│
│ Error running command 'cp atelier/etat.txt inventaire.txt': exit status 1.
│ Output: cp: cannot stat 'atelier/etat.txt': No such file or directory
```

<details>
<summary>La réponse</summary>

L'inventaire a lancé `cp` pendant que l'atelier attendait encore ses deux
secondes : rien ne les reliait, Terraform les a démarrés ensemble. L'atelier
n'expose aucune donnée qui contiendrait ce chemin, donc aucune référence ne
peut exprimer ce lien. C'est le cas du `depends_on`.

</details>

Ajoutez dans le bloc de l'inventaire un `depends_on` vers l'atelier, puis
appliquez à nouveau. Lisez la ligne qui parle de l'inventaire dans le plan :

```text
  # terraform_data.inventaire is tainted, so must be replaced
```

Une ressource dont le provisioner a échoué reste dans le state, marquée
`tainted` : Terraform la remplace au passage suivant. Pour voir l'ordre complet,
effacez les fichiers et refaites les deux ressources :

```bash
rm -rf atelier inventaire.txt
terraform apply -auto-approve -input=false -replace=terraform_data.atelier -replace=terraform_data.inventaire
```

```text
terraform_data.atelier: Creating...
terraform_data.atelier: Creation complete after 2s [id=975ef70e-8c61-a11b-b1c1-2fcf35e6cc35]
terraform_data.inventaire: Creating...
terraform_data.inventaire: Creation complete after 0s [id=126f4a79-47bf-b283-3a37-6f143bd30bb8]
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

L'inventaire ne démarre qu'après la fin de l'atelier. Vos identifiants seront
différents.

## 📖 Exercice 4 : une data source qui lit un chemin littéral

Une data source est lue au moment du plan. Si elle lit un fichier que Terraform
va créer pendant l'apply, elle le cherche trop tôt. Créez `lecture.tf` :

```hcl
data "local_file" "etat" {
  filename = "${path.module}/atelier/etat.txt"
}

output "etat" {
  value = data.local_file.etat.content
}
```

La data source vient du provider `local` : relancez `terraform init
-input=false`. Puis effacez les fichiers et refaites l'atelier :

```bash
rm -rf atelier inventaire.txt
terraform apply -auto-approve -input=false -replace=terraform_data.atelier
```

```text
│ Error: Read local file data source error
│
│   with data.local_file.etat,
│   on lecture.tf line 1, in data "local_file" "etat":
│    1: data "local_file" "etat" {
│
│ The file at given path cannot be read.
│
│ +Original Error: open ./atelier/etat.txt: no such file or directory
```

Le plan échoue avant d'avoir créé quoi que ce soit : le fichier n'existe pas
encore quand la data source le lit. Son chemin est écrit en dur, donc rien ne
dit à Terraform d'attendre l'atelier. Ajoutez le `depends_on` qui manque dans
la data source, puis relancez exactement la même commande.

<details>
<summary>La ligne et la sortie</summary>

La ligne est `depends_on = [terraform_data.atelier]`.

```text
  # data.local_file.etat will be read during apply
terraform_data.atelier: Creation complete after 2s [id=f5d2c0cf-3244-64d6-0032-5e601eef46fb]
data.local_file.etat: Reading...
data.local_file.etat: Read complete after 0s [id=2f427b0ef03228acef8c8aa0b157cb61ad545be3]
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.

Outputs:

etat = <<EOT
ouvert
EOT
```

L'atelier doit être refait, donc Terraform reporte la lecture à l'apply, après
lui. Sans changement en attente sur l'atelier, la data source serait lue au
plan, comme d'habitude.

</details>

Ajoutez à `lecture.tf` un second output, `taille_etat`, qui vaut la longueur du
contenu lu. La fonction `length()` donne la longueur d'une chaîne. Appliquez :
la sortie doit afficher `taille_etat = 7`, soit `ouvert` et son retour à la
ligne.

La configuration est maintenant stable. Une chaîne d'intégration le vérifie
avec `-detailed-exitcode`, qui rend 0 quand il n'y a rien à faire et 2 quand il
reste des changements. Prévoyez le code, puis lancez :

```bash
terraform plan -input=false -detailed-exitcode
echo $?
```

```text
No changes. Your infrastructure matches the configuration.
0
```

## 💸 Exercice 5 : ce que coûte un depends_on de trop

Le `depends_on` de l'exercice 4 était nécessaire. Celui-ci ne l'est pas. Une
page web est générée à partir d'un gabarit lu par une data source. Un
déploiement porte le numéro de version de l'application, et la data source
déclare un `depends_on` vers lui, alors qu'elle n'en utilise aucune donnée et
que le gabarit existe déjà :

```bash
echo "<h1>Accueil</h1>" > gabarit.html
cat > page.tf <<'EOF'
variable "version_app" {
  type    = string
  default = "1.0"
}

resource "terraform_data" "deploiement" {
  input = var.version_app
}

data "local_file" "gabarit" {
  filename   = "${path.module}/gabarit.html"
  depends_on = [terraform_data.deploiement]
}

resource "local_file" "page" {
  filename = "${path.module}/page.html"
  content  = data.local_file.gabarit.content
}
EOF
terraform apply -auto-approve -input=false
```

La dernière ligne :

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Passez à la version 1.1. Le gabarit, lui, ne change pas. Avant de lancer le
plan, prévoyez : combien de ressources seront remplacées ?

```bash
terraform plan -input=false -var version_app=1.1
```

Dans la sortie, lisez les lignes qui commencent par `#` et la ligne `Plan:`.

```text
  # data.local_file.gabarit will be read during apply
  # (depends on a resource or a module with changes pending)
  # local_file.page must be replaced
  # terraform_data.deploiement will be updated in-place
Plan: 1 to add, 1 to change, 1 to destroy.
```

Le déploiement change, donc Terraform reporte la lecture du gabarit à l'apply,
comme à l'exercice 4. Le contenu de la page devient inconnu au moment du plan,
et Terraform prévoit de la remplacer, alors que le fichier sera identique.
Retirez la ligne `depends_on` de `page.tf` et refaites le même plan : quelles
lignes disparaissent ?

<details>
<summary>La réponse</summary>

```text
  # terraform_data.deploiement will be updated in-place
Plan: 0 to add, 1 to change, 0 to destroy.
```

Seul le déploiement change. Le gabarit est lu au plan, la page reste en place.
Sur une vraie infrastructure, la page serait une machine ou une base de
données : un `depends_on` sans raison peut faire remplacer une ressource à
chaque changement de son voisin.

</details>

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les deux répertoires
d'essai. Supprimez-les, puis comptez les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-ordre ~/essai-atelier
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
dsoxlab reset write-code-depends-on
dsoxlab check write-code-depends-on
```

```text
╭─ Résultat : write-code-depends-on ─╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests   │
╰────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : dans une livraison qui échoue, retirer le
`depends_on` qui double une référence, et poser ceux qu'aucune référence ne
peut remplacer.

```bash
dsoxlab run write-code-depends-on
dsoxlab challenge write-code-depends-on
```
