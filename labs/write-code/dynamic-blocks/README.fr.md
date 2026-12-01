# Générer des blocs source, renommer l'itérateur, lire une erreur de label

La leçon présente le bloc `dynamic` : son label, son `for_each`, son
`content`, le filtre à placer dans le `for_each`, `iterator`, le piège de `key`
sur un set, l'imbrication et le mur des méta-arguments. Ce cours vous fait
générer les fichiers d'une archive depuis une map, renommer la variable
d'itération, constater ce que vaut `key` sur un set, et lire l'erreur produite
par un label qui ne correspond à aucun bloc.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec le
provider `hashicorp/archive`. Le challenge porte sur une configuration
cloud-init, que vous générerez seul, à la fin.

Page associée : [Les blocs dynamiques](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/blocs-dynamiques/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-dynamic-blocks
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
provider `hashicorp/archive` 2.8.1 et jq 1.7.

## 📦 Exercice 1 : un bloc source par fichier

La data source `archive_file` construit un zip. Chaque fichier du zip est un
bloc `source`. Générez ces blocs depuis une map nom → contenu :

```bash
mkdir -p ~/essai-dynamiques && cd ~/essai-dynamiques
cat > main.tf <<'EOF'
variable "fichiers" {
  type = map(string)
  default = {
    "LISEZMOI.txt" = "Paquet de configuration\n"
    "app.conf"     = "port=8080\n"
    "logs.conf"    = "niveau=info\n"
  }
}

data "archive_file" "paquet" {
  type        = "zip"
  output_path = "${path.module}/paquet.zip"

  dynamic "source" {
    for_each = var.fichiers
    content {
      filename = source.key
      content  = source.value
    }
  }
}

output "contenu_du_zip" {
  value = [for s in data.archive_file.paquet.source : s.filename]
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | sed -n '/^Outputs:/,$p'
```

```text
- Installed hashicorp/archive v2.8.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Outputs:

contenu_du_zip = [
  "LISEZMOI.txt",
  "logs.conf",
  "app.conf",
]
```

Trois entrées, trois blocs `source`. La variable d'itération porte le nom du
label, `source`, d'où `source.key` et `source.value`. Les fichiers ne sortent
pas dans l'ordre des clés. Le schéma du provider dit pourquoi :

```bash
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/archive"].data_source_schemas.archive_file.block.block_types.source.nesting_mode'
```

```text
set
```

Le provider range ces blocs dans un set, qui n'a pas d'ordre. Ne comptez pas
sur l'ordre des blocs générés quand le schéma dit `set`. Le nombre de blocs,
lui, suit la variable :

```bash
terraform apply -auto-approve -input=false -var 'fichiers={"app.conf"="port=9090\n"}' | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

contenu_du_zip = [
  "app.conf",
]
```

Une entrée, un bloc. Renommez maintenant la variable d'itération avec
`iterator`, et remplacez `source.` par `f.` dans le `content` :

```bash
sed -i -e 's/for_each = var.fichiers/for_each = var.fichiers\n    iterator = f/' -e 's/filename = source.key/filename = f.key/' -e 's/content  = source.value/content  = f.value/' main.tf
sed -n '/dynamic/,/^  }/p' main.tf
terraform apply -auto-approve -input=false | grep -E "^(Apply|Error)"
terraform output -json contenu_du_zip
```

```text
  dynamic "source" {
    for_each = var.fichiers
    iterator = f
    content {
      filename = f.key
      content  = f.value
    }
  }
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
["LISEZMOI.txt","logs.conf","app.conf"]
```

Le résultat est le même. `iterator` devient indispensable quand deux `dynamic`
imbriqués portent le même label : sans lui, les deux variables d'itération
auraient le même nom.

## 🔁 Exercice 2 : key sur un set

Générez maintenant une archive de notes depuis un set de jours :

```bash
cat > notes.tf <<'EOF'
data "archive_file" "notes" {
  type        = "zip"
  output_path = "${path.module}/notes.zip"

  dynamic "source" {
    for_each = toset(["lundi", "mardi"])
    content {
      filename = "${source.key}.txt"
      content  = "note du ${source.value}"
    }
  }
}

output "notes" {
  value = { for s in data.archive_file.notes.source : s.filename => s.content }
}
EOF
terraform apply -auto-approve -input=false | sed -n '/^notes/,$p'
```

```text
notes = {
  "lundi.txt" = "note du lundi"
  "mardi.txt" = "note du mardi"
}
```

Sur un set, `source.key` et `source.value` valent la même chaîne. Ça marche,
mais `key` laisse croire à une clé distincte qui n'existe pas. Réservez `key`
aux maps, où la clé porte sa propre information, et écrivez `source.value` sur
un set.

## 🧱 Exercice 3 : un label qui ne correspond à aucun bloc

Le label d'un `dynamic` doit être le nom exact d'un bloc du schéma. Faites une
faute, `sources` au lieu de `source` :

```bash
cat > erreur.tf <<'EOF'
data "archive_file" "faute" {
  type        = "zip"
  output_path = "${path.module}/faute.zip"

  dynamic "sources" {
    for_each = var.fichiers
    content {
      filename = sources.key
      content  = sources.value
    }
  }
}
EOF
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Error: Unsupported block type

  on erreur.tf line 5, in data "archive_file" "faute":
   5:   dynamic "sources" {

Blocks of type "sources" are not expected here.
```

Le message ne parle pas de `dynamic` : il dit qu'un bloc `sources` n'a rien à
faire ici, comme si vous l'aviez écrit à la main. C'est le même message pour
une faute de frappe, pour un bloc que ce provider n'expose pas, ou pour un
méta-argument. Quand il apparaît sur un `dynamic`, comparez le label au schéma
de la ressource. Retirez le fichier fautif :

```bash
rm erreur.tf
terraform plan -input=false 2>&1 | grep -E "^(Error|No changes)"
```

```text
No changes. Your infrastructure matches the configuration.
```

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-dynamiques; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-dynamic-blocks
dsoxlab check write-code-dynamic-blocks
```

```text
╭─ Résultat : write-code-dynamic-blocks ─╮
│  0 / 100 pts                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests       │
╰────────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : générer les parties d'une configuration cloud-init
depuis une variable, garder littéral ce qui ne varie jamais, et sortir d'une
impasse sur un bloc que `dynamic` ne sait pas produire.

```bash
dsoxlab run write-code-dynamic-blocks
dsoxlab challenge write-code-dynamic-blocks
```
