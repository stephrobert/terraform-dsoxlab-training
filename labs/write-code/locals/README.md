# Work out a local, and what a local refuses

The lesson presents locals, how blocks merge, the ternary trap, the local that
is unknown at plan time and the sensitivity that propagates. This course makes
you practise three gestures around them: test an expression in
`terraform console` before writing it, see what a local does not accept (a
value passed on the command line, a duplicate name), and read the error a cycle
between two locals returns.

You work in a scratch directory in your home directory, with a `ville`
variable and the locals `site`, `nom_complet` and `suffixe`, without any
provider. The challenge is about other locals, which you will write on your own
at the end.

Related lesson: [Locals in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/locals-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-locals
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 (4 December for exercise 4)
with Terraform 1.17.2.

## 🧪 Exercise 1: test a local in the console

Declare a `ville` variable and a local that cleans it up:

```bash
mkdir -p ~/essai-locals && cd ~/essai-locals
cat > main.tf <<'EOF'
variable "ville" {
  type    = string
  default = "  saint-malo  "
}

locals {
  site = upper(trimspace(var.ville))
}
EOF
terraform init -input=false | grep successfully
echo "local.site" | terraform console
```

```text
Terraform has been successfully initialized!
"SAINT-MALO"
```

`terraform console` loads the configuration of the directory and evaluates an
expression, without a plan or an apply. Locals and variables are available in
it. Try other expressions on this local:

```bash
echo 'length(local.site)' | terraform console
echo 'substr(local.site, 0, 5)' | terraform console
```

```text
10
"SAINT"
```

The console also accepts `-var`, to see what the local becomes with another
input value:

```bash
echo 'local.site' | terraform console -var 'ville= brest '
```

```text
"BREST"
```

This is the fastest way to work out an expression: try it in the console, then
copy it into the `locals` block.

## 🚫 Exercise 2: what a local refuses

A local is computed in the code. Try to give it a value on the command line:

```bash
terraform plan -var 'site=autre'
```

```text

Error: Value for undeclared variable

A variable named "site" was assigned on the command line, but the root module
does not declare a variable of that name. To use this value, add a "variable"
block to the configuration.
```

`-var` only knows variables. A value the user must be able to change is a
variable, not a local. Now add a second `locals` block that defines `site`
again:

```bash
cat >> main.tf <<'EOF'

locals {
  site = "doublon"
}
EOF
terraform validate
```

```text

Error: Duplicate local value definition

  on main.tf line 11, in locals:
  11:   site = "doublon"

A local value named "site" was already defined at main.tf:7,3-37. Local value
names must be unique within a module.
```

`locals` blocks merge, but a name is defined only once per module. The message
gives both locations. Go back to the version without the duplicate:

```bash
cat > main.tf <<'EOF'
variable "ville" {
  type    = string
  default = "  saint-malo  "
}

locals {
  site = upper(trimspace(var.ville))
}
EOF
terraform validate
```

```text
Success! The configuration is valid.
```

## 🔁 Exercise 3: a cycle between two locals

Add two locals that depend on each other. `nom_complet` uses `suffixe`, and
`suffixe` is computed from the length of `nom_complet`:

```bash
cat >> main.tf <<'EOF'

locals {
  nom_complet = "${local.site}-${local.suffixe}"
  suffixe     = length(local.nom_complet) > 10 ? "long" : "court"
}
EOF
terraform validate
```

```text

Error: Cycle:
  local.suffixe (expand)
  local.nom_complet (expand)
```

Terraform computes locals in the order of their references. Here, each one
waits for the other, and the message lists the members of the cycle. To break
it, `suffixe` must be computed from a value that does not depend on it, for
example `site`:

```bash
sed -i 's/length(local.nom_complet)/length(local.site)/' main.tf
terraform validate
echo "local.nom_complet" | terraform console
```

```text
Success! The configuration is valid.

"SAINT-MALO-court"
```

`site` is 10 characters long, which is not more than 10: the suffix is
`court`.

## 🔢 Exercise 4: generate a numbered list

A local can build a whole list from a number. In a new directory, declare a
number of rows and a local that labels each locker:

```bash
mkdir -p ~/essai-casiers && cd ~/essai-casiers
cat > main.tf <<'EOF'
variable "rangees" {
  type    = number
  default = 3
}

locals {
  etiquettes = [for i in range(1, var.rangees + 1) : format("casier-%03d", i)]
}
EOF
terraform init -input=false | grep successfully
```

```text
Terraform has been successfully initialized!
```

First look at both building blocks on their own. `range(1, 4)` gives the
numbers from 1 to 3: the end bound is excluded, hence the `+ 1`. In `format`,
`%03d` writes a number on at least three digits, padded with zeros:

```bash
echo 'range(1, 4)' | terraform console
echo 'format("%03d", 7)' | terraform console
echo 'format("%03d", 1234)' | terraform console
```

```text
tolist([
  1,
  2,
  3,
])
"007"
"1234"
```

Three digits is a minimum, not a maximum: 1234 keeps its four digits. The
`[for i in ... : ...]` expression applies `format` to each number and returns a
list:

```bash
echo 'local.etiquettes' | terraform console
```

```text
[
  "casier-001",
  "casier-002",
  "casier-003",
]
```

Change the number of rows: the list follows, without touching the code.

```bash
echo 'length(local.etiquettes)' | terraform console -var 'rangees=12'
echo 'local.etiquettes[11]' | terraform console -var 'rangees=12'
```

```text
12
"casier-012"
```

With braces, the same expression returns a map instead of a list. After the
colon, what comes before `=>` gives the key, and what follows it gives the
value:

```bash
echo '{ for e in local.etiquettes : e => upper(e) }' | terraform console
```

```text
{
  "casier-001" = "CASIER-001"
  "casier-002" = "CASIER-002"
  "casier-003" = "CASIER-003"
}
```

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-locals ~/essai-casiers; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-locals
dsoxlab check write-code-locals
```

```text
╭──── Result: write-code-locals ────╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests  │
╰───────────────────────────────────╯
```

0 out of 9: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: write locals spread over three blocks, which
normalise a name, number some nodes, keep a well-typed number in a ternary, and
derive a file name from a resource.

```bash
dsoxlab run write-code-locals
dsoxlab challenge write-code-locals
```
