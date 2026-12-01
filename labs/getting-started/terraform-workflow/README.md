# Read a plan before applying it

The lesson walks through the `init`, `plan`, `apply`, `destroy` cycle, and
advises saving the plan without showing how to read it. This course makes you
read a plan's actions in its JSON, reverse the order of a replacement with
`create_before_destroy`, and record a change made outside Terraform without
undoing it, with `-refresh-only`.

You work in a scratch directory in your home directory, with `terraform_data`
resources and a `local_file`, driven by a `palier` variable. The challenge is
about another configuration and another variable, which you will handle on your
own at the end.

Related lesson: [The Terraform workflow](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-terraform-workflow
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
`hashicorp/local` provider 2.9.1 and jq 1.7.

## 🔬 Exercise 1: read a plan's actions in its JSON

Write a `palier` variable and two resources that depend on it. The first gets it
in `input`, the second in `triggers_replace`:

```bash
mkdir -p ~/essai-workflow && cd ~/essai-workflow
cat > main.tf <<'EOF'
variable "palier" {
  type    = string
  default = "bronze"
}

resource "terraform_data" "tarif" {
  input = var.palier
}

resource "terraform_data" "carte" {
  triggers_replace = var.palier
}
EOF
terraform init -input=false | grep successfully
terraform apply -var palier=argent -auto-approve | tail -1
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Prepare the move to the `or` tier, and save the plan:

```bash
terraform plan -var palier=or -out=essai.tfplan | grep -E "^  # |^Plan:"
```

```text
  # terraform_data.carte must be replaced
  # terraform_data.tarif will be updated in-place
Plan: 1 to add, 1 to change, 1 to destroy.
```

This text is written for a human. A script reads the plan converted to JSON by
`terraform show -json`. Every affected resource appears in `resource_changes`,
with its list of actions:

```bash
terraform show -json essai.tfplan > essai.json
jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}' essai.json
```

```text
{"adresse":"terraform_data.carte","actions":["delete","create"]}
{"adresse":"terraform_data.tarif","actions":["update"]}
```

`["update"]` is an in-place update. `["delete", "create"]` is a replacement: two
actions for a single resource. This is the field a review tool or a CI queries
to decide whether a plan destroys something. Apply the saved plan:

```bash
terraform apply essai.tfplan | tail -1
```

```text
Apply complete! Resources: 1 added, 1 changed, 1 destroyed.
```

## 🔄 Exercise 2: create the replacement before destroying the old one

By default, Terraform destroys first, then creates. In between, the object does
not exist. `create_before_destroy` reverses the order. Add a `badge` resource
that asks for it, and go back to the `argent` tier to create it:

```bash
cat >> main.tf <<'EOF'

resource "terraform_data" "badge" {
  triggers_replace = var.palier

  lifecycle {
    create_before_destroy = true
  }
}
EOF
terraform apply -var palier=argent -auto-approve | tail -1
```

```text
Apply complete! Resources: 2 added, 1 changed, 1 destroyed.
```

The badge is created, and the two other resources go back to the `argent` tier.
Now prepare the move to `or`:

```bash
terraform plan -var palier=or -out=essai.tfplan | grep -E "^  # |^Plan:"
terraform show -json essai.tfplan | jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}'
```

```text
  # terraform_data.badge must be replaced
  # terraform_data.carte must be replaced
  # terraform_data.tarif will be updated in-place
Plan: 2 to add, 1 to change, 2 to destroy.
{"adresse":"terraform_data.badge","actions":["create","delete"]}
{"adresse":"terraform_data.carte","actions":["delete","create"]}
{"adresse":"terraform_data.tarif","actions":["update"]}
```

The text announces two identical replacements. The JSON tells them apart:
`["create","delete"]` for the badge, `["delete","create"]` for the card. Apply,
and look at the order of operations:

```bash
terraform apply essai.tfplan | grep -E "Creating|Destroying|Apply complete"
```

```text
terraform_data.carte: Destroying... [id=8251d43f-658a-6526-11b1-d434b261e23f]
terraform_data.badge: Creating...
terraform_data.carte: Creating...
terraform_data.badge (deposed object d5680d68): Destroying... [id=7454aaef-8bf9-ab99-a18a-8c2c5be37415]
Apply complete! Resources: 2 added, 1 changed, 2 destroyed.
```

The card is destroyed before being created again. The new badge is created
first. The old one, marked `deposed`, is only destroyed at the end. On a real
service, this is what avoids an outage. Your IDs will differ.

## 🔍 Exercise 3: record drift without undoing it

Add a file managed by Terraform, then delete it by hand:

```bash
cat > fichier.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "note" {
  filename = "${path.module}/note.txt"
  content  = "palier ${var.palier}\n"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -var palier=or -auto-approve | tail -1
rm note.txt
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

A normal `plan` would offer to create the file again. Sometimes you only want
Terraform to acknowledge reality, for example for an object deleted on purpose.
That is the job of `-refresh-only`:

```bash
terraform plan -var palier=or -refresh-only | grep -E "has been deleted|^  # |would update|refresh-only"
```

```text
  # local_file.note has been deleted
This is a refresh-only plan, so Terraform will not take any actions to undo
```

The plan records the deletion and offers no action to undo it. Apply it, then
look at the state and at a normal plan:

```bash
terraform apply -var palier=or -refresh-only -auto-approve | tail -1
terraform state list
terraform plan -var palier=or | grep -E "^  # |^Plan:"
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
terraform_data.badge
terraform_data.carte
terraform_data.tarif
  # local_file.note will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`local_file.note` left the state: Terraform recorded the deletion without
touching anything. But the file is still described in the code, so the next plan
offers to create it. `-refresh-only` updates the state, it does not change what
you declared.

## 🧹 Clean up

Destroy what Terraform created, then remove the scratch directory. The last
command counts the scratch directories left:

```bash
terraform destroy -var palier=or -auto-approve | tail -1
cd ~
rm -rf ~/essai-workflow; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 3 destroyed.
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-terraform-workflow
dsoxlab check getting-started-terraform-workflow
```

```text
╭─ Result: getting-started-terraform-workflow ─╮
│  0 / 100 pts                                 │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests             │
╰──────────────────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: change a variable that five resources depend
on, save the plan, sort each affected resource between in-place update and
replacement, then apply that very plan.

```bash
dsoxlab run getting-started-terraform-workflow
dsoxlab challenge getting-started-terraform-workflow
```
