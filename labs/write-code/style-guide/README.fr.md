# Ce que fmt corrige, renommer sans détruire, lire validate en JSON

La leçon présente le style guide officiel : nommage des fichiers et des
ressources, ordre des arguments, commentaires, typage des variables et des
outputs, `.gitignore`, et l'outillage `fmt` et `validate`. Ce cours vous fait
voir ce que `terraform fmt` corrige et ce qu'il laisse, renommer une ressource
déjà créée sans la détruire, et lire le verdict de `terraform validate` comme
le ferait une CI.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec le
serveur d'une vitrine web. Le challenge porte sur une configuration
d'application que vous rendrez conforme seul, à la fin.

Page associée : [Le style guide Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/style-guide-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-style-guide
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2 et
jq 1.7.

## 📐 Exercice 1 : ce que fmt corrige, et ce qu'il laisse

Écrivez un fichier mal indenté, avec un commentaire `//` et un nom de
ressource en camelCase :

```bash
mkdir -p ~/essai-style && cd ~/essai-style
cat > main.tf <<'EOF'
// serveur de la vitrine
resource "terraform_data" "ServeurWeb" {
    input = {
        port = 8080
        nom = "vitrine"
    }
}
EOF
terraform fmt -check; echo "code=$?"
```

```text
main.tf
code=3
```

`-check` ne modifie rien. Il liste les fichiers à reformater et sort en code 3,
ce qui fait échouer une étape de CI. `-diff` montre les changements, puis les
applique :

```bash
terraform fmt -diff
```

```text
main.tf
--- old/main.tf
+++ new/main.tf
@@ -1,7 +1,7 @@
 // serveur de la vitrine
 resource "terraform_data" "ServeurWeb" {
-    input = {
-        port = 8080
-        nom = "vitrine"
-    }
+  input = {
+    port = 8080
+    nom  = "vitrine"
+  }
 }
```

L'indentation passe à deux espaces et les `=` s'alignent. Relancez le contrôle
et relisez le fichier :

```bash
terraform fmt -check; echo "code=$?"
cat main.tf
```

```text
code=0
// serveur de la vitrine
resource "terraform_data" "ServeurWeb" {
  input = {
    port = 8080
    nom  = "vitrine"
  }
}
```

Le contrôle passe, mais le commentaire `//` et le nom `ServeurWeb` sont
restés. `fmt` ne touche qu'aux espaces et à l'alignement. Le nommage et le
style des commentaires restent à votre charge.

## 🔀 Exercice 2 : renommer une ressource sans la détruire

Créez le serveur, puis corrigez son nom en snake_case et passez le commentaire
en `#` :

```bash
terraform init -input=false | grep successfully
terraform apply -auto-approve -input=false | grep -E "^Apply"
sed -i "s/\"ServeurWeb\"/\"vitrine\"/; s|^// serveur de la vitrine|# Serveur de la vitrine|" main.tf; head -2 main.tf
terraform plan -input=false | grep -E "^  # |^Plan"
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
# Serveur de la vitrine
resource "terraform_data" "vitrine" {
  # terraform_data.ServeurWeb will be destroyed
  # (because terraform_data.ServeurWeb is not in configuration)
  # terraform_data.vitrine will be created
Plan: 1 to add, 0 to change, 1 to destroy.
```

Pour Terraform, le nom fait partie de l'adresse. Changer le nom, c'est retirer
une ressource et en déclarer une autre : il détruirait le serveur pour en
créer un nouveau. Un bloc `moved` lui indique qu'il s'agit du même objet :

```bash
cat > moved.tf <<'EOF'
moved {
  from = terraform_data.ServeurWeb
  to   = terraform_data.vitrine
}
EOF
terraform plan -input=false | grep -E "^  # |^Plan"
```

```text
  # terraform_data.ServeurWeb has moved to terraform_data.vitrine
Plan: 0 to add, 0 to change, 0 to destroy.
```

Plus aucune destruction. Appliquez, puis lisez l'état :

```bash
terraform apply -auto-approve -input=false | grep -E "^Apply"; terraform state list
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
terraform_data.vitrine
```

L'état ne connaît plus que la nouvelle adresse. Sur une configuration déjà
déployée, une mise en conformité du nommage passe donc par un bloc `moved`
pour chaque ressource renommée. Gardez ces blocs tant que d'autres copies de
l'état, chez des collègues ou dans d'autres environnements, n'ont pas été
appliquées.

## 🧪 Exercice 3 : lire validate comme une CI

Ajoutez un output qui lit un attribut qui n'existe pas :

```bash
cat > sortie.tf <<'EOF'
output "port" {
  value = terraform_data.vitrine.port
}
EOF
terraform validate -json | jq -c '{valid, error_count, ligne: .diagnostics[0].range.start.line, resume: .diagnostics[0].summary}'
terraform validate > /dev/null 2>&1; echo "code=$?"
```

```text
{"valid":false,"error_count":1,"ligne":2,"resume":"Unsupported attribute"}
code=1
```

`-json` donne le verdict, le nombre d'erreurs et la ligne fautive dans un
format qu'un script peut lire. Le code de sortie 1 suffit à arrêter une CI.
`terraform_data` range sa valeur dans `output`, pas dans un attribut `port`.
Corrigez la référence, et ajoutez au passage une variable obligatoire :

```bash
cat > sortie.tf <<'EOF'
variable "region" {
  type = string
}

output "port" {
  value = terraform_data.vitrine.output.port
}
EOF
terraform validate | grep Success
terraform plan -input=false 2>&1 | grep -E "^(Error|Plan)"
```

```text
Success! The configuration is valid.
Error: No value for required variable
```

`validate` accepte une configuration dont une variable obligatoire n'a pas de
valeur, et le plan la refuse. `validate` contrôle le code : syntaxe, types
déclarés, références. Il ne lit aucune valeur de variable. Une CI joue donc
`validate`, puis un `plan` avec les vraies valeurs.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-style; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-style-guide
dsoxlab check write-code-style-guide
```

```text
╭─ Résultat : write-code-style-guide ─╮
│  0 / 100 pts                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/10 tests   │
╰─────────────────────────────────────╯
```

0 sur 10 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : rendre conforme une configuration qui fonctionne
mais que la CI refuserait, du formatage jusqu'au `.gitignore`.

```bash
dsoxlab run write-code-style-guide
dsoxlab challenge write-code-style-guide
```
