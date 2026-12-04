# What Terraform does with a resource name, a plan and a provisioner

The lesson presents the `resource` block, the address that serves as the state
key, and the four operations a plan can propose. This course makes you see
three consequences the lesson announces without showing them: renaming a
resource recreates it, `plan -detailed-exitcode` answers with a code a script
can test, and a failed provisioner leaves a resource marked for replacement.

You work in scratch directories in your home directory, with a `local_file`
and a `terraform_data`. The challenge is about four other resources and their
dependencies, which you will handle on your own at the end.

Related lesson: [Declaring resources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/declarer-ressources/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-declare-resources
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 (4 December for exercise 4)
with Terraform 1.17.2, the
`hashicorp/local` provider 2.9.1 and jq 1.7.

## 🏷️ Exercise 1: renaming a resource recreates it

Create a file managed by a resource named `carnet`:

```bash
mkdir -p ~/essai-ressources && cd ~/essai-ressources
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "carnet" {
  filename = "${path.module}/carnet.txt"
  content  = "premiere ligne\n"
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
terraform state list
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
local_file.carnet
```

Rename the resource to `registre`, and change nothing else. The file, its name
and its content stay the same:

```bash
sed -i 's/"carnet" {/"registre" {/' main.tf
grep resource main.tf
terraform plan -out=essai.tfplan | grep -E "^  # |^Plan:"
terraform show -json essai.tfplan | jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}'
```

```text
resource "local_file" "registre" {
  # local_file.carnet will be destroyed
  # (because local_file.carnet is not in configuration)
  # local_file.registre will be created
Plan: 1 to add, 0 to change, 1 to destroy.
{"adresse":"local_file.carnet","actions":["delete"]}
{"adresse":"local_file.registre","actions":["create"]}
```

Terraform does not see a rename. It sees an address that left the code, so an
object to destroy, and a new address, so an object to create. Apply:

```bash
terraform apply essai.tfplan | grep -E "Destroying|Creating|Apply complete"
terraform state list; cat carnet.txt
```

```text
local_file.carnet: Destroying... [id=50148a436563d7db4f65c28e98df242f3e4cb4ae]
local_file.registre: Creating...
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
local_file.registre
premiere ligne
```

The file was deleted, then written again identically. For a file, this does
not matter. For a database, it means losing data. The `moved` block, covered
later in the path, renames without destroying.

## 🔢 Exercise 2: the exit code of a plan

In a script or a CI, you do not read the plan output, you test its exit code.
`-detailed-exitcode` gives three of them. The configuration has just been
applied:

```bash
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text
code : 0
```

0: nothing to do. Change the content of the file in the code:

```bash
sed -i 's/premiere ligne/deuxieme ligne/' main.tf
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text
code : 2
```

2: changes are waiting for an `apply`. Add a resource with a typo in an
argument name:

```bash
cat >> main.tf <<'EOF'

resource "local_file" "casse" {
  filename = "x"
  contenu  = "y"
}
EOF
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text

Error: Unsupported argument

  on main.tf line 17, in resource "local_file" "casse":
  17:   contenu  = "y"

An argument named "contenu" is not expected here. Did you mean "content"?
code : 1
```

1: the plan failed. The error shows despite the `> /dev/null`, because
Terraform writes it to standard error. A script that only tests "0 or anything
else" would mistake a broken configuration for pending changes. You have to
tell 1 and 2 apart.

## 🪝 Exercise 3: a provisioner that fails

A `local-exec` provisioner runs a command on your machine after creation. Write
one that requires a `feu-vert.txt` file, which is missing for now:

```bash
mkdir -p ~/essai-provisioner && cd ~/essai-provisioner
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "v1"

  provisioner "local-exec" {
    command = "test -f feu-vert.txt"
  }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve 2>&1 | grep -E "Creating|Provisioning|Executing|Error"
```

```text
Terraform has been successfully initialized!
terraform_data.livraison: Creating...
terraform_data.livraison: Provisioning with 'local-exec'...
terraform_data.livraison (local-exec): Executing: ["/bin/sh" "-c" "test -f feu-vert.txt"]
Error: local-exec provisioner error
Error running command 'test -f feu-vert.txt': exit status 1. Output: 
```

`2>&1` sends standard error into the pipe, so that `grep` also filters the
error message. The `apply` fails. Yet look at the state:

```bash
terraform state list
terraform show -json | jq -c '.values.root_module.resources[] | {adresse: .address, tainted: .tainted}'
```

```text
terraform_data.livraison
{"adresse":"terraform_data.livraison","tainted":true}
```

The resource was created, then the provisioner failed. Terraform keeps it in
the state, marked `tainted`: it does not know what state the command left it
in. Create the expected file, and look at the plan:

```bash
touch feu-vert.txt
terraform plan | grep -E "^  # |^Plan:"
terraform apply -auto-approve | grep -E "Destroying|Creating|Provisioning|Apply complete"
terraform plan | grep -E "^Plan:|No changes"
```

```text
  # terraform_data.livraison is tainted, so must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
terraform_data.livraison: Destroying... [id=b429b9cf-ed83-7a8e-1d0b-adaf0ab22ddb]
terraform_data.livraison: Creating...
terraform_data.livraison: Provisioning with 'local-exec'...
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
No changes. Your infrastructure matches the configuration.
```

The code did not change, and yet the plan replaces the resource. A `tainted`
resource is always destroyed and created again, provisioner included. This is
one of the reasons why the documentation keeps provisioners for cases no
resource covers. Your ID will differ.

## 🔄 Exercise 4: create the replacement before destroying the old one

When a resource must be replaced, Terraform first destroys the old one, then
creates the new one. In between, the object no longer exists. The `lifecycle`
block sets how a resource behaves, and `create_before_destroy` reverses that
order. Write two resources replaced by the same change, only one with the rule:

```bash
mkdir -p ~/essai-ordre && cd ~/essai-ordre
cat > main.tf <<'EOF'
variable "edition" {
  type    = number
  default = 1
}

resource "terraform_data" "affiche" {
  triggers_replace = var.edition
}

resource "terraform_data" "badge" {
  triggers_replace = var.edition

  lifecycle {
    create_before_destroy = true
  }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Move to edition 2, save the plan and read each resource's actions in its JSON:

```bash
terraform plan -var edition=2 -out=ordre.tfplan | grep -E "^  # |^Plan:"
terraform show -json ordre.tfplan | jq -c '.resource_changes[] | {adresse: .address, actions: .change.actions}'
```

```text
  # terraform_data.affiche must be replaced
  # terraform_data.badge must be replaced
Plan: 2 to add, 0 to change, 2 to destroy.
{"adresse":"terraform_data.affiche","actions":["delete","create"]}
{"adresse":"terraform_data.badge","actions":["create","delete"]}
```

The text announces two identical replacements. The JSON gives the order:
`["delete","create"]` for the poster, `["create","delete"]` for the badge.
Apply and look at the operations:

```bash
terraform apply ordre.tfplan | grep -E "Creating|Destroying|Apply complete"
```

```text
terraform_data.affiche: Destroying... [id=35d305e8-abe1-45f6-5d83-c9831b25e8ce]
terraform_data.badge: Creating...
terraform_data.badge (deposed object fac53322): Destroying... [id=87b86fe3-86dd-161b-3e8a-09921d6e4d69]
terraform_data.affiche: Creating...
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

Both resources move in parallel, so the lines mix. Follow them one at a time.
The poster is destroyed, then created again. The new badge is created first,
and the old one, marked `deposed`, is only destroyed afterwards. On a real
service, that is what avoids an outage. Your IDs will be different.

## 🧹 Clean up

Everything these exercises created lives in the two scratch directories: the
files, the state and the downloaded providers. Remove them. The last command
counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-ressources ~/essai-provisioner ~/essai-ordre; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-declare-resources
dsoxlab check write-code-declare-resources
```

```text
╭─ Result: write-code-declare-resources ─╮
│  0 / 100 pts                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/7 tests       │
╰────────────────────────────────────────╯
```

0 out of 7: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: declare four resources, link them with
references and with a single justified `depends_on`, and get the intended
operation for each one when a variable changes.

```bash
dsoxlab run write-code-declare-resources
dsoxlab challenge write-code-declare-resources
```
