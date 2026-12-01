# Five sources for one variable, an unknown name, a map passed in a file

The lesson presents the sources of a variable and their order of precedence,
the case of an undeclared variable, complex types, required variables and the
file passed with `-var-file`. This course makes you check that order source by
source, see what happens to an unknown name passed with `-var` and to the same
name passed through the environment, then provide a required variable and a
map through a file Terraform does not load on its own.

You work in a scratch directory in your home directory, with a `taille` (size)
variable, an environment and ports. The challenge is about a region, a bucket
and a number of replicas, whose values you will fix on your own, at the end.

Related lesson: [tfvars files in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fichiers-tfvars/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-tfvars-files
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2.

## 🪜 Exercise 1: the order of sources, one by one

Declare a variable with a default value. `terraform console` shows the value
Terraform keeps, reading the same sources as a `plan`:

```bash
mkdir -p ~/essai-valeurs && cd ~/essai-valeurs
cat > main.tf <<'EOF'
variable "taille" {
  type    = string
  default = "S"
}
EOF
terraform init -input=false | grep successfully
echo 'var.taille' | terraform console
echo 'var.taille' | TF_VAR_taille=M terraform console
```

```text
Terraform has been successfully initialized!
"S"
"M"
```

With no other source, it is the `default`. A `TF_VAR_taille` environment
variable goes first. Add a `terraform.tfvars`, keeping the environment
variable:

```bash
echo "taille = \"L\"" > terraform.tfvars; echo "var.taille" | TF_VAR_taille=M terraform console
```

```text
"L"
```

The `terraform.tfvars` file wins over the environment. Add two
`*.auto.tfvars` files, which Terraform also loads without being told:

```bash
echo "taille = \"XL\"" > b.auto.tfvars; echo "taille = \"XS\"" > a.auto.tfvars; echo "var.taille" | terraform console
```

```text
"XL"
```

The `*.auto.tfvars` files go before `terraform.tfvars`. Among them, Terraform
reads them in alphabetical order and keeps the last value read:
`b.auto.tfvars` is read after `a.auto.tfvars`, so `XL` wins, even though
`a.auto.tfvars` was created last. The command line is left:

```bash
echo 'var.taille' | terraform console -var taille=XXL
rm terraform.tfvars a.auto.tfvars b.auto.tfvars; ls
```

```text
"XXL"
main.tf
```

`-var` wins over every file. When a value surprises you, walk this order from
the top: command line, `*.auto.tfvars`, `terraform.tfvars` files, environment,
default.

## ⚠️ Exercise 2: an unknown name, two behaviours

Pass a value to a misspelled variable, `tialle` instead of `taille`, on the
command line:

```bash
terraform plan -input=false -var tialle=L 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Value for undeclared variable

A variable named "tialle" was assigned on the command line, but the root
module does not declare a variable of that name. To use this value, add a
"variable" block to the configuration.
```

On the command line, an unknown name stops the plan. Make the same mistake in
an environment variable:

```bash
echo 'var.taille' | TF_VAR_tialle=L terraform console
```

```text
"S"
```

No message. Terraform ignores an environment variable that matches no declared
variable, and `taille` stays at its default. A typo in a CI environment file
therefore goes unnoticed: check the value Terraform keeps, not only the
absence of errors.

## 🗂️ Exercise 3: a required variable and a map in a file

Add an `env` variable with no default value, and a map of ports:

```bash
cat > env.tf <<'EOF'
variable "env" {
  type = string
}

variable "ports" {
  type = map(number)
  default = {
    web = 80
  }
}
EOF
terraform plan -input=false 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: No value for required variable

  on env.tf line 1:
   1: variable "env" {

The root module input variable "env" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

With `-input=false`, as in CI, Terraform asks no question: a variable with no
value stops the plan. Write the production values in a `prod.tfvars` file. Its
name is not one Terraform loads on its own, so pass it with `-var-file`:

```bash
cat > prod.tfvars <<'EOF'
env = "prod"
ports = {
  web   = 443
  admin = 8443
}
EOF
echo 'var.env' | terraform console -var-file=prod.tfvars
echo 'var.ports' | terraform console -var-file=prod.tfvars
```

```text
"prod"
tomap({
  "admin" = 8443
  "web" = 443
})
```

In a file, a map is written over several lines, as in the code. On the command
line, it fits between single quotes:

```bash
echo 'var.ports' | terraform console -var env=dev -var 'ports={web=8080}'
echo 'var.ports' | terraform console -var env=dev -var 'ports={web=8080}' -var-file=prod.tfvars
```

```text
tomap({
  "web" = 8080
})
tomap({
  "admin" = 8443
  "web" = 443
})
```

Two findings. The map passed with `-var` replaces the default one entirely:
the `web = 80` key of the default is not merged, it disappears. And between
`-var` and `-var-file`, the order on the command line decides: the last
argument wins, here `prod.tfvars`.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-valeurs; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-tfvars-files
dsoxlab check write-code-tfvars-files
```

```text
╭─ Result: write-code-tfvars-files ─╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests  │
╰───────────────────────────────────╯
```

0 out of 4: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: find out why a value written in a file is
ignored, and make another source win for a second variable.

```bash
dsoxlab run write-code-tfvars-files
dsoxlab challenge write-code-tfvars-files
```
