# Lire le graphe, voir le parallélisme, mesurer le coût d'un depends_on

La leçon pose le critère : une ressource qui utilise une donnée de l'amont le
référence, et `depends_on` ne sert que pour une dépendance qu'aucune référence
ne peut exprimer. Elle dit aussi qu'un `depends_on` inutile rend le plan plus
conservateur. Ce cours vous fait voir ces trois faits : lire le graphe que
Terraform construit, observer deux ressources lancées en parallèle puis dans
l'ordre, et mesurer ce qu'un `depends_on` de trop coûte dans un plan.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec un
réseau, un serveur, deux copies et une page web. Le challenge porte sur une
livraison dont vous trierez seul les dépendances, à la fin.

Page associée : [depends_on en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/depends-on/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-depends-on
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et le provider `hashicorp/local` 2.9.1.

## 🕸️ Exercice 1 : lire le graphe des dépendances

Déclarez trois ressources `terraform_data`, intégrées à Terraform. Le serveur
cite la sortie du réseau, la sauvegarde ne cite rien :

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
terraform init -input=false | grep successfully
terraform graph | grep -- '->'
```

```text
Terraform has been successfully initialized!
  "terraform_data.serveur" -> "terraform_data.reseau";
```

`terraform graph` écrit le graphe au format DOT, que Graphviz sait dessiner.
Chaque ligne avec une flèche est une dépendance : le serveur attend le réseau.
La référence `terraform_data.reseau.output` a suffi à créer ce lien. La
sauvegarde n'a aucune flèche, Terraform la crée donc en parallèle des deux
autres.

Ajoutez un `depends_on` à la sauvegarde, puis relisez le graphe :

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "reseau" {
  input = "10.0.0.0/24"
}

resource "terraform_data" "serveur" {
  input = "rattache a ${terraform_data.reseau.output}"
}

resource "terraform_data" "sauvegarde" {
  input      = "quotidienne"
  depends_on = [terraform_data.serveur]
}
EOF
terraform graph | grep -- '->'
```

```text
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

Une flèche de plus. Dans le graphe, une référence et un `depends_on` donnent le
même lien. La différence se voit ailleurs, à l'exercice 3.

## ⏱️ Exercice 2 : parallèle, puis dans l'ordre

Deux ressources écrivent dans un journal au début et à la fin de leur travail,
avec une pause de deux secondes entre les deux :

```bash
cat > journal.tf <<'EOF'
resource "terraform_data" "copie_a" {
  provisioner "local-exec" {
    command = "echo debut-a >> journal.txt; sleep 2; echo fin-a >> journal.txt"
  }
}

resource "terraform_data" "copie_b" {
  provisioner "local-exec" {
    command = "echo debut-b >> journal.txt; sleep 2; echo fin-b >> journal.txt"
  }
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
head -2 journal.txt | cut -d- -f1
```

```text
Apply complete! Resources: 5 added, 0 changed, 0 destroyed.
debut
debut
```

Les 5 ressources sont les trois de l'exercice 1 et les deux copies. Les deux
premières lignes du journal sont deux `debut` : les deux copies ont démarré
avant que l'une ou l'autre ait fini. Sans lien entre elles, Terraform les lance
en même temps. L'ordre entre `debut-a` et `debut-b` change d'un essai à
l'autre, c'est pourquoi la commande n'affiche que le premier mot.

Reliez maintenant `copie_b` à `copie_a` par une référence. `triggers_replace`
remplace `copie_b` quand la valeur citée change, ce qui rejoue son provisioner.
Videz le journal et remplacez `copie_a` :

```bash
sed -i "/copie_b/a\\  triggers_replace = terraform_data.copie_a.id" journal.tf; grep -A1 copie_b journal.tf
rm journal.txt; terraform apply -auto-approve -input=false -replace=terraform_data.copie_a | grep -E "^Apply"
cat journal.txt
```

```text
resource "terraform_data" "copie_b" {
  triggers_replace = terraform_data.copie_a.id
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
debut-a
fin-a
debut-b
fin-b
```

`copie_b` ne démarre qu'après la fin de `copie_a`. Une référence n'attend pas
seulement que la valeur soit connue : elle attend que l'amont ait fini d'être
appliqué. Le nouvel `id` de `copie_a` a remplacé `copie_b` dans le même apply,
d'où les 2 ressources remplacées.

## 💸 Exercice 3 : ce que coûte un depends_on de trop

Une page web est générée à partir d'un gabarit lu par une data source. Un
déploiement porte le numéro de version de l'application. La data source
déclare un `depends_on` vers ce déploiement, alors qu'elle n'en utilise aucune
donnée :

```bash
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
echo "<h1>Accueil</h1>" > gabarit.html
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Passez à la version 1.1. Le gabarit, lui, ne change pas :

```bash
terraform plan -input=false -var version_app=1.1 | grep -E "^  # |^Plan"
```

```text
  # data.local_file.gabarit will be read during apply
  # (depends on a resource or a module with changes pending)
  # local_file.page must be replaced
  # terraform_data.deploiement will be updated in-place
Plan: 1 to add, 1 to change, 1 to destroy.
```

Le déploiement change, donc Terraform repousse la lecture du gabarit à l'apply.
Le contenu de la page devient inconnu au moment du plan, et Terraform prévoit
de la remplacer. Le fichier sera pourtant identique. Retirez le `depends_on` et
refaites le même plan :

```bash
sed -i '/depends_on = \[terraform_data.deploiement\]/d' page.tf; grep -c depends_on page.tf
terraform plan -input=false -var version_app=1.1 | grep -E "^  # |^Plan"
```

```text
0
  # terraform_data.deploiement will be updated in-place
Plan: 0 to add, 1 to change, 0 to destroy.
```

Seul le déploiement change. Le gabarit est lu au plan, la page reste en place.
Sur une vraie infrastructure, la page serait une machine ou une base de
données : un `depends_on` sans raison peut faire remplacer une ressource à
chaque changement de son voisin.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-ordre; ls -d ~/essai-* 2>/dev/null | wc -l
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
