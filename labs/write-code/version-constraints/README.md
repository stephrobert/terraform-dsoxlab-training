# A refused version, a lock file that holds out, checksums for other platforms

The lesson presents the constraint operators, the two forms of the pessimistic
`~>`, the lock file, the proof through `terraform version -json` and the
`terraform` block that only accepts constants. This course makes you read the
error of a refused Terraform version, watch the lock file stand up to a
tightened constraint, then add to it the checksums of your colleagues'
machines on macOS and Windows.

You work in a scratch directory in your home directory, with the
`hashicorp/null` provider. The challenge is about the `local` and `random`
providers, whose constraints you will write on your own, at the end.

Related lesson: [Terraform version constraints](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/version-constraints-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-version-constraints
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 (4 December for exercise 4)
with Terraform 1.17.2.
Exercise 2 downloads the `hashicorp/null` provider from the public registry:
you need Internet access.

## 🚫 Exercise 1: a refused Terraform version

First note your Terraform version. Yours may differ from the one captured here:

```bash
mkdir -p ~/essai-versions && cd ~/essai-versions
terraform version | head -1
```

```text
Terraform v1.17.2
```

Write a constraint that only accepts the 1.14 series:

```bash
cat > versions.tf <<'EOF'
terraform {
  required_version = "~> 1.14.0"
}
EOF
terraform init -input=false 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Unsupported Terraform Core version

  on versions.tf line 2, in terraform:
   2:   required_version = "~> 1.14.0"

This configuration does not support Terraform version 1.17.2. To proceed,
either choose another supported Terraform version or update this version
constraint. Version constraints are normally set for good reason, so updating
the constraint may lead to other errors or unexpected behavior.
```

`~> 1.14.0` means "1.14.0 or later, but earlier than 1.15.0": only the last
number may go up. Terraform refuses to work before downloading anything, and
the message quotes your version. Remove the last number:

```bash
sed -i "s/~> 1.14.0/~> 1.14/" versions.tf; terraform init -input=false | grep successfully
```

```text
Terraform has been successfully initialized!
```

`~> 1.14` means "1.14 or later, but earlier than 2.0". One number fewer in the
constraint, and every later 1.x version goes through.

## 🔒 Exercise 2: the lock file comes before the constraint

Add the `null` provider with a loose constraint:

```bash
cat > versions.tf <<'EOF'
terraform {
  required_version = "~> 1.14"

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "~> 3.1"
    }
  }
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
grep -A2 "provider \"registry" .terraform.lock.hcl
```

```text
- Installed hashicorp/null v3.3.2 (signed by HashiCorp)
Terraform has been successfully initialized!
provider "registry.terraform.io/hashicorp/null" {
  version     = "3.3.2"
  constraints = "~> 3.1"
```

`init` took the latest version of the 3 series, 3.3.2 on the day of the
capture, and wrote it to `.terraform.lock.hcl`. The next `init` runs will reuse
it, even if a 3.4 comes out in the meantime. Now tighten the constraint to the
3.1 series:

```bash
sed -i "s/version = \"~> 3.1\"/version = \"~> 3.1.0\"/" versions.tf; terraform init -input=false 2>&1 | sed -n "/^Error/,\$p"
```

```text
Error: Failed to query available provider packages

Could not retrieve the list of available versions for provider
hashicorp/null: locked provider registry.terraform.io/hashicorp/null 3.3.2
does not match configured version constraint ~> 3.1.0; must use terraform
init -upgrade to allow selection of new versions

To see which modules are currently depending on hashicorp/null and what
versions are specified, run the following command:
    terraform providers
```

Terraform does not pick another version on its own: the version written in the
lock file no longer meets the constraint, and it stops. You have to ask for it
with `-upgrade`:

```bash
terraform init -input=false -upgrade | grep -E "Installed|successfully"
grep -A2 "provider \"registry" .terraform.lock.hcl
```

```text
- Installed hashicorp/null v3.1.1 (signed by HashiCorp)
Terraform has been successfully initialized!
provider "registry.terraform.io/hashicorp/null" {
  version     = "3.1.1"
  constraints = "~> 3.1.0"
```

Despite its name, `-upgrade` installed an older version: it picks the latest
one that meets the constraint, here 3.1.1. A change of provider version
therefore always goes through a change to the lock file, visible in a code
review.

## 🖥️ Exercise 3: checksums for other platforms

Count the `h1:` checksums in the lock file:

```bash
grep -c "h1:" .terraform.lock.hcl
```

```text
1
```

Only one: the one for the package downloaded for your system. A colleague on
macOS or Windows gets another package, whose `h1:` checksum is not in the file.
Add those platforms:

```bash
terraform providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=windows_amd64 2>&1 | grep "^Success"
grep -c "h1:" .terraform.lock.hcl
grep -c "zh:" .terraform.lock.hcl
```

```text
Success! Terraform has updated the lock file.
3
12
```

Three `h1:` checksums, one per requested platform. The twelve `zh:` lines were
already there after the first `init`: they are the checksums of the archives
published on the registry for this version, all platforms included. The `h1:`
checksum covers the content of the package once unpacked. Run this command
before committing the lock file of a team that works on several systems.

## 📐 Exercise 4: an exact version, then a floor with no ceiling

In a new directory, ask for one precise version of the `null` provider, and a
floor for Terraform:

```bash
mkdir -p ~/essai-plancher && cd ~/essai-plancher
cat > versions.tf <<'EOF'
terraform {
  required_version = ">= 1.15.0"

  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "= 3.1.1"
    }
  }
}
EOF
terraform init -input=false | grep -E "Installing|successfully"
terraform version -json | jq -r '.provider_selections'
```

```text
- Installing hashicorp/null v3.1.1...
Terraform has been successfully initialized!
{
  "registry.terraform.io/hashicorp/null": "3.1.1"
}
```

`= 3.1.1` accepts that version only. `>= 1.15.0` accepts Terraform 1.17.2, and
any future version. Now replace the equality with a floor, then run `init`
again:

```bash
sed -i 's/version = "= 3.1.1"/version = ">= 3.1.0"/' versions.tf
terraform init -input=false | grep -E "Installing|Using|successfully"
```

```text
- Using previously-installed hashicorp/null v3.1.1
Terraform has been successfully initialized!
```

Nothing moves: 3.1.1 meets the floor, and the lock file keeps it. Ask for the
newest version the constraint allows:

```bash
terraform init -upgrade -input=false | grep -E "Installing|successfully"
grep -E "version|constraints" .terraform.lock.hcl
```

```text
- Installing hashicorp/null v3.3.2...
Terraform has been successfully initialized!
  version     = "3.3.2"
  constraints = ">= 3.1.0"
```

A floor alone has no ceiling. The day a 4.0 comes out, with breaking changes,
the next `init -upgrade` takes it. That is fine for `required_version`, which
protects against a version that is too old. For a provider, you also bound the
top of the series.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-versions ~/essai-plancher; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-version-constraints
dsoxlab check write-code-version-constraints
```

```text
╭─ Result: write-code-version-constraints ─╮
│  0 / 100 pts                             │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests         │
╰──────────────────────────────────────────╯
```

0 out of 4: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: write the Terraform version constraint and
those of two providers, with a different operator for each, and prove it in the
lock file.

```bash
dsoxlab run write-code-version-constraints
dsoxlab challenge write-code-version-constraints
```
