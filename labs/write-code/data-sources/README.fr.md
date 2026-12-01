# Lire une famille de fichiers, refuser une donnée non conforme, lire un autre state

La leçon explique ce qu'est une data source, quand Terraform la lit, et
quels meta-arguments elle accepte. Ce cours vous fait pratiquer trois de ces
usages : lire tous les fichiers d'un répertoire avec `for_each`, faire échouer
le plan quand la donnée lue n'a pas le bon format, et lire les outputs d'un
autre projet avec `terraform_remote_state`, en constatant ce que cet accès
ouvre.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
des fichiers d'astreinte, un fichier `seuils.json` et deux petits projets,
`essai-socle` et `essai-appli`. Le challenge porte sur un autre fichier et sur
le moment de lecture des data sources, que vous traiterez seul, à la fin.

Page associée : [Les data sources en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/data-sources/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-data-sources
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et le provider `hashicorp/local` 2.9.1.

## 🔁 Exercice 1 : lire tous les fichiers d'un répertoire

Créez trois fichiers d'astreinte, un par équipe, et une data source qui les lit
tous. `fileset` liste les fichiers qui correspondent au motif, et `for_each`
crée une lecture par fichier :

```bash
mkdir -p ~/essai-lectures/equipes && cd ~/essai-lectures
echo "Alice" > equipes/reseau.txt
echo "Bruno" > equipes/stockage.txt
echo "Chloé" > equipes/securite.txt
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

data "local_file" "astreinte" {
  for_each = fileset(path.module, "equipes/*.txt")
  filename = "${path.module}/${each.value}"
}

output "responsables" {
  value = { for chemin, f in data.local_file.astreinte : trimsuffix(basename(chemin), ".txt") => trimspace(f.content) }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
terraform state list
```

```text
Terraform has been successfully initialized!
Outputs:

responsables = {
  "reseau" = "Alice"
  "securite" = "Chloé"
  "stockage" = "Bruno"
}
data.local_file.astreinte["equipes/reseau.txt"]
data.local_file.astreinte["equipes/securite.txt"]
data.local_file.astreinte["equipes/stockage.txt"]
```

Chaque fichier devient une instance de la data source, adressée par son
chemin. Ajoutez une équipe, sans toucher au code :

```bash
echo "David" > equipes/base.txt
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

responsables = {
  "base" = "David"
  "reseau" = "Alice"
  "securite" = "Chloé"
  "stockage" = "Bruno"
}
```

Le nouveau fichier est lu au plan suivant. La liste des lectures suit le
contenu du répertoire, et non le code.

## ✅ Exercice 2 : refuser une donnée mal formée

Ajoutez une data source qui lit un fichier `seuils.json`, avec une
`postcondition` : le contenu doit être du JSON portant une clé `cpu_max`.
Écrivez d'abord un fichier qui se trompe de clé :

```bash
cat >> main.tf <<'EOF'

data "local_file" "seuils" {
  filename = "${path.module}/seuils.json"

  lifecycle {
    postcondition {
      condition     = can(jsondecode(self.content).cpu_max)
      error_message = "seuils.json doit être du JSON avec une clé cpu_max."
    }
  }
}

output "cpu_max" {
  value = jsondecode(data.local_file.seuils.content).cpu_max
}
EOF
echo '{"cpu": 80}' > seuils.json
terraform plan 2>&1 | sed -n '/^Planning failed/,$p'
```

```text
Planning failed. Terraform encountered an error while generating this plan.


Error: Resource postcondition failed

  on main.tf line 24, in data "local_file" "seuils":
  24:       condition     = can(jsondecode(self.content).cpu_max)
    ├────────────────
    │ self.content is "{\"cpu\": 80}\n"

seuils.json doit être du JSON avec une clé cpu_max.
```

Le plan échoue juste après la lecture. Dans une `postcondition`, `self` désigne
ce qui vient d'être lu, et Terraform affiche sa valeur sous la condition.
`can()` rend `false` au lieu d'une erreur quand la clé manque. Sans cette
condition, l'erreur serait apparue dans l'output, avec un message moins clair.
Corrigez le fichier :

```bash
echo '{"cpu_max": 80}' > seuils.json
terraform apply -auto-approve | sed -n '/^Outputs:/,$p' | grep cpu_max
```

```text
cpu_max = 80
```

## 🛰️ Exercice 3 : lire les outputs d'un autre projet

Créez un premier projet, `essai-socle`, qui publie un sous-réseau et un mot de
passe marqué sensible :

```bash
mkdir -p ~/essai-socle && cd ~/essai-socle
cat > main.tf <<'EOF'
output "sous_reseau" {
  value = "10.20.0.0/24"
}

output "mot_de_passe_admin" {
  value     = "Socle-2026!"
  sensitive = true
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -4
```

```text
Terraform has been successfully initialized!
Outputs:

mot_de_passe_admin = <sensitive>
sous_reseau = "10.20.0.0/24"
```

Un second projet, `essai-appli`, lit le state du socle avec
`terraform_remote_state`. Le backend `local` désigne un fichier de state sur
le disque. En équipe, ce serait un bucket ou HCP Terraform :

```bash
mkdir -p ~/essai-appli && cd ~/essai-appli
cat > main.tf <<'EOF'
data "terraform_remote_state" "socle" {
  backend = "local"

  config = {
    path = "${path.module}/../essai-socle/terraform.tfstate"
  }
}

output "reseau_du_socle" {
  value = data.terraform_remote_state.socle.outputs.sous_reseau
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

reseau_du_socle = "10.20.0.0/24"
```

L'appli récupère le sous-réseau sans le recopier. Elle n'a pourtant demandé que
celui-là. Regardez ce qu'elle peut lire d'autre :

```bash
echo 'data.terraform_remote_state.socle.outputs.mot_de_passe_admin' | terraform console
```

```text
"Socle-2026!"
```

Le mot de passe du socle s'affiche en clair dans le projet de l'appli. Lire les
outputs d'un state, c'est avoir accès à ce state. Pour partager une seule
valeur sans ouvrir le reste, la leçon recommande un magasin dédié, comme Vault
ou SSM Parameter Store.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les trois répertoires
d'essai. Supprimez-les. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-lectures ~/essai-socle ~/essai-appli; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-data-sources
dsoxlab check write-code-data-sources
```

```text
╭─ Résultat : write-code-data-sources ─╮
│  0 / 100 pts                         │
│  ░░░░░░░░░░░░░░░░░░░░  0/11 tests    │
╰──────────────────────────────────────╯
```

0 sur 11 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : écrire trois data sources, l'une lue au plan, l'autre
reportée à l'apply par une référence, la troisième par un `depends_on`, et
prouver chaque moment de lecture dans le JSON du plan.

```bash
dsoxlab run write-code-data-sources
dsoxlab challenge write-code-data-sources
```
