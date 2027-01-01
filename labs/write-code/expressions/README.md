# Predict what an expression computes, omit an argument, generate text

The lesson presents expressions: references, types and conversions, `null`,
operators, template directives and named values. This course makes you predict
the result of each one before reading it. You will test conversions, equality
and operator precedence in the console, reference a resource, make an argument
optional with `null`, then generate a text file and read a module's paths.

The examples keep French names, the same as the French course. You work in
scratch directories in your home directory, with a server drawn at random, a
record file, an `[upstream]` configuration and a `sonde` module. The challenge
is about other expressions, which you will write on your own, at the end.

Related lesson: [Expressions in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/expressions-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-expressions
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course.

## 🧮 Exercise 1: conversions, equality and precedence in the console

`terraform console` evaluates an expression and shows its result. It needs no
configuration. Open it in an empty directory:

```bash
mkdir -p ~/essai-console && cd ~/essai-console
terraform console
```

Type the expressions one by one. Before each `Enter`, predict the result:

```text
> "5" + 1
6
> "cinq" + 1
╷
│ Error: Invalid operand
│
│   on <console-input> line 1:
│   (source code not available)
│
│ Unsuitable value for left operand: a number is required.
╵
```

`+` expects numbers. Terraform converts the string `"5"` to a number on its
own, but `"cinq"` cannot be converted. Move on to equality. What does
`5 == "5"` return?

```text
> 5 == "5"
```

<details>
<summary>The answer</summary>

```text
false
```

`==` converts nothing: a number and a string are never equal, even when the
string holds that number. To compare them, convert yourself:

```text
> 5 == tonumber("5")
true
```

</details>

Last rule: operator precedence. Predict these three results, then type them:

```text
> 2 + 3 * 4
> (2 + 3) * 4
> 10 - 4 / 2
```

<details>
<summary>The answers</summary>

```text
> 2 + 3 * 4
14
> (2 + 3) * 4
20
> 10 - 4 / 2
8
```

`*` and `/` come before `+` and `-`. Parentheses force another order.

</details>

The console also gives the type of a result with `type()`, a function that only
exists in the console. Write the expression that checks the type of `"5" + 1`.
Number or string?

<details>
<summary>The expression and the answer</summary>

```text
> type("5" + 1)
number
```

The result of an arithmetic operation is always a number, even when one of the
operands was a string.

</details>

Leave the console with `exit`.

## 🔗 Exercise 2: reference a resource

A managed resource is referenced by its type, its name and the attribute you
want. Declare a server drawn at random and a record file named after it:

```bash
mkdir -p ~/essai-fiche && cd ~/essai-fiche
cat > main.tf <<'EOF'
resource "random_pet" "serveur" {
  length = 2
}

resource "local_file" "fiche" {
  filename = "${path.module}/fiches/${random_pet.serveur.id}.txt"
  content  = "serveur=${random_pet.serveur.id}\n"
}

output "nom_serveur" {
  value = data.random_pet.serveur.id
}
EOF
terraform init -input=false
terraform validate
```

```text
Error: Reference to undeclared resource

  on main.tf line 11, in output "nom_serveur":
  11:   value = data.random_pet.serveur.id

A data resource "random_pet" "serveur" has not been declared in the root
module.
```

The `data.` prefix designates a data source, not a managed resource. Fix the
output's value so it designates the server declared above. The record file
already shows you the form. Validate, then apply:

```bash
terraform validate
terraform apply -auto-approve -input=false
ls fiches
```

<details>
<summary>The value and the output</summary>

The value is `random_pet.serveur.id`. The lines to read:

```text
Success! The configuration is valid.
Outputs:

nom_serveur = "wealthy-leopard"
wealthy-leopard.txt
```

Your name will differ: it is drawn at random. Terraform also accepts the long
form `resource.random_pet.serveur.id`, which gives the same value. The short
form is the one written in practice.

</details>

## 🚫 Exercise 3: omit an argument with null

A variable whose default value is `""` often means "no value". Pass it to the
record file's directory permissions. Create `droits.tf`:

```hcl
variable "droits_dossier" {
  type    = string
  default = ""
}
```

In `main.tf`, add to the `local_file.fiche` block, right under the `content`
line, the line `directory_permission = var.droits_dossier`. Then run the plan:

```bash
terraform plan -input=false
```

```text
Error: Invalid File Permission String Value

  with local_file.fiche,
  on main.tf line 8, in resource "local_file" "fiche":
   8:   directory_permission = var.droits_dossier

bad mode permission: string length should be 3 or 4 digits:
```

An empty string is a value, and not valid permissions. For the argument to be
omitted, as if it were not written, it must be given `null`. A conditional
expression is written `<condition> ? <value if true> : <value if false>`.
Replace the value of `directory_permission` with a condition that gives `null`
when the variable is `""`, and the variable otherwise.

Then add to `droits.tf` an output `droits_appliques`, which reads the record
file's `directory_permission` attribute. Predict its value: what does the
provider set when the argument is omitted? Apply:

```bash
terraform apply -auto-approve -input=false
```

<details>
<summary>The condition, the output and the result</summary>

```hcl
  directory_permission = var.droits_dossier == "" ? null : var.droits_dossier
```

```hcl
output "droits_appliques" {
  value = local_file.fiche.directory_permission
}
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Outputs:

droits_appliques = "0777"
nom_serveur = "wealthy-leopard"
```

`0777` is the provider's default value. The record file did not change: with
`null`, the configuration is the same as without the line.

</details>

Now force permissions. Before running the plan, predict: will the record file
be updated in place, or replaced?

```bash
terraform plan -input=false -var droits_dossier=0750
```

In the output, read the lines that start with `#`, the `directory_permission`
line and the `Plan:` line.

<details>
<summary>The answer</summary>

```text
  # local_file.fiche must be replaced
      ~ directory_permission = "0777" -> "0750" # forces replacement
Plan: 1 to add, 0 to change, 1 to destroy.
```

The `local` provider cannot change the permissions of an existing file: it
recreates it. The plan says so with `forces replacement`.

</details>

You applied nothing with `0750`. The default configuration is therefore still
in place. Check that nothing is left to do:

```bash
terraform plan -input=false -detailed-exitcode
echo $?
```

```text
No changes. Your infrastructure matches the configuration.
0
```

## 📝 Exercise 4: generate a file with directives

A heredoc (`<<EOT` ... `EOT`) writes a text over several lines. Inside it,
`%{ for }` repeats lines and `%{ if }` picks one. Generate a configuration block
from a list of sites:

```bash
mkdir -p ~/essai-gabarit && cd ~/essai-gabarit
cat > main.tf <<'EOF'
variable "sites" {
  type    = list(string)
  default = ["lyon", "nantes", "lille"]
}

variable "maintenance" {
  type    = bool
  default = false
}

output "config" {
  value = <<EOT
[upstream]
%{ for s in var.sites ~}
server ${s}.interne:8080
%{ endfor ~}
%{ if var.maintenance ~}
mode = maintenance
%{ else ~}
mode = normal
%{ endif ~}
EOT
}
EOF
terraform init -input=false
terraform apply -auto-approve
terraform output -raw config
```

```text
[upstream]
server lyon.interne:8080
server nantes.interne:8080
server lille.interne:8080
mode = normal
```

One `server` line per site, and the mode picked by the variable. Which option
must be added to `terraform apply` to get `mode = maintenance`? Try it, then
read `config` again.

<details>
<summary>The option</summary>

`-var maintenance=true`. The last line becomes `mode = maintenance`.

</details>

The `~` before the closing brace removes the line break that follows the
directive. Open `main.tf`, remove the `~` from the `for` line only, and predict
what changes in the text. Apply without any option, then read `config` again.

<details>
<summary>The output</summary>

```text
[upstream]

server lyon.interne:8080

server nantes.interne:8080

server lille.interne:8080
mode = normal
```

Without the `~`, the directive's line break stays in the text on every loop
iteration. Hence an empty line before each `server`. For a file another program
will read, these lines can be enough to make it invalid.

</details>

## 📍 Exercise 5: path.module, path.root and terraform.workspace

Create a `sonde` module that shows both paths as seen from inside, and a root
that shows its own:

```bash
mkdir -p ~/essai-chemins/modules/sonde && cd ~/essai-chemins
cat > modules/sonde/main.tf <<'EOF'
output "chemins" {
  value = {
    module = path.module
    root   = path.root
  }
}
EOF
cat > main.tf <<'EOF'
module "sonde" {
  source = "./modules/sonde"
}

output "racine" {
  value = {
    module    = path.module
    workspace = terraform.workspace
  }
}

output "dans_le_module" {
  value = module.sonde.chemins
}
EOF
terraform init -input=false
```

Before applying, predict both values of `dans_le_module`. Then:

```bash
terraform apply -auto-approve
```

<details>
<summary>The output</summary>

```text
Outputs:

dans_le_module = {
  "module" = "modules/sonde"
  "root" = "."
}
racine = {
  "module" = "."
  "workspace" = "default"
}
```

`path.module` designates the directory of the module where the expression is
written. `path.root` always designates the root. A module that reads a file
shipped with it must therefore use `path.module`, otherwise it looks for the
file in the caller's project.

</details>

`terraform.workspace` gives the current workspace. Create another one, apply
and read the `racine` output again:

```bash
terraform workspace new recette
terraform apply -auto-approve
terraform output racine
terraform workspace list
```

```text
{
  "module" = "."
  "workspace" = "recette"
}
  default
* recette
```

The same configuration now reads `recette`. This is what lets you vary a name
or a size per workspace.

## 🧹 Cleanup

Everything these exercises created is in the four scratch directories,
workspaces included. Delete them, then count the scratch directories left:

```bash
cd ~
rm -rf ~/essai-console ~/essai-fiche ~/essai-gabarit ~/essai-chemins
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
dsoxlab reset write-code-expressions
dsoxlab check write-code-expressions
```

```text
╭─ Result: write-code-expressions ──╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests  │
╰───────────────────────────────────╯
```

0 out of 6: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: make an argument optional without writing an
empty string, reference a resource, predict the result of a comparison between
types, and follow operator precedence.

```bash
dsoxlab run write-code-expressions
dsoxlab challenge write-code-expressions
```
