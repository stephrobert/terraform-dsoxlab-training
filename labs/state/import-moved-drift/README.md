# Adopt objects created by hand, then move them into a module without recreating them

The lesson separates three gestures that are often confused: importing an
object that already exists, moving its address in the code, and changing the
object itself. This course has you practise them on a Vault server: you adopt
objects created outside Terraform, complete a generated configuration, adopt a
forgotten dependency on its own, move a mount into a module without recreating
it, and reconcile a drift by aligning the code on reality.

You work in a scratch directory in your home folder, on a `labo` mount, a
`smtp` secret, a `labo-lecture` policy and an `annuaire` mount. The challenge
covers other objects, those of a payroll team and of accounting archives, which
you will handle alone, at the end.

Related page: [Adopt an infrastructure and refactor it without recreating it](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/state/importer-et-refactorer-sans-recreer/)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run state-import-moved-drift
```

dsoxlab starts a Vault development server, reachable on
`http://127.0.0.1:8200` with the `root` token. You are now in `challenge/work`,
the challenge directory. Leave it alone during the course.

The outputs were captured on 4 December 2026 with Terraform 1.17.2, the
`hashicorp/vault` provider 5.14.0, Vault 1.21.4, curl 8.18.0 and jq 1.7.

## 🧱 Exercise 1: create objects outside Terraform

To adopt, you need objects that exist without Terraform. Create them with the
Vault API: a KV version 2 mount, a secret in it, a policy.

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

The last line is the mount's **accessor**. Vault draws a new one every time a
mount is created. Write yours down: if it changes later, the mount was
recreated, and the secrets it held are gone with it. It is your witness for the
whole course.

## 📥 Exercise 2: import, complete the generated configuration, read the plan

Declare the provider, then one `import` block per object. Each block says where
the object goes in the code (`to`) and how to find it in Vault (`id`):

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

`-generate-config-out` wrote `genere.tf`, one `resource` block per imported
object, then the plan failed on that file. The generated configuration is a
first draft: it has to be read. Look for what makes it invalid:

```bash
grep -nE '^ +id +=|# sensitive' genere.tf
```

```text
6:  id        = "labo-lecture"
23:  id                           = "labo"
42:  data_json            = null # sensitive
47:  id                   = "labo/data/smtp"
```

Two defects. The generator copied the `id` attribute, which the provider
computes and rejects in the code. And it could not write the secret's content,
which is sensitive: `data_json` is `null`. Remove the `id` lines, then write the
secret's current content, the one you set in exercise 1:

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

Read this plan before applying it. The mount and the policy are only imported.
The secret is imported **and changed**: the provider does not read back
`data_json`, `delete_all_versions` or `disable_read` on import, so it writes
them. With this provider, that happens to every imported `vault_kv_secret_v2`,
even with an exact configuration. What matters is that the written value is the
right one. Apply, then compare:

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

The accessor did not move: the mount is the same object, now managed. The
secret went to version 2, with the same content. Had you written another value
in `data_json`, the import would have overwritten it with no other warning than
the `updated in-place` line of the plan.

## 🔗 Exercise 3: a dependency that was not imported

An imported object often depends on another one. Create a second mount and a
secret in it, still outside Terraform:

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

Describe both, but import only the secret:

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

`will be created` on a mount that already exists: the plan does not know it
exists, since nothing imported it. Apply to see what Vault thinks of it:

```bash
terraform apply -auto-approve -input=false -no-color 2>&1 | grep -E "Creating|Import complete|^Error|already in use"
```

```text
vault_kv_secret_v2.ldap: Import complete [id=annuaire/data/ldap]
vault_mount.annuaire: Creating...
Error: error writing to Vault: Error making API request.
* path is already in use at annuaire/
```

Vault rejects the creation. Note also that the secret's import went through
before the error: it is already in the state. A dependency is adopted on its
own, with its own `import` block:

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

Here Vault refused the creation, so nothing was broken. With an object the API
lets you overwrite, like a policy, the same mistake would have gone through
silently. The rule stays the same: in an adoption plan, a `will be created`
line is a stop sign.

## 📦 Exercise 4: move the mount into a module, without recreating it

The `labo` mount has to go through a shared module. Write the module:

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

Then edit two files by hand. In `genere.tf`, delete the
`resource "vault_mount" "labo"` block (with its `# __generated__` comment) and
replace `mount = "labo"` with `mount = module.labo.chemin`. In `import.tf`,
remove the mount's `import` block: it is already applied, and its address no
longer exists. Check what is left:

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

Do not apply this plan. For Terraform, the old address vanished from the code
and a new one appeared: it destroys one and creates the other. The mount would
be deleted with its secret, then recreated empty. A `moved` block tells it this
is the same object:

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

Same accessor as in exercise 1: only the address changed in the state. The
object in Vault was not touched.

## 🚧 Exercise 5: a moved does not cross states

A `moved` block acts on the state of the folder where it is planned, and on
that state only. Copy the configuration into another folder, which has no
state, and plan:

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

No `has moved` line: in this empty state, `vault_mount.labo` does not exist,
and the block is ignored without a word. The mount is planned for creation, and
Vault would reject it as in exercise 3. The copied `import` blocks, on the
other hand, act in the new state, hence the `4 to import`. For an object to
change state, it must be adopted in the new one and removed from the old one. A
`moved` does not do that job.

## 🔄 Exercise 6: reconcile a drift by aligning the code

Someone edits the policy directly in Vault, to add `list`:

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

The plan wants to remove `list`. Read the direction of the diff: the `-` line
is what Vault holds today, the `+` line is what the code enforces. If the change
was intended, do not apply: the code has to follow. Align it:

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

The code describes reality again, and the plan returns 0.

## 🧹 Cleanup

Remove from Vault what the course created, then delete both scratch
directories. The last command counts the ones that remain:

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

Then leave the lab session and reset the lab. `dsoxlab reset` recreates the
Vault server and replays the challenge preparation. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset state-import-moved-drift
dsoxlab check state-import-moved-drift
```

```text
╭─ Result: state-import-moved-drift ─╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests   │
╰────────────────────────────────────╯
```

0 out of 6: that is the expected result. The challenge is waiting, untouched.

## 🎯 The challenge

Your turn, alone this time: adopt the mount, the secret and the policy of a
payroll team, created by hand, move the archives mount into the shared module
without losing what it holds, and leave an empty plan.

```bash
dsoxlab run state-import-moved-drift
dsoxlab challenge state-import-moved-drift
```
