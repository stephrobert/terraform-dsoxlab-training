# A map of objects, two for_each refusals, a resource as a collection

The lesson presents `for_each`, `each.key` and `each.value`, its four
constraints, addressing by key, the splat that no longer works and the
migration from `count`. This course makes you iterate over a map of objects,
trigger the two refusals most tutorials skip (a set of numbers and a sensitive
value), and hand a `for_each` resource to another one as its collection.

You work in a scratch directory in your home directory, with environments,
ports and badges materialised as files. The challenge is about a list of
services already in production, which you will migrate on your own, at the
end.

Related lesson: [for_each in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/for-each-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-for-each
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
`hashicorp/local` 2.9.1 and `hashicorp/random` 3.9.1 providers, and jq 1.7.

## 🗺️ Exercise 1: iterate over a map of objects

Each environment has its number of replicas and its debug mode. A map of
objects carries both, and `each.value` gives access to each attribute:

```bash
mkdir -p ~/essai-environnements && cd ~/essai-environnements
cat > main.tf <<'EOF'
variable "environnements" {
  type = map(object({
    replicas = number
    debug    = bool
  }))
  default = {
    dev     = { replicas = 1, debug = true }
    recette = { replicas = 2, debug = true }
    prod    = { replicas = 4, debug = false }
  }
}

resource "local_file" "config" {
  for_each = var.environnements
  filename = "${path.module}/conf/${each.key}.env"
  content  = "REPLICAS=${each.value.replicas}\nDEBUG=${each.value.debug}\n"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list
cat conf/prod.env
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
local_file.config["dev"]
local_file.config["prod"]
local_file.config["recette"]
REPLICAS=4
DEBUG=false
```

`each.key` gives the environment name, `each.value.replicas` and
`each.value.debug` its settings. Move `recette` (the staging environment) to 3
replicas, without touching the others:

```bash
terraform plan -input=false -var 'environnements={dev={replicas=1,debug=true},recette={replicas=3,debug=true},prod={replicas=4,debug=false}}' | grep -E "^  #|^Plan"
```

```text
  # local_file.config["recette"] must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
```

Only the `recette` instance changes. It is replaced rather than updated because
the `local` provider recreates a file whose content changes. `dev` and `prod`
do not move: each instance is tied to its key.

## 🚫 Exercise 2: a set of numbers, a sensitive value

`for_each` accepts a map or a set of **strings**. Try a set of ports:

```bash
cat > ports.tf <<'EOF'
resource "local_file" "port" {
  for_each = toset([8080, 8443])
  filename = "${path.module}/ports/${each.key}.txt"
  content  = "ouvert\n"
}
EOF
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Error: Invalid for_each set argument

  on ports.tf line 2, in resource "local_file" "port":
   2:   for_each = toset([8080, 8443])

The given "for_each" argument value is unsuitable: "for_each" supports maps
and sets of strings, but you have provided a set containing type number.
```

Convert each port to a string with a `for` expression:

```bash
sed -i 's/toset(\[8080, 8443\])/toset([for p in [8080, 8443] : tostring(p)])/' ports.tf
grep for_each ports.tf
terraform plan -input=false 2>&1 | grep -E "^(Error|Plan)"
```

```text
  for_each = toset([for p in [8080, 8443] : tostring(p)])
Plan: 2 to add, 0 to change, 0 to destroy.
```

Second refusal: a variable marked `sensitive`. Declare a sensitive list of
teams (`equipes`) and iterate over it:

```bash
cat > equipes.tf <<'EOF'
variable "equipes" {
  type      = set(string)
  default   = ["ops", "dev"]
  sensitive = true
}

resource "local_file" "equipe" {
  for_each = var.equipes
  filename = "${path.module}/equipes/${each.key}.txt"
  content  = "membre\n"
}
EOF
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Error: Invalid for_each argument

  on equipes.tf line 8, in resource "local_file" "equipe":
   8:   for_each = var.equipes
    ├────────────────
    │ var.equipes has a sensitive value

Sensitive values, or values derived from sensitive values, cannot be used as
for_each arguments. If used, the sensitive value could be exposed as a
resource instance key.
```

`for_each` keys show up in the addresses, hence in every plan: a sensitive
value would be exposed there. Marking a variable `sensitive` just in case can
therefore break a configuration that used to work. Remove this file:

```bash
rm equipes.tf
```

## 🔗 Exercise 3: a resource as a collection

Create a random name per environment, then a badge per name. The second
resource takes the first one directly as its collection:

```bash
cat > identites.tf <<'EOF'
resource "random_pet" "nom" {
  for_each = var.environnements
  length   = 2
}

resource "local_file" "badge" {
  for_each = random_pet.nom
  filename = "${path.module}/badges/${each.key}.txt"
  content  = "${each.key}=${each.value.id}\n"
}

output "noms" {
  value = values(random_pet.nom)[*].id
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list | grep -E "badge|random"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 8 added, 0 changed, 0 destroyed.
local_file.badge["dev"]
local_file.badge["prod"]
local_file.badge["recette"]
random_pet.nom["dev"]
random_pet.nom["prod"]
random_pet.nom["recette"]
```

The 8 resources are the 3 names, the 3 badges and the 2 ports from exercise 2.
The badges reuse the keys of the names. In `badge`, `each.value` is the whole
`random_pet` instance, hence `each.value.id`. Both resources share their keys
without repeating them, and an environment added to the variable creates its
name and its badge together. Read a badge and count the names:

```bash
cat badges/prod.txt
terraform output -json noms | jq length
```

```text
prod=desired-snail
3
```

The name is drawn at random: yours will be different. The output goes through
`values()`, which turns the map of instances into a list. On that list, the
splat `[*].id` is valid again.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-environnements; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-for-each
dsoxlab check write-code-for-each
```

```text
╭─── Result: write-code-for-each ───╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests  │
╰───────────────────────────────────╯
```

0 out of 9: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: add a service in the middle of a list already
in production, without destroying or recreating the ones that are running.

```bash
dsoxlab run write-code-for-each
dsoxlab challenge write-code-for-each
```
