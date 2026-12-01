# A protection that also blocks a replacement, a removal without destruction, a provisioner that no longer runs

The lesson presents the rules of the `lifecycle` block: `create_before_destroy`,
`prevent_destroy`, `ignore_changes`, `replace_triggered_by`, the conditions,
and the `removed` block. This course makes you check three of their effects
that people often find out too late: `prevent_destroy` also blocks a
replacement and refuses a variable, a `removed` block destroys by default, and
`create_before_destroy` stops a destroy-time provisioner from running.

You work in a scratch directory in your home directory, with archives, drafts
and a service. The challenge is about an application and its files, to which
you will add the lifecycle rules on your own, at the end.

Related lesson: [The Terraform lifecycle block](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/lifecycle-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-lifecycle
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2, the
`hashicorp/local` 2.9.1 provider and jq 1.7.

## 🔒 Exercise 1: a protection that also blocks a replacement

An invoice archive carries the year in its file name, and it is protected by
`prevent_destroy`:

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

Change the year (`annee`). The new file name forces Terraform to replace the
archive:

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

You did not ask for any destruction. A replacement still starts by destroying
the old object, and the protection refuses the whole plan. A protected
resource can therefore only change in place.

Now try to make the protection configurable through a variable:

```bash
sed -i "s/prevent_destroy = true/prevent_destroy = var.protege/" archive.tf; terraform plan -input=false 2>&1 | grep -E "^Error|Variables"
```

```text
Error: Variables not allowed
Variables may not be used here.
Error: Unsuitable value type
```

Terraform reads the `lifecycle` rules while it builds the graph, before it
evaluates variables. They therefore only accept hardcoded values. Put the
literal value back:

```bash
sed -i "s/prevent_destroy = var.protege/prevent_destroy = true/" archive.tf; terraform plan -input=false 2>&1 | grep -E "^(Error|No changes)"
```

```text
No changes. Your infrastructure matches the configuration.
```

## 🗑️ Exercise 2: remove resources without destroying them

Create two drafts (`brouillon`), then decide that Terraform must no longer
manage them, without deleting the files:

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

Replace the `resource` block with a `removed` block, with no other argument:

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

The plan would destroy both files: with nothing more, a `removed` block
destroys. Do not apply this plan. Add `destroy = false`:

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

The plan summary shows 0 everywhere and says nothing about the drafts. The
JSON shows the `forget` action: Terraform will remove both drafts from its
state without touching the files. Apply this plan and check:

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

The drafts have left the state, the files are still there. Unlike
`terraform state rm`, this removal goes through a plan you can review before
applying it.

## 🔄 Exercise 3: a destroy-time provisioner that no longer runs

A service writes a line to a log when it is destroyed, thanks to a
`when = destroy` provisioner. Create it, then force its replacement:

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

By default, Terraform destroys first, then creates. The provisioner ran and the
log holds its line (`arret` means stop). Add `create_before_destroy` and
replace the service a second time:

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

The order is reversed: the new service exists before the old one goes away.
The log, however, did not get a second line. With `create_before_destroy`,
Terraform no longer runs destroy-time provisioners. If such a provisioner
removes a machine from a load balancer or an inventory, that step no longer
happens, without any error message.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-cycle; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-lifecycle
dsoxlab check write-code-lifecycle
```

```text
╭─── Result: write-code-lifecycle ───╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/10 tests  │
╰────────────────────────────────────╯
```

0 out of 10: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: add the right lifecycle rules to an
application and its files, each one on the right resource, and prove it in the
plan JSON.

```bash
dsoxlab run write-code-lifecycle
dsoxlab challenge write-code-lifecycle
```
