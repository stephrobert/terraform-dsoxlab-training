# The count = 0 trap, messages that quote the value, a check that reads nothing

The lesson presents the four validation levels: `validation`, `precondition`,
`postcondition` and the `check` block. It points out that a `precondition` is
never evaluated on a resource with zero instances, without making you see it.
This course makes you go through that trap and its fix, write several rules on
the same variable with messages that quote the rejected value, and see what a
`check` block does when its data source cannot read anything.

You work in a scratch directory in your home directory, with the variables
`replicas`, `zone` and `port` and `terraform_data` resources. The challenge is
about other variables and makes the four levels coexist: you will write it on
your own, at the end.

Related lesson: [Custom conditions](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/custom-conditions/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-validation-check-preconditions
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

## 🕳️ Exercise 1: a precondition that stays silent at zero instances

A resource using `count` carries a `precondition`: the zone must be set.

```bash
mkdir -p ~/essai-garde && cd ~/essai-garde
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 1
}

variable "zone" {
  type    = string
  default = ""
}

resource "terraform_data" "replica" {
  count = var.replicas
  input = "replica-${count.index}"

  lifecycle {
    precondition {
      condition     = var.zone != ""
      error_message = "La zone doit être renseignée."
    }
  }
}
EOF
terraform init -input=false | grep successfully
terraform plan -input=false 2>&1 | grep -E "^Error|renseignée"
```

```text
Terraform has been successfully initialized!
Error: Resource precondition failed
La zone doit être renseignée.
```

With one replica, the empty zone is refused. Go down to zero replicas, the zone
still empty:

```bash
terraform plan -input=false -var replicas=0 2>&1 | grep -E "^(Error|No changes)"
```

```text
No changes. Your infrastructure matches the configuration.
```

The plan goes through. The `precondition` is evaluated for each instance, and
there are none: the rule is no longer checked at all. When a rule is about an
input and must hold whatever the number of instances, it belongs in the
variable's `validation`. Rewrite `main.tf`:

```bash
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 1
}

variable "zone" {
  type    = string
  default = ""

  validation {
    condition     = var.zone != ""
    error_message = "La zone doit être renseignée."
  }
}

resource "terraform_data" "replica" {
  count = var.replicas
  input = "replica-${count.index}"
}
EOF
terraform plan -input=false -var replicas=0 2>&1 | grep -E "^(Error|No changes)|renseignée"
terraform plan -input=false -var replicas=0 -var zone=eu 2>&1 | grep -E "^(Error|No changes)"
```

```text
Error: Invalid value for variable
La zone doit être renseignée.
No changes. Your infrastructure matches the configuration.
```

At zero replicas, the empty zone is now refused. With a zone, the plan goes
through.

## 💬 Exercise 2: several rules, one message per rule

A variable can carry several `validation` blocks. Each block has its own
message, and that message can quote the rejected value. Add a `port` variable
with two rules, and a resource that uses it:

```bash
cat > port.tf <<'EOF'
variable "port" {
  type    = number
  default = 8080

  validation {
    condition     = var.port >= 1024
    error_message = "Le port ${var.port} est privilégié : choisissez 1024 ou plus."
  }

  validation {
    condition     = floor(var.port) == var.port
    error_message = "Le port doit être un entier, pas ${var.port}."
  }
}

resource "terraform_data" "service" {
  input = var.port
}
EOF
terraform plan -input=false -var zone=eu -var port=80 2>&1 | grep -E "^Error|Le port"
```

```text
Error: Invalid value for variable
Le port 80 est privilégié : choisissez 1024 ou plus.
```

The message says which value was refused. Now give a value that breaks both
rules:

```bash
terraform plan -input=false -var zone=eu -var port=80.5 2>&1 | grep -E "^Error|Le port"
terraform plan -input=false -var zone=eu 2>&1 | grep -E "^(Error|Plan)"
```

```text
Error: Invalid value for variable
Le port 80.5 est privilégié : choisissez 1024 ou plus.
Error: Invalid value for variable
Le port doit être un entier, pas 80.5.
Plan: 2 to add, 0 to change, 0 to destroy.
```

Terraform evaluates every rule and shows one error per broken rule. A single
rule testing everything at once could only show one message, without saying
what is wrong. With the default value, 8080, the plan goes through.

## 🩺 Exercise 3: a check whose data source fails

A `check` block verifies that a backup report exists and is not empty. Its data
source reads a `rapport.txt` file that does not exist yet:

```bash
cat > sante.tf <<'EOF'
check "rapport_present" {
  data "local_file" "rapport" {
    filename = "${path.module}/rapport.txt"
  }

  assert {
    condition     = length(data.local_file.rapport.content) > 0
    error_message = "Le rapport est vide."
  }
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false -var zone=eu 2>&1 | sed -n '/^Warning/,$p'
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Warning: Read local file data source error

  with data.local_file.rapport,
  on sante.tf line 2, in check "rapport_present":
   2:   data "local_file" "rapport" {

The file at given path cannot be read.

+Original Error: open ./rapport.txt: no such file or directory

Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Outside a `check`, a data source that cannot read its file makes the plan fail.
Inside a `check`, its error becomes a warning, and the apply creates the
resources. The `assert` message does not show up: the condition could not be
evaluated. The verdict can still be read in the state:

```bash
terraform show -json | jq -c '.checks[] | {kind: .address.kind, status}'
```

```text
{"kind":"check","status":"fail"}
{"kind":"var","status":"pass"}
{"kind":"var","status":"pass"}
```

Create the report, then apply again:

```bash
echo "sauvegarde OK" > rapport.txt
terraform apply -auto-approve -input=false -var zone=eu 2>&1 | grep -E "^(Warning|Apply)"
terraform show -json | jq -c '.checks[] | {kind: .address.kind, status}'
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
{"kind":"check","status":"pass"}
{"kind":"var","status":"pass"}
{"kind":"var","status":"pass"}
```

The warning is gone and the `check` turns `pass`. A `check` can therefore watch
something that does not exist yet, or no longer exists, without ever blocking
the deployment: that is its job. To follow it, read its `status` rather than
the apply output.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-garde; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-validation-check-preconditions
dsoxlab check write-code-validation-check-preconditions
```

```text
╭─ Result: write-code-validation-check-preconditions ─╮
│  0 / 100 pts                                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests                    │
╰─────────────────────────────────────────────────────╯
```

0 out of 5: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: make the four levels coexist in the same
configuration, and prove, on JSON and exit codes, which one stops the operation
and which one only warns.

```bash
dsoxlab run write-code-validation-check-preconditions
dsoxlab challenge write-code-validation-check-preconditions
```
