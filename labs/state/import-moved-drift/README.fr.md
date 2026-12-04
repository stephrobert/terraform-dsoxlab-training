# Adopter des objets créés à la main, puis les ranger dans un module sans les recréer

La leçon distingue trois gestes qu'on confond souvent : importer un objet qui
existe déjà, déplacer son adresse dans le code, et modifier l'objet lui-même.
Ce cours vous les fait jouer sur un serveur Vault : vous adoptez des objets
créés hors Terraform, vous complétez une configuration générée, vous adoptez à
part une dépendance oubliée, vous rangez un montage dans un module sans le
recréer, et vous réconciliez une dérive en alignant le code sur le réel.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, sur un
montage `labo`, un secret `smtp`, une politique `labo-lecture` et un montage
`annuaire`. Le challenge porte sur d'autres objets, ceux d'une équipe paie et
d'archives comptables, que vous traiterez seul, à la fin.

Page associée : [Adopter une infrastructure et la refactorer sans la recréer](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/importer-et-refactorer-sans-recreer/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run state-import-moved-drift
```

dsoxlab démarre un serveur Vault de développement, joignable sur
`http://127.0.0.1:8200` avec le jeton `root`. Vous êtes maintenant dans
`challenge/work`, le répertoire du challenge. N'y touchez pas pendant le cours.

Les sorties ont été relevées le 4 décembre 2026 avec Terraform 1.17.2, le
provider `hashicorp/vault` 5.14.0, Vault 1.21.4, curl 8.18.0 et jq 1.7.

## 🧱 Exercice 1 : créer des objets hors de Terraform

Pour adopter, il faut des objets qui existent sans Terraform. Créez-les avec
l'API de Vault : un montage KV version 2, un secret dedans, une politique.

```bash
export VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN=root
mkdir -p ~/essai-import && cd ~/essai-import
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" \
  -d '{"type": "kv", "options": {"version": "2"}}' "$VAULT_ADDR/v1/sys/mounts/labo"
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" \
  -d '{"data": {"hote": "smtp.labo", "port": "587"}}' "$VAULT_ADDR/v1/labo/data/smtp"
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" -X PUT \
  -d '{"policy": "path \"labo/data/*\" {\n  capabilities = [\"read\"]\n}\n"}' \
  "$VAULT_ADDR/v1/sys/policies/acl/labo-lecture"
curl -s -H "X-Vault-Token: $VAULT_TOKEN" "$VAULT_ADDR/v1/sys/mounts" | jq -r '."labo/".accessor'
```

```text
204
200
204
kv_febd3a8c
```

La dernière ligne est l'**accessor** du montage. Vault en tire un nouveau à
chaque création de montage. Notez le vôtre : s'il change plus tard, le montage a
été recréé, et les secrets qu'il portait ont disparu avec lui. C'est votre
témoin pour tout le cours.

## 📥 Exercice 2 : importer, compléter la configuration générée, relire le plan

Déclarez le provider, puis un bloc `import` par objet. Chaque bloc dit où
ranger l'objet dans le code (`to`) et comment le trouver dans Vault (`id`) :

```bash
cat > providers.tf <<'EOF'
terraform {
  required_version = "~> 1.17.0"
  required_providers {
    vault = {
      source  = "hashicorp/vault"
      version = "~> 5.0"
    }
  }
}

provider "vault" {
  skip_child_token = true
}
EOF
cat > import.tf <<'EOF'
import {
  to = vault_mount.labo
  id = "labo"
}

import {
  to = vault_kv_secret_v2.smtp
  id = "labo/data/smtp"
}

import {
  to = vault_policy.labo_lecture
  id = "labo-lecture"
}
EOF
terraform init -input=false -no-color | grep -E "Installed|successfully"
terraform plan -input=false -no-color -generate-config-out=genere.tf 2>&1 | grep -E "^Error|with vault"
```

```text
- Installed hashicorp/vault v5.14.0 (signed by HashiCorp)
Terraform has been successfully initialized!
Error: Invalid or unknown key
  with vault_policy.labo_lecture,
Error: Invalid or unknown key
  with vault_kv_secret_v2.smtp,
Error: Invalid or unknown key
  with vault_mount.labo,
```

`-generate-config-out` a écrit `genere.tf`, un bloc `resource` par objet
importé, puis le plan a échoué sur ce fichier. La configuration générée est un
premier jet : il faut la relire. Cherchez ce qui la rend invalide :

```bash
grep -nE '^ +id +=|# sensitive' genere.tf
```

```text
6:  id        = "labo-lecture"
23:  id                           = "labo"
42:  data_json            = null # sensitive
47:  id                   = "labo/data/smtp"
```

Deux défauts. Le générateur a recopié l'attribut `id`, que le provider calcule
et refuse dans le code. Et il n'a pas pu écrire le contenu du secret, qui est
sensible : `data_json` vaut `null`. Retirez les `id`, puis écrivez le contenu
actuel du secret, celui que vous avez mis à l'exercice 1 :

```bash
sed -i '/^ *id *= /d' genere.tf
sed -i 's|data_json            = null # sensitive|data_json            = jsonencode({ hote = "smtp.labo", port = "587" })|' genere.tf
terraform plan -input=false -no-color | grep -E "will be|imported from|^ +[+~] [a-z_]+ +=|^Plan"
```

```text
  # vault_kv_secret_v2.smtp will be updated in-place
  # (imported from "labo/data/smtp")
      + data_json           = (sensitive value)
      + delete_all_versions = false
      + disable_read        = false
  # vault_mount.labo will be imported
  # vault_policy.labo_lecture will be imported
Plan: 3 to import, 0 to add, 1 to change, 0 to destroy.
```

Lisez ce plan avant de l'appliquer. Le montage et la politique sont seulement
importés. Le secret, lui, est importé **et modifié** : le provider ne relit pas
`data_json`, `delete_all_versions` ni `disable_read` à l'import, alors il les
écrit. Avec ce provider, c'est le cas de tout `vault_kv_secret_v2` importé,
même avec une configuration exacte. Ce qui compte, c'est que la valeur écrite
soit la bonne. Appliquez, puis comparez :

```bash
terraform apply -auto-approve -input=false -no-color | grep -E "^Apply"
curl -s -H "X-Vault-Token: $VAULT_TOKEN" "$VAULT_ADDR/v1/sys/mounts" | jq -r '."labo/".accessor'
curl -s -H "X-Vault-Token: $VAULT_TOKEN" "$VAULT_ADDR/v1/labo/data/smtp" | jq -c '.data | {data, version: .metadata.version}'
```

```text
Apply complete! Resources: 3 imported, 0 added, 1 changed, 0 destroyed.
kv_febd3a8c
{"data":{"hote":"smtp.labo","port":"587"},"version":2}
```

L'accessor n'a pas bougé : le montage est le même objet, désormais géré. Le
secret est passé en version 2, avec le même contenu. Si vous aviez écrit une
autre valeur dans `data_json`, l'import l'aurait écrasée sans prévenir, hormis
la ligne `updated in-place` du plan.

## 🔗 Exercice 3 : une dépendance non importée

Un objet importé dépend souvent d'un autre. Créez un second montage et un
secret dedans, toujours hors Terraform :

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" \
  -d '{"type": "kv", "options": {"version": "2"}}' "$VAULT_ADDR/v1/sys/mounts/annuaire"
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" \
  -d '{"data": {"serveur": "ldap.labo"}}' "$VAULT_ADDR/v1/annuaire/data/ldap"
```

```text
204
200
```

Décrivez les deux, mais n'importez que le secret :

```bash
cat > annuaire.tf <<'EOF'
resource "vault_mount" "annuaire" {
  path = "annuaire"
  type = "kv"
  options = {
    version = "2"
  }
}

resource "vault_kv_secret_v2" "ldap" {
  mount     = vault_mount.annuaire.path
  name      = "ldap"
  data_json = jsonencode({ serveur = "ldap.labo" })
}

import {
  to = vault_kv_secret_v2.ldap
  id = "annuaire/data/ldap"
}
EOF
terraform plan -input=false -no-color | grep -E "will be|^Plan"
```

```text
  # vault_kv_secret_v2.ldap will be updated in-place
  # vault_mount.annuaire will be created
Plan: 1 to import, 1 to add, 1 to change, 0 to destroy.
```

`will be created` sur un montage qui existe déjà : le plan ne sait pas qu'il
existe, puisque rien ne l'a importé. Appliquez pour voir ce que Vault en pense :

```bash
terraform apply -auto-approve -input=false -no-color 2>&1 | grep -E "Creating|Import complete|^Error|already in use"
```

```text
vault_kv_secret_v2.ldap: Import complete [id=annuaire/data/ldap]
vault_mount.annuaire: Creating...
Error: error writing to Vault: Error making API request.
* path is already in use at annuaire/
```

Vault refuse la création. Notez aussi que l'import du secret, lui, est passé
avant l'erreur : il est déjà dans le state. Une dépendance s'adopte à part, par
son propre bloc `import` :

```bash
cat >> annuaire.tf <<'EOF'

import {
  to = vault_mount.annuaire
  id = "annuaire"
}
EOF
terraform plan -input=false -no-color | grep -E "will be|^Plan"
terraform apply -auto-approve -input=false -no-color | grep -E "^Apply"
```

```text
  # vault_kv_secret_v2.ldap will be updated in-place
  # vault_mount.annuaire will be imported
Plan: 1 to import, 0 to add, 1 to change, 0 to destroy.
Apply complete! Resources: 1 imported, 0 added, 1 changed, 0 destroyed.
```

Ici, Vault a refusé la création, donc rien n'a été cassé. Avec un objet que
l'API laisse écraser, comme une politique, la même erreur serait passée sans
bruit. La règle reste la même : sur un plan d'adoption, une ligne
`will be created` est un signal d'arrêt.

## 📦 Exercice 4 : ranger le montage dans un module, sans le recréer

Le montage `labo` doit passer par un module commun. Écrivez le module :

```bash
mkdir -p modules/montage
cat > modules/montage/main.tf <<'EOF'
variable "chemin" {
  type = string
}

resource "vault_mount" "this" {
  path = var.chemin
  type = "kv"
  options = {
    version = "2"
  }
}

output "chemin" {
  value = vault_mount.this.path
}
EOF
cat > labo.tf <<'EOF'
module "labo" {
  source = "./modules/montage"
  chemin = "labo"
}
EOF
```

Puis modifiez deux fichiers à la main. Dans `genere.tf`, supprimez le bloc
`resource "vault_mount" "labo"` (avec son commentaire `# __generated__`) et
remplacez `mount = "labo"` par `mount = module.labo.chemin`. Dans `import.tf`,
retirez le bloc `import` du montage : il est déjà appliqué, et son adresse
n'existe plus. Vérifiez ce qui reste :

```bash
grep -nE 'labo' genere.tf import.tf labo.tf
terraform init -input=false -no-color | grep successfully
terraform plan -input=false -no-color | grep -E "will be|must be|^Plan"
```

```text
genere.tf:5:resource "vault_policy" "labo_lecture" {
genere.tf:6:  name      = "labo-lecture"
genere.tf:8:  policy    = "path \"labo/data/*\" {\n  capabilities = [\"read\"]\n}\n"
genere.tf:15:  data_json            = jsonencode({ hote = "smtp.labo", port = "587" })
genere.tf:20:  mount                = module.labo.chemin
import.tf:4:  id = "labo/data/smtp"
import.tf:8:  to = vault_policy.labo_lecture
import.tf:9:  id = "labo-lecture"
labo.tf:1:module "labo" {
labo.tf:3:  chemin = "labo"
Terraform has been successfully initialized!
  # vault_mount.labo will be destroyed
  # module.labo.vault_mount.this will be created
Plan: 1 to add, 0 to change, 1 to destroy.
```

N'appliquez pas ce plan. Pour Terraform, l'ancienne adresse a disparu du code
et une nouvelle est apparue : il détruit l'une et crée l'autre. Le montage
serait supprimé avec son secret, puis recréé vide. Un bloc `moved` lui dit que
c'est le même objet :

```bash
cat >> labo.tf <<'EOF'

moved {
  from = vault_mount.labo
  to   = module.labo.vault_mount.this
}
EOF
terraform plan -input=false -no-color | grep -E "has moved|will be|^Plan"
terraform apply -auto-approve -input=false -no-color | grep -E "^Apply"
curl -s -H "X-Vault-Token: $VAULT_TOKEN" "$VAULT_ADDR/v1/sys/mounts" | jq -r '."labo/".accessor'
terraform state list | grep labo
```

```text
  # vault_mount.labo has moved to module.labo.vault_mount.this
Plan: 0 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
kv_febd3a8c
vault_policy.labo_lecture
module.labo.vault_mount.this
```

Même accessor qu'à l'exercice 1 : seule l'adresse a changé dans le state.
L'objet dans Vault n'a pas été touché.

## 🚧 Exercice 5 : un moved ne traverse pas les states

Un bloc `moved` agit sur le state du dossier où il est planifié, et sur lui
seul. Copiez la configuration dans un autre dossier, qui n'a pas de state, et
planifiez :

```bash
mkdir -p ~/essai-import-bis
cp -r ~/essai-import/*.tf ~/essai-import/modules ~/essai-import-bis/
cd ~/essai-import-bis
terraform init -input=false -no-color | grep successfully
terraform plan -input=false -no-color | grep -E "has moved|module.labo.* will be|^Plan"
cd ~/essai-import
```

```text
Terraform has been successfully initialized!
  # module.labo.vault_mount.this will be created
Plan: 4 to import, 1 to add, 2 to change, 0 to destroy.
```

Aucune ligne `has moved` : dans ce state vide, `vault_mount.labo` n'existe
pas, et le bloc est ignoré sans un mot. Le montage est planifié en création, et
Vault la refuserait comme à l'exercice 3. Les blocs `import` copiés, eux,
agissent dans le nouveau state, d'où les `4 to import`. Pour qu'un objet change
de state, il faut l'adopter dans le nouveau et le retirer de l'ancien. Un
`moved` ne fait pas ce travail.

## 🔄 Exercice 6 : réconcilier une dérive en alignant le code

Quelqu'un modifie la politique directement dans Vault, pour ajouter `list` :

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" -X PUT \
  -d '{"policy": "path \"labo/data/*\" {\n  capabilities = [\"read\", \"list\"]\n}\n"}' \
  "$VAULT_ADDR/v1/sys/policies/acl/labo-lecture"
terraform plan -input=false -no-color | sed -n '/will be updated/,/^Plan/p'
```

```text
204
  # vault_policy.labo_lecture will be updated in-place
  ~ resource "vault_policy" "labo_lecture" {
        id     = "labo-lecture"
        name   = "labo-lecture"
      ~ policy = <<-EOT
            path "labo/data/*" {
          -   capabilities = ["read", "list"]
          +   capabilities = ["read"]
            }
        EOT
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

Le plan veut retirer `list`. Lisez le sens du diff : la ligne `-` est ce que
Vault porte aujourd'hui, la ligne `+` est ce que le code impose. Si la
modification est voulue, il ne faut pas appliquer : c'est le code qui doit
suivre. Alignez-le :

```bash
sed -i 's|capabilities = \[\\"read\\"\]|capabilities = [\\"read\\", \\"list\\"]|' genere.tf
grep -n 'capabilities' genere.tf
terraform plan -input=false -no-color -detailed-exitcode | grep -E "^No changes"; echo "code : ${PIPESTATUS[0]}"
```

```text
8:  policy    = "path \"labo/data/*\" {\n  capabilities = [\"read\", \"list\"]\n}\n"
No changes. Your infrastructure matches the configuration.
code : 0
```

Le code décrit de nouveau le réel, et le plan rend 0.

## 🧹 Nettoyage

Retirez de Vault ce que le cours a créé, puis supprimez les deux répertoires
d'essai. La dernière commande compte ceux qui restent :

```bash
for chemin in sys/mounts/labo sys/mounts/annuaire sys/policies/acl/labo-lecture; do
  curl -s -o /dev/null -w '%{http_code}\n' -H "X-Vault-Token: $VAULT_TOKEN" -X DELETE "$VAULT_ADDR/v1/$chemin"
done
cd ~
rm -r ~/essai-import ~/essai-import-bis; ls -d ~/essai-import* 2>/dev/null | wc -l
```

```text
204
204
204
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recrée le serveur Vault et rejoue la préparation du challenge. Il vous demande
de confirmer : répondez `y`.

```bash
exit
dsoxlab reset state-import-moved-drift
dsoxlab check state-import-moved-drift
```

```text
╭─ Résultat : state-import-moved-drift ─╮
│  0 / 100 pts                          │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests      │
╰───────────────────────────────────────╯
```

0 sur 6 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : adopter le montage, le secret et la politique d'une
équipe paie créés à la main, ranger le montage des archives dans le module
commun sans perdre ce qu'il contient, et laisser un plan vide.

```bash
dsoxlab run state-import-moved-drift
dsoxlab challenge state-import-moved-drift
```
