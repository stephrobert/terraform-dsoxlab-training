# Describe the desired state and let Terraform work out the actions

The lesson contrasts a script, which chains steps, with Terraform, which is
given a final state and works out the actions itself. This course shows you
that calculation on local objects. You will see an in-place update and a
replacement, a random value that stays stable and is then regenerated, a block
removed from the code that Terraform destroys, and block order that does not
matter.

You work in a scratch directory in your home directory, with `terraform_data`
resources and a `random_integer`. The challenge is about another script and
another configuration, which you will complete on your own at the end.

Related lesson: [Declarative vs imperative](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/declaratif-vs-imperatif/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-declarative-vs-imperative
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/random` provider 3.9.1.

## ✏️ Exercise 1: update in place or replace

The lesson shows that a RAM change happens in place, while a name change
recreates the VM. The same split exists on `terraform_data`, a resource built
into Terraform that needs no provider: changing `input` updates the resource,
changing `triggers_replace` replaces it.

```bash
mkdir -p ~/essai-declaratif && cd ~/essai-declaratif
cat > main.tf <<'EOF'
resource "terraform_data" "serveur" {
  input            = "1024"
  triggers_replace = "debian-13"
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Change `input`, as you would move from 1024 to 2048 MB of RAM, and ask for a
plan:

```bash
sed -i 's/"1024"/"2048"/' main.tf
terraform plan | grep -E "update in-place|^ +~ |^Plan:"
terraform apply -auto-approve | tail -1
```

```text
  ~ update in-place
  ~ resource "terraform_data" "serveur" {
      ~ input            = "1024" -> "2048"
      ~ output           = "1024" -> (known after apply)
Plan: 0 to add, 1 to change, 0 to destroy.
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
```

The `~` symbol announces an in-place update: `1 to change`, nothing destroyed.
You did not write "update": you wrote the new value, and Terraform chose the
action. Now change `triggers_replace`, as you would change the machine's
operating system:

```bash
sed -i 's/debian-13/debian-14/' main.tf
terraform plan | grep -E "must be replaced|^Plan:"
terraform apply -auto-approve | tail -1
```

```text
  # terraform_data.serveur must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

This time, `must be replaced`: Terraform destroys the old resource and creates a
new one. Always read that line before an `apply`. On a real VM, a replacement
means a brand new machine, and the data on its disk is lost.

## 🎲 Exercise 2: a stable random value, then a regenerated one

A script that picks a random number picks a new one on every run. A
`random_integer` resource picks it once, then keeps it in the state. Add one,
with `keepers`: the list of values that trigger a new pick when they change.

```bash
cat > hasard.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

resource "random_integer" "port" {
  min = 8000
  max = 8999
  keepers = {
    version = "v1"
  }
}

output "port" {
  value = random_integer.port.result
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve | grep -E "Apply complete|^port"
terraform apply -auto-approve | grep -E "Apply complete|^port"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
port = 8256
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
port = 8256
```

Your port will differ, it is a random pick. What matters: it is the same on both
`apply` runs. `init` installed the provider because the file declares a new one.
Now change the `keepers` value:

```bash
sed -i 's/"v1"/"v2"/' hasard.tf
terraform plan | grep -E "must be replaced|forces replacement|^Plan:"
terraform apply -auto-approve | grep -E "Apply complete|^port"
```

```text
  # random_integer.port must be replaced
      ~ keepers = { # forces replacement
Plan: 1 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
port = 8233
```

`# forces replacement` points to the argument responsible for the replacement:
`keepers`. A new port is picked. As long as `keepers` does not change, the value
stays stable, however many times you apply.

## 🗑️ Exercise 3: removing a block from the code asks for its destruction

With a script, deleting what you created takes another script. In declarative
code, it is enough for the resource to no longer be described. Delete the
`hasard.tf` file:

```bash
rm hasard.tf
terraform plan | grep -E "will be destroyed|not in configuration|^Plan:"
terraform apply -auto-approve | tail -1
```

```text
  # random_integer.port will be destroyed
  # (because random_integer.port is not in configuration)
Plan: 0 to add, 0 to change, 1 to destroy.
Apply complete! Resources: 0 added, 0 changed, 1 destroyed.
```

Terraform gives the reason: the resource is in the state but no longer in the
configuration. Remember the other side of this: deleting a `.tf` file by
mistake asks for the destruction of everything it described. The plan tells
you, as long as you read it.

## 🔀 Exercise 4: block order does not matter

A script runs from top to bottom. A Terraform file does not: Terraform works
out the order from the references between resources. Rewrite `main.tf`,
declaring an application **before** the server it depends on:

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "application" {
  input = "app sur ${terraform_data.serveur.output}"
}

resource "terraform_data" "serveur" {
  input            = "2048"
  triggers_replace = "debian-14"
}

output "application" {
  value = terraform_data.application.output
}
EOF
terraform apply -auto-approve | grep -E "Creation complete|Apply complete|^application"
terraform plan | tail -2
```

```text
terraform_data.application: Creation complete after 0s [id=a2653ccd-c25e-4d3d-b072-ced2dc0965c8]
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
application = "app sur 2048"
Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

The application is created with the server's value, `app sur 2048`, even though
it is written first. The reference `terraform_data.serveur.output` is enough for
Terraform to know that the server comes first. The server itself did not move:
you moved it in the file without changing what it describes, and the second
plan offers nothing.

## 🧹 Clean up

Destroy what Terraform created, then remove the scratch directory. The last
command counts the scratch directories left:

```bash
terraform destroy -auto-approve | tail -1
cd ~
rm -rf ~/essai-declaratif; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 2 destroyed.
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-declarative-vs-imperative
dsoxlab check getting-started-declarative-vs-imperative
```

```text
╭─ Result: getting-started-declarative-vs-imperative ─╮
│  0 / 100 pts                                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests                    │
╰─────────────────────────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: get from Terraform the result of a script that
drifts on every run, then prove that the configuration does not move any more.

```bash
dsoxlab run getting-started-declarative-vs-imperative
dsoxlab challenge getting-started-declarative-vs-imperative
```
