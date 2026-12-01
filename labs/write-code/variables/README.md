# What Terraform does with the value you pass to a variable

The lesson presents the `variable` block, its types, validation, `nullable`,
`sensitive` and the precedence order of value sources. This course makes you
see three behaviours at the point where values come in: the conversion of a
command-line value according to the declared type, the syntax an environment
variable needs for a list, and the `deprecated` warning that alerts the caller
of a module.

You work in scratch directories in your home directory, with the variables
`brut`, `taille`, `zones` and `capacite`, without any provider. The challenge is
about other variables and other rules, which you will handle on your own at the
end.

Related lesson: [Variables in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/variables-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-variables
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2.
`deprecated`, used in exercise 3, needs Terraform 1.15 or later.

## 🔢 Exercise 1: the type decides what the value becomes

Declare a variable without a type, `brut`, and a `taille` variable of type
`number`. The outputs pass their values to `jsonencode`, which shows whether
Terraform holds a string or a number:

```bash
mkdir -p ~/essai-variables && cd ~/essai-variables
cat > main.tf <<'EOF'
variable "brut" {}

variable "taille" {
  type    = number
  default = 1
}

output "brut" {
  value = jsonencode(var.brut)
}

output "taille" {
  value = jsonencode(var.taille)
}

output "double" {
  value = var.taille * 2
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve -var brut=8 -var taille=8 | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

brut = "\"8\""
double = 16
taille = "8"
```

A value passed with `-var` always arrives as a string. `taille` is declared
`number`: Terraform converts `"8"` to `8`, and `jsonencode` returns `8` without
quotes. `brut` has no type, so it is `any` and keeps the string: `jsonencode`
returns `"8"` with its quotes. Now pass a value that cannot be converted:

```bash
terraform plan -var brut=8 -var taille=huit
```

```text

Planning failed. Terraform encountered an error while generating this plan.


Error: Invalid value for input variable

  on main.tf line 3:
   3: variable "taille" {

Unsuitable value for var.taille set using -var="taille=...": a number is
required.
```

The refusal happens at the entry point, on the line of the declaration. An
`any` variable would have accepted `huit`, and the error would have shown up
further on, at the first calculation that uses it.

## 📋 Exercise 2: a variable without a default, and a list in an environment variable

Declare a `zones` list without a `default`:

```bash
mkdir -p ~/essai-requise && cd ~/essai-requise
cat > main.tf <<'EOF'
variable "zones" {
  type = list(string)
}

output "nombre" {
  value = length(var.zones)
}
EOF
terraform init -input=false | grep successfully
terraform plan -input=false
```

```text
Terraform has been successfully initialized!

Error: No value for required variable

  on main.tf line 1:
   1: variable "zones" {

The root module input variable "zones" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

Without a `default`, the variable is required. In an interactive session,
Terraform would prompt you for the value. With `-input=false`, as in a CI, it
refuses. Provide it through the `TF_VAR_zones` environment variable, first as a
plain word:

```bash
TF_VAR_zones=nord terraform plan -input=false
```

```text

Error: Variables not allowed

  on <value for var.zones> line 1:
  (source code not available)

Variables may not be used here.

Error: No value for required variable

  on main.tf line 1:
   1: variable "zones" {

The root module input variable "zones" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

For a complex type, Terraform reads the value as an HCL expression. Unquoted,
`nord` stands for a reference there, hence "Variables not allowed". Write the
list in HCL syntax, wrapped in single quotes for the shell:

```bash
TF_VAR_zones='["nord", "sud"]' terraform apply -auto-approve -input=false | tail -1
```

```text
nombre = 2
```

The same rule applies to `-var` and to a map: `-var 'tags={equipe="ops"}'`.

## 🚧 Exercise 3: retire a variable without breaking its callers

A `stockage` module replaces its `capacite` variable with `taille_go`. To avoid
breaking callers overnight, it keeps `capacite` and marks it `deprecated`. The
root still uses it:

```bash
mkdir -p ~/essai-deprecie/modules/stockage && cd ~/essai-deprecie
cat > modules/stockage/main.tf <<'EOF'
variable "taille_go" {
  type    = number
  default = 10
}

variable "capacite" {
  type       = number
  default    = null
  deprecated = "Utilisez taille_go. capacite sera retirée à la prochaine version majeure."
}

output "taille" {
  value = coalesce(var.capacite, var.taille_go)
}
EOF
cat > main.tf <<'EOF'
module "stockage" {
  source   = "./modules/stockage"
  capacite = 20
}

output "taille" {
  value = module.stockage.taille
}
EOF
terraform init -input=false | grep -E "stockage in|successfully"
terraform validate
```

```text
- stockage in modules/stockage
Terraform has been successfully initialized!

Warning: Deprecated variable got a value

  on main.tf line 3, in module "stockage":
   3:   capacite = 20

Utilisez taille_go. capacite sera retirée à la prochaine version majeure.
Success! The configuration is valid, but there were some validation warnings
as shown above.
```

The configuration stays valid. The warning points to the caller's line and
shows the message written by the module author. Switch to the new variable:

```bash
sed -i 's/capacite = 20/taille_go = 20/' main.tf
terraform validate
terraform apply -auto-approve | tail -1
```

```text
Success! The configuration is valid.

taille = 20
```

No more warning, and the value comes in through `taille_go`. The module's
`coalesce` takes the first non-null value: it serves old and new callers alike
during the transition.

## 🧹 Clean up

Everything these exercises created lives in the three scratch directories.
Remove them. The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-variables ~/essai-requise ~/essai-deprecie; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-variables
dsoxlab check write-code-variables
```

```text
╭── Result: write-code-variables ───╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: type a map of objects with optional
attributes, refuse an out-of-list value before any provider runs, stop a `null`
from replacing a default, and predict which value source wins.

```bash
dsoxlab run write-code-variables
dsoxlab challenge write-code-variables
```
