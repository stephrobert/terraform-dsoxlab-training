# What Terraform loads from a directory

The lesson suggests a file layout (`terraform.tf`, `main.tf`, `variables.tf`...)
and a `.gitignore`. This course makes you check the rules behind them. You will
see which files Terraform actually reads and what it refuses as a duplicate, how
it reacts to a variable with no value and to two `*.auto.tfvars` files that
contradict each other, and what the lesson's `.gitignore` really keeps out.

You work in a scratch directory in your home directory, with `terraform_data`
resources and a `saison` variable. The challenge is about another
configuration, to split, and other variables, which you will handle on your own
at the end.

Related lesson: [Terraform project structure](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/structure-projet-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-terraform-project-structure
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The last exercise uses git:

```bash
git --version
```

```text
git version 2.43.0
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2, the
`hashicorp/random` provider 3.9.1 and git 2.43.0.

## 📂 Exercise 1: the files Terraform reads, and the ones it ignores

Create a `main.tf`, a backup copy `main.tf.bak`, and an old file stored in a
`brouillons/` subdirectory:

```bash
mkdir -p ~/essai-structure/brouillons && cd ~/essai-structure
cat > main.tf <<'EOF'
resource "terraform_data" "accueil" {
  input = "bienvenue"
}
EOF
cat > brouillons/ancien.tf <<'EOF'
resource "terraform_data" "oublie" {
  input = "jamais lu"
}
EOF
cp main.tf main.tf.bak
terraform init -input=false | grep successfully
terraform plan | grep -E "^  # |^Plan:"
```

```text
Terraform has been successfully initialized!
  # terraform_data.accueil will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

A single resource. Terraform reads every `.tf` file in the current directory,
and nothing else: not `main.tf.bak`, whose extension is not `.tf`, and not
`brouillons/`, which is another directory. The split into files does not matter
to it: it assembles everything it reads. Now copy `main.tf` under another name:

```bash
cp main.tf copie.tf
terraform plan
```

```text

Error: Duplicate resource "terraform_data" configuration

  on main.tf line 1:
   1: resource "terraform_data" "accueil" {

A terraform_data resource named "accueil" was already declared at
copie.tf:1,1-36. Resource names must be unique per type in each module.
```

Both files are read, and the same name is declared twice. A name is declared
only once per directory, whatever the file. Delete the copy:

```bash
rm copie.tf
```

## 🗂️ Exercise 2: a variable with no value, then two conflicting values

Declare a `saison` variable with no default value:

```bash
cat > variables.tf <<'EOF'
variable "saison" {
  type = string
}

output "saison" {
  value = var.saison
}
EOF
terraform plan -input=false
```

```text

Error: No value for required variable

  on variables.tf line 1:
   1: variable "saison" {

The root module input variable "saison" is not set, and has no default value.
Use a -var or -var-file command line argument to provide a value for this
variable.
```

With no `default` and no value provided, the plan stops. In an interactive
session, Terraform would have asked you for it. `-input=false`, as in a CI,
prevents that. Provide the value in two `*.auto.tfvars` files, loaded
automatically, that do not say the same thing:

```bash
echo 'saison = "printemps"' > a.auto.tfvars
echo 'saison = "automne"' > b.auto.tfvars
terraform apply -auto-approve | grep -E "Apply complete|^saison"
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
saison = "automne"
```

No error: both files are loaded one after the other, in alphabetical order of
their names, and the last one wins. Rename `b.auto.tfvars` so that it comes
first:

```bash
mv b.auto.tfvars 0.auto.tfvars
terraform apply -auto-approve | grep -E "Apply complete|^saison"
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
saison = "printemps"
```

Same content, another name, another result. Terraform does not report the
conflict: a variable set in several `*.auto.tfvars` files is a silent trap.

## 🙈 Exercise 3: check what the .gitignore keeps out

Add a provider to get a lock file, then the `.gitignore` recommended by the
lesson:

```bash
cat > versions.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}
EOF
cat > .gitignore <<'EOF'
# Terraform
.terraform/
terraform.tfstate
terraform.tfstate.backup
*.tfvars
EOF
terraform init -input=false | grep -E "Installed|successfully"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Initialise a git repository, and ask what it would offer to commit, then what it
ignores:

```bash
git init -q && git status --short --untracked-files=all
git status --short --ignored | grep "^!!"
```

```text
?? .gitignore
?? .terraform.lock.hcl
?? brouillons/ancien.tf
?? main.tf
?? main.tf.bak
?? variables.tf
?? versions.tf
!! .terraform/
!! 0.auto.tfvars
!! a.auto.tfvars
!! terraform.tfstate
!! terraform.tfstate.backup
```

`??` marks what git would track, `!!` what it ignores. The `.terraform/` cache,
the state and its backup are kept out, as are the two `*.auto.tfvars` files: the
`*.tfvars` pattern covers them. The `.terraform.lock.hcl` lock file will be
committed, as it should. But `main.tf.bak` and `brouillons/` would be committed
too: a `.gitignore` only keeps out what it names. Always read `git status`
before a first commit.

## 🧹 Clean up

Destroy what Terraform created, then remove the scratch directory, git
repository included. The last command counts the scratch directories left:

```bash
terraform destroy -auto-approve | tail -1
cd ~
rm -rf ~/essai-structure; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 1 destroyed.
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-terraform-project-structure
dsoxlab check getting-started-terraform-project-structure
```

```text
╭─ Result: getting-started-terraform-project-structure ─╮
│  0 / 100 pts                                          │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests                      │
╰───────────────────────────────────────────────────────╯
```

0 out of 9: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: split a single file into six files without
changing what it produces, then set its variables through several channels, and
predict which one wins.

```bash
dsoxlab run getting-started-terraform-project-structure
dsoxlab challenge getting-started-terraform-project-structure
```
