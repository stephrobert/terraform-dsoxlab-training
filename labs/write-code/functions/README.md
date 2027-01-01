# Predict what a function returns, before the plan tells you

The lesson goes through the function families and how to test them in
`terraform console`. This course makes you predict the result of the ones that
trap people most: splitting and deduplicating a list, reading an out-of-range
position or a missing key, merging maps, rounding. You will then feed a
`for_each`, render a template that holds `$` signs to keep, call a function from
the built-in `terraform` provider, and neutralize a function that changes on
every plan.

The examples keep French names, the same as the French course. You work in
scratch directories in your home directory, with cities, welcome files,
settings and a delivery. The challenge is about other values, which you will
compose on your own, at the end.

Related lesson: [Terraform functions](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fonctions-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-functions
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course.

## ✂️ Exercise 1: split and deduplicate a list

Open the console in an empty directory:

```bash
mkdir -p ~/essai-console && cd ~/essai-console
terraform console
```

`split` cuts a string on a separator. Type:

```text
> split(",", "lyon,nantes,lyon")
tolist([
  "lyon",
  "nantes",
  "lyon",
])
```

The list keeps the duplicate and the order. What does `split` return on an
empty string? Predict the length, then check:

```text
> length(split(",", ""))
```

<details>
<summary>The answer</summary>

```text
1
```

`split(",", "")` returns a list that holds an empty string, not an empty list.
A CSV variable left empty therefore produces one element, empty.

</details>

Two functions remove duplicates: `toset` and `distinct`. Type both on the same
list and compare the result type:

```text
> toset(split(",", "lyon,nantes,lyon"))
toset([
  "lyon",
  "nantes",
])
> distinct(split(",", "lyon,nantes,lyon"))
tolist([
  "lyon",
  "nantes",
])
```

`toset` returns a set, a collection with no order and no duplicates. `distinct`
returns a list, in order of first appearance. Now write the expression that
returns the cities of `"nantes,lyon,nantes"` without duplicates and in
alphabetical order, as a list. The sorting function is called `sort`.

<details>
<summary>The expression and the answer</summary>

```text
> sort(distinct(split(",", "nantes,lyon,nantes")))
tolist([
  "lyon",
  "nantes",
])
```

</details>

## 🎯 Exercise 2: position, missing key, merge and rounding

Stay in the console. A list is read by position with `[i]` or with
`element()`. On a three-element list, predict what these two expressions
return with position 4:

```text
> ["a", "b", "c"][4]
> element(["a", "b", "c"], 4)
```

<details>
<summary>The answers</summary>

```text
> ["a", "b", "c"][4]
╷
│ Error: Invalid index
│
│   on <console-input> line 1:
│   (source code not available)
│
│ The given key does not identify an element in this collection value.
╵
> element(["a", "b", "c"], 4)
"b"
```

`[4]` refuses a position that does not exist. `element()` wraps around: it
takes the remainder of the division, `4 % 3 = 1`, that is the second element.

</details>

Same question for a key missing from a map. `lookup` reads a key:

```text
> lookup({ lyon = 2, nantes = 3 }, "lille")
╷
│ Error: Invalid function argument
│
│   on <console-input> line 1:
│   (source code not available)
│
│ Invalid value for "inputMap" parameter: the given object has no attribute
│ "lille".
╵
```

Without a third argument, a missing key is an error, and an error stops the
plan. Add a third argument so that `lille` gives `1`.

<details>
<summary>The expression</summary>

```text
> lookup({ lyon = 2, nantes = 3 }, "lille", 1)
1
```

The third argument is the fallback value.

</details>

`merge` merges maps. When two maps have the same key, which one wins? Predict
the value of `env`, then swap the two maps:

```text
> merge({ env = "dev", equipe = "web" }, { env = "prod" })
```

<details>
<summary>Both results</summary>

```text
> merge({ env = "dev", equipe = "web" }, { env = "prod" })
{
  "env" = "prod"
  "equipe" = "web"
}
> merge({ env = "prod" }, { env = "dev", equipe = "web" })
{
  "env" = "dev"
  "equipe" = "web"
}
```

The last map wins. For a value to always win, put it last.

</details>

Last point: rounding. How many GiB is 2500 MiB? Type the division, then
predict what `floor` and `ceil` return:

```text
> 2500 / 1024
2.44140625
> floor(2500 / 1024)
> ceil(2500 / 1024)
```

<details>
<summary>The answers</summary>

```text
> floor(2500 / 1024)
2
> ceil(2500 / 1024)
3
```

`floor` rounds down, `ceil` rounds up. To reserve enough memory, use `ceil`.

</details>

Leave the console with `exit`.

## 📄 Exercise 3: a for_each fed by a CSV, and a template

Create one file per city, from a CSV variable that holds a duplicate:

```bash
mkdir -p ~/essai-fiches && cd ~/essai-fiches
cat > main.tf <<'EOF'
variable "villes_csv" {
  type    = string
  default = "nantes,lyon,nantes"
}

resource "local_file" "fiche" {
  for_each = split(",", var.villes_csv)

  filename = "${path.module}/fiche-${each.value}.txt"
  content  = "ville = ${each.value}\n"
}
EOF
terraform init -input=false
terraform plan -input=false
```

```text
Error: Invalid for_each argument

  on main.tf line 7, in resource "local_file" "fiche":
   7:   for_each = split(",", var.villes_csv)
    ├────────────────
    │ var.villes_csv is a string

The given "for_each" argument value is unsuitable: the "for_each" argument
must be a map, or set of strings, and you have provided a value of type list
of string.
```

`for_each` refuses a list: it can hold duplicates, and two instances would get
the same key. Fix the `for_each` value with a function from exercise 1. Apply,
then list the instances:

```bash
terraform apply -auto-approve -input=false
terraform state list
```

<details>
<summary>The value and the output</summary>

The value is `toset(split(",", var.villes_csv))`.

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
local_file.fiche["lyon"]
local_file.fiche["nantes"]
```

Two files, not three, and each one is addressed by its city and not by a
number. Removing a city does not shift the others.

</details>

Each file's content will now come from a template. Create the file
`accueil.tftpl`. Its last two lines are shell, which must reach the file
intact:

```text
Bienvenue a ${ville}
export PROMPT="${PS1}"
echo "connecte depuis $(hostname) en tant que $USER"
```

`templatefile(<path>, <map of variables>)` reads a template and replaces each
`${name}` with the variable of that name. In `main.tf`, replace the value of
`content` with a call to `templatefile`, which reads
`"${path.module}/accueil.tftpl"` and passes `ville` with the value
`each.value`. Run the plan:

```bash
terraform plan -input=false
```

```text
Error: Invalid function argument

  on main.tf line 10, in resource "local_file" "fiche":
  10:   content  = templatefile("${path.module}/accueil.tftpl", { ville = each.value })
    ├────────────────
    │ while calling templatefile(path, vars)

Invalid value for "vars" parameter: vars map does not contain key "PS1",
referenced at ./accueil.tftpl:2,18-21.
```

Terraform reads `${PS1}` as a template variable, and you did not pass it. To
write `${` as is, double the `$`: `$${`. Fix line 2 of the template. Before
applying, predict: what happens to `$(hostname)` and `$USER`, which you did not
touch?

```bash
terraform apply -auto-approve -input=false
cat fiche-lyon.txt
```

<details>
<summary>The fix and the file</summary>

Line 2 becomes `export PROMPT="$${PS1}"`.

```text
Bienvenue a lyon
export PROMPT="${PS1}"
echo "connecte depuis $(hostname) en tant que $USER"
```

Only `${` is a special sequence. `$(hostname)` and `$USER` are not followed by
a brace: they go through as they are.

</details>

Many examples advise doubling every `$`. Try it on line 3: write
`$$(hostname)` and `$$USER`, apply and read the file again.

<details>
<summary>The file</summary>

```text
echo "connecte depuis $$(hostname) en tant que $$USER"
```

The doubled `$` stay doubled in the file, and the script is broken: `$$` is the
process number in shell. Put line 3 back as it was and apply again.

</details>

## 🧩 Exercise 4: a function from the built-in provider

A provider can supply its own functions. They are called
`provider::<local name>::<function>`. Terraform ships a provider named
`terraform`, which can for example write a value as an HCL expression with
`encode_expr`. Try it:

```bash
mkdir -p ~/essai-integre && cd ~/essai-integre
cat > main.tf <<'EOF'
locals {
  reglages = {
    region = "eu-west-3"
    taille = 2
  }
}

output "expression" {
  value = provider::terraform::encode_expr(local.reglages)
}
EOF
terraform init -input=false
terraform plan -input=false
```

```text
Error: Unknown provider function

  on main.tf line 9, in output "expression":
   9:   value = provider::terraform::encode_expr(local.reglages)
    ├────────────────
    │ local.reglages is object with 2 attributes

There is no function named "provider::terraform::encode_expr". Ensure that
provider name "terraform" is declared in this module's required_providers
block, and that this provider offers a function named "encode_expr".
```

Even built in, the provider must be declared under a local name. Create
`versions.tf` with a `terraform` block that declares, in `required_providers`,
the local name `terraform` with the source `terraform.io/builtin/terraform`.
The block has the same shape as for `hashicorp/local`, without a version. Run
the plan again, then apply and read the output:

```bash
terraform plan -input=false
terraform apply -auto-approve -input=false
terraform output -raw expression
```

<details>
<summary>The file and the output</summary>

```hcl
terraform {
  required_providers {
    terraform = {
      source = "terraform.io/builtin/terraform"
    }
  }
}
```

```text
{
  region = "eu-west-3"
  taille = 2
}
```

The plan goes through without a new `init`: this provider is part of the
Terraform binary, there is nothing to download. The same provider also
supplies `encode_tfvars` and `decode_tfvars`, for the `.tfvars` file format.

</details>

## ⏰ Exercise 5: a function that changes on every plan

`timestamp()` returns the current time. Put it in a resource:

```bash
mkdir -p ~/essai-horodatage && cd ~/essai-horodatage
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "deploye le ${timestamp()}"
}
EOF
terraform init -input=false
terraform apply -auto-approve
```

Right after the apply, predict the code `-detailed-exitcode` will return: 0 if
nothing is left to do, 2 otherwise.

```bash
terraform plan -detailed-exitcode
echo $?
```

<details>
<summary>The answer</summary>

The lines to read:

```text
  # terraform_data.livraison will be updated in-place
      ~ input  = "deploye le 2027-01-01T13:20:14Z" -> (known after apply)
Plan: 0 to add, 1 to change, 0 to destroy.
2
```

`timestamp()` has a new value on every run, so the plan is never empty. In CI,
a permanent code 2 hides the real changes. Your date will differ.

</details>

If the value must only be set at creation, tell Terraform to ignore its
changes. Add to the resource a `lifecycle` block that holds
`ignore_changes = [input]`, then run the same plan again and read the code.

<details>
<summary>The block and the output</summary>

```hcl
  lifecycle {
    ignore_changes = [input]
  }
```

```text
No changes. Your infrastructure matches the configuration.
0
```

The date of the first creation stays in the state, and the plan is empty again.

</details>

## 🧹 Cleanup

Everything these exercises created is in the four scratch directories. Delete
them, then count the scratch directories left:

```bash
cd ~
rm -rf ~/essai-console ~/essai-fiches ~/essai-integre ~/essai-horodatage
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge's starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-functions
dsoxlab check write-code-functions
```

```text
╭─── Result: write-code-functions ───╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/12 tests  │
╰────────────────────────────────────╯
```

0 out of 12: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: turn a CSV into files addressed by
environment, read a table with a fallback value, merge tags, round a size,
render a template where some sequences stay literal, and call a function from
the built-in provider.

```bash
dsoxlab run write-code-functions
dsoxlab challenge write-code-functions
```
