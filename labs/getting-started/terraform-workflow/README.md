# What the Terraform cycle does when things go wrong

The lesson walks through the `init`, `plan`, `apply`, `destroy` cycle when
everything works. This course looks at three situations it does not show: an
`apply` that fails halfway, an `apply` run with nobody there to answer `yes`,
and an object deleted outside Terraform that you only want to record, with
`-refresh-only`.

You work in a scratch directory in your home directory, with `terraform_data`
resources and `local_file` files. The challenge is about another configuration
and another question, which you will handle on your own at the end.

Related lesson: [The Terraform workflow](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-terraform-workflow
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course.

The outputs were captured on 4 December 2026 with Terraform 1.17.2 and the
`hashicorp/local` provider 2.9.1. The IDs shown change on every creation: yours
will be different.

## 💥 Exercise 1: an apply that fails halfway

Write three resources. The third one writes a file into an `archives`
directory. Then create, in place of that directory, a plain file with the same
name:

```bash
mkdir -p ~/essai-workflow && cd ~/essai-workflow
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "terraform_data" "ticket" {
  input = "ouvert"
}

resource "local_file" "accueil" {
  filename = "${path.module}/accueil.txt"
  content  = "bienvenue\n"
}

resource "local_file" "consigne" {
  filename = "${path.module}/archives/consigne.txt"
  content  = "ne pas toucher\n"
}
EOF
echo "pas un dossier" > archives
terraform init -input=false | grep -E "Installed|successfully"
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

The plan sees no problem: it does not look at the disk beforehand. Apply,
keeping only the useful lines:

```bash
terraform apply -auto-approve 2>&1 | grep -E "complete|Error|not a directory"
```

```text
terraform_data.ticket: Creation complete after 0s [id=ac4bb65e-951d-ab47-9c24-c5bc617a8e5e]
local_file.accueil: Creation complete after 0s [id=7ab47ee546d06b64fe545793dab7c7bfba841d0c]
│ Error: Create local file error
│ +Original Error: open ./archives/consigne.txt: not a directory
```

Two resources are created, the third one fails. Terraform does not roll back:
an `apply` is not all or nothing. The state keeps what succeeded:

```bash
terraform state list
```

```text
local_file.accueil
terraform_data.ticket
```

Fix the cause, then ask for a plan:

```bash
rm archives
terraform plan | grep -E "^  # |^Plan:"
```

```text
  # local_file.consigne will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

The plan only offers the missing resource. The other two are already in the
state, so Terraform does not create them again. Run the apply again:

```bash
terraform apply -auto-approve | tail -1
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

After a failed apply, you do not clean up by hand what was created: you fix the
cause and run it again. The state knows where to resume.

## 🤖 Exercise 2: an apply with nobody to answer

Without `-auto-approve`, `terraform apply` shows the plan and waits for someone
to type `yes`. In a CI job or a script, nobody answers. Add a resource, then run
the apply with an empty input, as a CI job does:

```bash
cat >> main.tf <<'EOF'

resource "terraform_data" "rappel" {
  input = "lundi"
}
EOF
terraform apply < /dev/null 2>&1 | grep Error
```

```text
│ Error: error asking for approval: EOF
```

`EOF` means the input ended without an answer. Terraform stops with an error,
exit code 1, and creates nothing. Now try an answer that is not `yes`:

```bash
echo non | terraform apply | tail -2
```

```text
  Enter a value: 
Apply cancelled.
```

Terraform says so right before the question: `Only 'yes' will be accepted to
approve`. Any other answer cancels the apply, again with exit code 1. Check that
the resource does not exist:

```bash
terraform state list
```

```text
local_file.accueil
local_file.consigne
terraform_data.ticket
```

`terraform_data.rappel` is not there. Finally, send the right answer:

```bash
echo yes | terraform apply | tail -1
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

In a script, do not rely on this `echo yes`: it approves a plan nobody read.
The two clean ways are `-auto-approve`, when the plan was reviewed elsewhere,
or a saved plan, which the lesson shows.

## 🔍 Exercise 3: record a deletion without undoing it

Delete by hand a file that Terraform manages:

```bash
rm accueil.txt
```

A normal `plan` would offer to create the file again. Sometimes you only want
Terraform to take note of reality, for example for an object deleted on
purpose. That is what `-refresh-only` is for:

```bash
terraform plan -refresh-only | grep -E "has been deleted|refresh-only"
```

```text
  # local_file.accueil has been deleted
This is a refresh-only plan, so Terraform will not take any actions to undo
```

The plan records the deletion and offers no action to undo it. Apply it, then
look at the state and at a normal plan:

```bash
terraform apply -refresh-only -auto-approve | tail -1
terraform state list
terraform plan | grep -E "^  # |^Plan:"
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
local_file.consigne
terraform_data.rappel
terraform_data.ticket
  # local_file.accueil will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`local_file.accueil` left the state: Terraform recorded the deletion without
touching anything. But the file is still described in the code, so the next
plan offers to create it. `-refresh-only` updates the state, it does not change
what you declared. For the file to go away for good, you also have to remove
its block from the code.

## 🧹 Clean up

All the resources of this exercise are local: deleting the directory also
deletes the created files and the state. The last command counts the scratch
directories left:

```bash
cd ~
rm -rf ~/essai-workflow; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-terraform-workflow
dsoxlab check getting-started-terraform-workflow
```

```text
╭─ Result: getting-started-terraform-workflow ─╮
│  0 / 100 pts                                 │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests             │
╰──────────────────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: change a variable that five resources depend
on, save the plan, sort each affected resource between in-place update and
replacement, then apply that very plan.

```bash
dsoxlab run getting-started-terraform-workflow
dsoxlab challenge getting-started-terraform-workflow
```
