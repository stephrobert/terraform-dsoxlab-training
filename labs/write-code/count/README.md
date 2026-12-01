# A count known at plan time, a multiplied module, a count added without destroying anything

The lesson presents `count`, addressing by index, the splat, the index shift
trap, the migration to `for_each` and the conditional `count`. It also mentions
three cases without making you practise them: a `count` that depends on a value
unknown at plan time, a `count` on a module, and adding `count = 1` to a
resource that already exists. This course makes you play them.

You work in a scratch directory in your home directory, with disks, volumes and
a log materialised as files. The challenge is about services, workers and a
report, which you will handle on your own, at the end.

Related lesson: [count in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/count-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-count
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/local` 2.9.1 and `hashicorp/random` 3.9.1 providers.

## 🎲 Exercise 1: a count Terraform cannot predict

The number of disks is drawn at random by a `random_integer` resource:

```bash
mkdir -p ~/essai-compteurs && cd ~/essai-compteurs
cat > tirage.tf <<'EOF'
resource "random_integer" "nb_disques" {
  min = 1
  max = 3
}

resource "local_file" "disque" {
  count    = random_integer.nb_disques.result
  filename = "${path.module}/disques/disque-${count.index}.img"
  content  = "vide\n"
}
EOF
terraform init -input=false | grep successfully
terraform version | grep provider
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Terraform has been successfully initialized!
+ provider registry.terraform.io/hashicorp/local v2.9.1
+ provider registry.terraform.io/hashicorp/random v3.9.1
Error: Invalid count argument

  on tirage.tf line 7, in resource "local_file" "disque":
   7:   count    = random_integer.nb_disques.result

The "count" value depends on resource attributes that cannot be determined
until apply, so Terraform cannot predict how many instances will be created.
To work around this, use the -target argument to first apply only the
resources that the count depends on.
```

The draw only happens at apply time, and the plan must know how many instances
it creates. The message suggests `-target`, which works around the problem by
applying in two steps. The real fix is to base `count` on a value known at plan
time, such as a variable:

```bash
cat > tirage.tf <<'EOF'
variable "nb_disques" {
  type    = number
  default = 2
}

resource "local_file" "disque" {
  count    = var.nb_disques
  filename = "${path.module}/disques/disque-${count.index}.img"
  content  = "vide\n"
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
local_file.disque[0]
local_file.disque[1]
```

## 🧩 Exercise 2: three instances of a module

`count` also goes on a `module` block. Write a small local module that creates
a volume label and exposes its path:

```bash
mkdir -p modules/volume
cat > modules/volume/main.tf <<'EOF'
variable "nom" {
  type = string
}

resource "local_file" "etiquette" {
  filename = "${path.root}/volumes/${var.nom}.txt"
  content  = "volume=${var.nom}\n"
}

output "chemin" {
  value = local_file.etiquette.filename
}
EOF
```

Call it three times with `count`, and expose the three paths with a splat on the
module:

```bash
cat > volumes.tf <<'EOF'
module "volume" {
  source = "./modules/volume"
  count  = 3
  nom    = "vol-${count.index}"
}

output "chemins_volumes" {
  value = module.volume[*].chemin
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve -input=false | sed -n '/^Apply/,$p'
terraform state list | grep module
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.

Outputs:

chemins_volumes = [
  "./volumes/vol-0.txt",
  "./volumes/vol-1.txt",
  "./volumes/vol-2.txt",
]
module.volume[0].local_file.etiquette
module.volume[1].local_file.etiquette
module.volume[2].local_file.etiquette
```

A new module needs an `init`. The index goes on the module, `module.volume[1]`,
and each instance carries its own copy of the module's resources. The splat
`module.volume[*].chemin` reads an output from each instance, just as
`resource[*].attribute` does for a resource.

## ➕ Exercise 3: add count to an existing resource

Create a log without `count`:

```bash
cat > journal.tf <<'EOF'
resource "local_file" "journal" {
  filename = "${path.module}/journal.log"
  content  = "demarrage\n"
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Its address is `local_file.journal`. Add `count = 1` to it, which turns it into
`local_file.journal[0]`:

```bash
sed -i 's|^resource "local_file" "journal" {|resource "local_file" "journal" {\n  count    = 1|' journal.tf
cat journal.tf
terraform plan -input=false | grep -E "has moved|^Plan"
```

```text
resource "local_file" "journal" {
  count    = 1
  filename = "${path.module}/journal.log"
  content  = "demarrage\n"
}
  # local_file.journal has moved to local_file.journal[0]
Plan: 0 to add, 0 to change, 0 to destroy.
```

The address changes, and yet nothing is destroyed: Terraform links `journal` to
`journal[0]` on its own, without a `moved` block. Apply:

```bash
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list | grep journal
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
local_file.journal[0]
```

This automatic move only covers this case, an address without an index moving
to index 0. When a key has to be guessed, as when switching to `for_each`,
Terraform no longer makes the link on its own.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-compteurs; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-count
dsoxlab check write-code-count
```

```text
╭──── Result: write-code-count ─────╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: see the index shift on a list of services,
migrate without destroying anything, and pick for each resource the right way
to create several of them, or none.

```bash
dsoxlab run write-code-count
dsoxlab challenge write-code-count
```
