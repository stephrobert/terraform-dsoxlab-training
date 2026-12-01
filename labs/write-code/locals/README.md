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
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2.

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

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-locals; ls -d ~/essai-* 2>/dev/null | wc -l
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
