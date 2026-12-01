# What fmt fixes, rename without destroying, read validate as JSON

The lesson presents the official style guide: naming files and resources,
argument order, comments, typing variables and outputs, `.gitignore`, and the
`fmt` and `validate` tooling. This course makes you see what `terraform fmt`
fixes and what it leaves alone, rename a resource that already exists without
destroying it, and read the verdict of `terraform validate` the way a CI would.

You work in a scratch directory in your home directory, with the server of a
web storefront (`vitrine`). The challenge is about an application
configuration that you will make compliant on your own, at the end.

Related lesson: [The Terraform style guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/style-guide-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-style-guide
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2 and jq 1.7.

## 📐 Exercise 1: what fmt fixes, and what it leaves

Write a badly indented file, with a `//` comment and a resource name in
camelCase:

```bash
mkdir -p ~/essai-style && cd ~/essai-style
cat > main.tf <<'EOF'
// serveur de la vitrine
resource "terraform_data" "ServeurWeb" {
    input = {
        port = 8080
        nom = "vitrine"
    }
}
EOF
terraform fmt -check; echo "code=$?"
```

```text
main.tf
code=3
```

`-check` changes nothing. It lists the files to reformat and exits with code 3,
which fails a CI step. `-diff` shows the changes, then applies them:

```bash
terraform fmt -diff
```

```text
main.tf
--- old/main.tf
+++ new/main.tf
@@ -1,7 +1,7 @@
 // serveur de la vitrine
 resource "terraform_data" "ServeurWeb" {
-    input = {
-        port = 8080
-        nom = "vitrine"
-    }
+  input = {
+    port = 8080
+    nom  = "vitrine"
+  }
 }
```

Indentation goes to two spaces and the `=` signs line up. Run the check again
and read the file:

```bash
terraform fmt -check; echo "code=$?"
cat main.tf
```

```text
code=0
// serveur de la vitrine
resource "terraform_data" "ServeurWeb" {
  input = {
    port = 8080
    nom  = "vitrine"
  }
}
```

The check passes, but the `//` comment and the `ServeurWeb` name are still
there. `fmt` only touches spaces and alignment. Naming and comment style are
up to you.

## 🔀 Exercise 2: rename a resource without destroying it

Create the server, then fix its name to snake_case and switch the comment to
`#`:

```bash
terraform init -input=false | grep successfully
terraform apply -auto-approve -input=false | grep -E "^Apply"
sed -i "s/\"ServeurWeb\"/\"vitrine\"/; s|^// serveur de la vitrine|# Serveur de la vitrine|" main.tf; head -2 main.tf
terraform plan -input=false | grep -E "^  # |^Plan"
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
# Serveur de la vitrine
resource "terraform_data" "vitrine" {
  # terraform_data.ServeurWeb will be destroyed
  # (because terraform_data.ServeurWeb is not in configuration)
  # terraform_data.vitrine will be created
Plan: 1 to add, 0 to change, 1 to destroy.
```

For Terraform, the name is part of the address. Changing the name means
removing one resource and declaring another: it would destroy the server to
create a new one. A `moved` block tells it this is the same object:

```bash
cat > moved.tf <<'EOF'
moved {
  from = terraform_data.ServeurWeb
  to   = terraform_data.vitrine
}
EOF
terraform plan -input=false | grep -E "^  # |^Plan"
```

```text
  # terraform_data.ServeurWeb has moved to terraform_data.vitrine
Plan: 0 to add, 0 to change, 0 to destroy.
```

No destruction left. Apply, then read the state:

```bash
terraform apply -auto-approve -input=false | grep -E "^Apply"; terraform state list
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
terraform_data.vitrine
```

The state only knows the new address. On a configuration already deployed,
bringing names into line therefore takes one `moved` block per renamed
resource. Keep these blocks until every other copy of the state, at your
colleagues' or in other environments, has been applied.

## 🧪 Exercise 3: read validate like a CI

Add an output that reads an attribute that does not exist:

```bash
cat > sortie.tf <<'EOF'
output "port" {
  value = terraform_data.vitrine.port
}
EOF
terraform validate -json | jq -c '{valid, error_count, ligne: .diagnostics[0].range.start.line, resume: .diagnostics[0].summary}'
terraform validate > /dev/null 2>&1; echo "code=$?"
```

```text
{"valid":false,"error_count":1,"ligne":2,"resume":"Unsupported attribute"}
code=1
```

`-json` gives the verdict, the number of errors and the faulty line (`ligne`)
in a format a script can read. Exit code 1 is enough to stop a CI.
`terraform_data` stores its value in `output`, not in a `port` attribute. Fix
the reference, and add a required variable while you are at it:

```bash
cat > sortie.tf <<'EOF'
variable "region" {
  type = string
}

output "port" {
  value = terraform_data.vitrine.output.port
}
EOF
terraform validate | grep Success
terraform plan -input=false 2>&1 | grep -E "^(Error|Plan)"
```

```text
Success! The configuration is valid.
Error: No value for required variable
```

`validate` accepts a configuration where a required variable has no value, and
the plan refuses it. `validate` checks the code: syntax, declared types,
references. It reads no variable value. A CI therefore runs `validate`, then a
`plan` with the real values.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-style; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-style-guide
dsoxlab check write-code-style-guide
```

```text
╭── Result: write-code-style-guide ──╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/10 tests  │
╰────────────────────────────────────╯
```

0 out of 10: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: bring into line a configuration that works
but that CI would refuse, from formatting to `.gitignore`.

```bash
dsoxlab run write-code-style-guide
dsoxlab challenge write-code-style-guide
```
