# Une protection qui bloque aussi un remplacement, un retrait sans destruction, un provisioner qui ne part plus

La leçon présente les règles du bloc `lifecycle` : `create_before_destroy`,
`prevent_destroy`, `ignore_changes`, `replace_triggered_by`, les conditions, et
le bloc `removed`. Ce cours vous fait vérifier trois de leurs effets que l'on
découvre souvent trop tard : `prevent_destroy` bloque aussi un remplacement et
refuse une variable, un bloc `removed` détruit par défaut, et
`create_before_destroy` empêche un provisioner de destruction de s'exécuter.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
archives, des brouillons et un service. Le challenge porte sur une application
et ses fichiers, auxquels vous poserez seul les règles de cycle de vie, à la
fin.

Page associée : [Le bloc lifecycle Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/lifecycle-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-lifecycle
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

## 🔒 Exercice 1 : une protection qui bloque aussi un remplacement

Une archive de factures porte l'année dans son nom de fichier, et elle est
protégée par `prevent_destroy` :

```bash
mkdir -p ~/essai-cycle && cd ~/essai-cycle
cat > archive.tf <<'EOF'
variable "annee" {
  type    = string
  default = "2025"
}

resource "local_file" "archive" {
  filename = "${path.module}/archives/${var.annee}.txt"
  content  = "factures ${var.annee}\n"

  lifecycle {
    prevent_destroy = true
  }
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Changez d'année. Le nouveau nom de fichier oblige Terraform à remplacer
l'archive :

```bash
terraform plan -input=false -var annee=2026 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Instance cannot be destroyed

  on archive.tf line 6:
   6: resource "local_file" "archive" {

Resource local_file.archive has lifecycle.prevent_destroy set, but the plan
calls for this resource to be destroyed. To avoid this error and continue
with the plan, either disable lifecycle.prevent_destroy or reduce the scope
of the plan using the -target option.
```

Vous n'avez demandé aucune destruction. Un remplacement commence pourtant par
détruire l'ancien objet, et la protection refuse tout le plan. Une ressource
protégée ne peut donc changer que sur place.

Essayez maintenant de rendre la protection réglable par une variable :

```bash
sed -i "s/prevent_destroy = true/prevent_destroy = var.protege/" archive.tf; terraform plan -input=false 2>&1 | grep -E "^Error|Variables"
```

```text
Error: Variables not allowed
Variables may not be used here.
Error: Unsuitable value type
```

Terraform lit les règles `lifecycle` pendant qu'il construit le graphe, avant
d'évaluer les variables. Elles n'acceptent donc que des valeurs écrites en
dur. Remettez la valeur littérale :

```bash
sed -i "s/prevent_destroy = var.protege/prevent_destroy = true/" archive.tf; terraform plan -input=false 2>&1 | grep -E "^(Error|No changes)"
```

```text
No changes. Your infrastructure matches the configuration.
```

## 🗑️ Exercice 2 : retirer des ressources sans les détruire

Créez deux brouillons, puis décidez que Terraform ne doit plus les gérer, sans
effacer les fichiers :

```bash
cat > brouillons.tf <<'EOF'
resource "local_file" "brouillon" {
  for_each = toset(["devis", "relance"])
  filename = "${path.module}/brouillons/${each.key}.txt"
  content  = "a relire\n"
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Remplacez le bloc `resource` par un bloc `removed`, sans autre argument :

```bash
cat > brouillons.tf <<'EOF'
removed {
  from = local_file.brouillon
}
EOF
terraform plan -input=false -out=retrait.plan | grep -E "^  # |^Plan"
terraform show -json retrait.plan | jq -c '.resource_changes[] | {address, actions: .change.actions}'
```

```text
  # local_file.brouillon["devis"] will be destroyed
  # (because local_file.brouillon is not in configuration)
  # local_file.brouillon["relance"] will be destroyed
  # (because local_file.brouillon is not in configuration)
Plan: 0 to add, 0 to change, 2 to destroy.
{"address":"local_file.archive","actions":["no-op"]}
{"address":"local_file.brouillon[\"devis\"]","actions":["delete"]}
{"address":"local_file.brouillon[\"relance\"]","actions":["delete"]}
```

Le plan détruirait les deux fichiers : sans autre précision, un bloc `removed`
détruit. N'appliquez pas ce plan. Ajoutez `destroy = false` :

```bash
cat > brouillons.tf <<'EOF'
removed {
  from = local_file.brouillon

  lifecycle {
    destroy = false
  }
}
EOF
terraform plan -input=false -out=retrait.plan | grep -E "^  # |^Plan"
terraform show -json retrait.plan | jq -c '.resource_changes[] | {address, actions: .change.actions}'
```

```text
Plan: 0 to add, 0 to change, 0 to destroy.
{"address":"local_file.archive","actions":["no-op"]}
{"address":"local_file.brouillon[\"devis\"]","actions":["forget"]}
{"address":"local_file.brouillon[\"relance\"]","actions":["forget"]}
```

Le résumé du plan affiche 0 partout, il ne dit rien des brouillons. Le JSON,
lui, montre l'action `forget` : Terraform va retirer les deux brouillons de son
état sans toucher aux fichiers. Appliquez ce plan et vérifiez :

```bash
terraform apply -input=false retrait.plan | grep -E "^Apply"
terraform state list; ls brouillons
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
local_file.archive
devis.txt
relance.txt
```

Les brouillons ont quitté l'état, les fichiers sont toujours là. Contrairement
à `terraform state rm`, ce retrait passe par un plan que l'on peut relire avant
d'appliquer.

## 🔄 Exercice 3 : un provisioner de destruction qui ne part plus

Un service écrit une ligne dans un journal quand il est détruit, grâce à un
provisioner `when = destroy`. Créez-le, puis forcez son remplacement :

```bash
cat > service.tf <<'EOF'
resource "terraform_data" "service" {
  input = "v1"

  provisioner "local-exec" {
    when    = destroy
    command = "echo arret-${self.output} >> journal.txt"
  }
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform apply -auto-approve -input=false -replace=terraform_data.service | grep -oE "(Creating|Destroying)\.\.\."
cat journal.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
Destroying...
Creating...
arret-v1
```

Par défaut, Terraform détruit d'abord, puis crée. Le provisioner a tourné et
le journal contient sa ligne. Ajoutez `create_before_destroy` et remplacez le
service une deuxième fois :

```bash
cat > service.tf <<'EOF'
resource "terraform_data" "service" {
  input = "v1"

  lifecycle {
    create_before_destroy = true
  }

  provisioner "local-exec" {
    when    = destroy
    command = "echo arret-${self.output} >> journal.txt"
  }
}
EOF
terraform apply -auto-approve -input=false -replace=terraform_data.service | grep -oE "(Creating|Destroying)\.\.\."
cat journal.txt
```

```text
Creating...
Destroying...
arret-v1
```

L'ordre s'inverse : le nouveau service existe avant que l'ancien disparaisse.
Le journal, lui, n'a pas reçu de deuxième ligne. Avec `create_before_destroy`,
Terraform ne lance plus les provisioners de destruction. Si un tel provisioner
retire une machine d'un équilibreur de charge ou d'un inventaire, cette étape
ne se fait plus, sans aucun message d'erreur.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-cycle; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-lifecycle
dsoxlab check write-code-lifecycle
```

```text
╭─ Résultat : write-code-lifecycle ──╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/10 tests  │
╰────────────────────────────────────╯
```

0 sur 10 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : poser sur une application et ses fichiers les règles
de cycle de vie qui conviennent, chacune sur la bonne ressource, et le
prouver dans le plan JSON.

```bash
dsoxlab run write-code-lifecycle
dsoxlab challenge write-code-lifecycle
```
