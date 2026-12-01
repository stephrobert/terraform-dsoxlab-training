# Drive Terraform without confirmation, like a script

The lesson goes through the CLI commands and their options, with libvirt
examples. This course makes you run the ones a script or a CI uses, on local
objects. You will apply a saved plan and see when it goes stale, force a
replacement with `-replace`, see the `-target` warning, and read the three exit
codes of `plan -detailed-exitcode` from another directory.

You work in a scratch directory in your home directory, with a `random_pet` and
a `terraform_data`. The challenge is about another configuration, with its own
defects, which you will fix on your own at the end.

Related lesson: [The Terraform CLI](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/cli-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-cli-terraform
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/random` provider 3.9.1.

## 🧾 Exercise 1: apply a saved plan, only once

Write a small configuration: a randomly picked name, and a badge built from
that name.

```bash
mkdir -p ~/essai-cli && cd ~/essai-cli
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

resource "random_pet" "equipe" {
  length = 2
}

resource "terraform_data" "badge" {
  input = "badge-${random_pet.equipe.id}"
}

output "badge" {
  value = terraform_data.badge.output
}
EOF
terraform init -input=false | grep successfully
```

```text
Terraform has been successfully initialized!
```

Save the plan to a file with `-out`, then apply that file:

```bash
terraform plan -out=essai.tfplan | tail -2
terraform apply essai.tfplan | grep -E "Apply complete|^badge"
```

```text
To perform exactly these actions, run the following command to apply:
    terraform apply "essai.tfplan"
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
badge = "badge-wired-weasel"
```

`apply` asked for no confirmation: applying a saved plan means you already
approved it. This is the CI pattern. One job produces the plan, a person
reviews it, another job applies exactly that file. Your name will differ, it is
picked at random. Now apply the same file again:

```bash
terraform apply essai.tfplan
```

```text

Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

A saved plan can only be applied once. It was computed on a specific state. As
soon as that state changes, here through the first `apply`, Terraform refuses
it. A plan reviewed in the morning cannot be applied in the evening to an
infrastructure that has changed in the meantime.

## 🔁 Exercise 2: force a replacement, and the -target warning

`-replace` recreates a resource without touching the code. It is useful when an
object is damaged while its configuration is correct. Look at the plan first:

```bash
terraform plan -replace=random_pet.equipe | grep -E "will be replaced|as requested|update in-place|^Plan:"
```

```text
  ~ update in-place
  # random_pet.equipe will be replaced, as requested
Plan: 1 to add, 1 to change, 1 to destroy.
```

`as requested`: this replacement comes from your option, not from a code change.
Note the second action. The badge is updated in place (`1 to change`), because
it is built from the name. Replacing a resource also affects everything that
depends on it. Compare with `-target`, which limits the plan to one resource:

```bash
terraform plan -target=terraform_data.badge -replace=terraform_data.badge | grep -E "Warning|targeting|^Plan:"
```

```text
Plan: 1 to add, 0 to change, 1 to destroy.
Warning: Resource targeting is in effect
```

Terraform warns you: with `-target`, the plan no longer looks at the whole
configuration, and the state can end up inconsistent. Keep it for
troubleshooting. Now apply the name replacement:

```bash
terraform apply -replace=random_pet.equipe -auto-approve | grep -E "Apply complete|^badge"
```

```text
Apply complete! Resources: 1 added, 1 changed, 1 destroyed.
badge = "badge-touching-airedale"
```

A new name was picked, and the badge followed.

## 🚦 Exercise 3: read a plan's exit code

A script does not read a plan's text, it reads its exit code. With
`-detailed-exitcode`, `plan` exits with 0 when there is nothing to do, 2 when
there are changes, and 1 on error. `-chdir` runs Terraform on a directory
without entering it, as a script does. Go to your home directory:

```bash
cd ~
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
sed -i 's/length = 2/length = 3/' essai-cli/main.tf
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
```

```text
code 0
code 2
```

Nothing to do: 0. The name moves to three words, which needs a replacement: 2.
Now cause an error by writing a word instead of a number:

```bash
sed -i 's/length = 3/length = trois/' essai-cli/main.tf
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
```

```text

Error: Invalid reference

  on main.tf line 11, in resource "random_pet" "equipe":
  11:   length = trois

A reference to a resource type must be followed by at least one attribute
access, specifying the resource name.
code 1
```

Code 1. The message shows despite `> /dev/null`, because Terraform writes its
errors to standard error. It also tells you how Terraform read `trois`: a word
without quotes is a reference, here to an unknown resource type. Without
`-detailed-exitcode`, a plan with changes exits with 0, like an empty plan: a
script could not tell them apart. Put the starting value back:

```bash
sed -i 's/length = trois/length = 2/' essai-cli/main.tf
terraform -chdir=essai-cli plan -detailed-exitcode > /dev/null; echo "code $?"
```

```text
code 0
```

## 🧹 Clean up

Destroy what Terraform created, then remove the scratch directory. The last
command counts the scratch directories left:

```bash
terraform -chdir=essai-cli destroy -auto-approve | tail -1
rm -rf ~/essai-cli; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 2 destroyed.
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-cli-terraform
dsoxlab check getting-started-cli-terraform
```

```text
╭─ Result: getting-started-cli-terraform ─╮
│  0 / 100 pts                            │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests        │
╰─────────────────────────────────────────╯
```

0 out of 5: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: fix three defects in a configuration without
changing what it produces, then run the whole chain, from `init` to `apply`,
without a single confirmation.

```bash
dsoxlab run getting-started-cli-terraform
dsoxlab challenge getting-started-cli-terraform
```
