# Read a plan before applying it

The lesson walks through the `init`, `plan`, `apply`, `destroy` cycle when
everything works. This course has you read a plan that announces two kinds of
change: one object updated in place, another destroyed then recreated. You save
that plan, read it back, find its actions in JSON, then apply it as is. The
apply fails halfway, and you look at what is left.

Two shorter exercises follow: an `apply` with nobody there to answer `yes`, and
a file deleted outside Terraform that you only want to record with
`-refresh-only`.

You work in a scratch directory in your home directory, with an opening-hours
file and a review date. The challenge is about another configuration, which you
will handle on your own at the end.

Related lesson: [The Terraform workflow](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-terraform-workflow
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course: step out of it right away.

```bash
cd ~
```

The IDs shown change on every creation: yours will be different.

## 🔎 Exercise 1: read a plan, save it, apply it

### Set up the exercise

Create the scratch directory and move into it:

```bash
mkdir essai-horaires
cd essai-horaires
```

Also create an `archives` directory, then take away your own right to write in
it. An archive directory you may not write to is something you do run into; it
will be used later.

```bash
mkdir archives
chmod 555 archives
ls -l
```

```text
dr-xr-xr-x 2 ... archives
```

Open a `main.tf` file in your editor (`vim main.tf` or `nano main.tf`) and
write this content in it:

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }
}

resource "local_file" "horaires" {
  filename = "horaires.txt"
  content  = "Ouvert du lundi au vendredi, de 9 h à 18 h\n"
}

resource "time_offset" "relecture" {
  offset_days = 30
}
```

Two resources: `local_file.horaires` writes an opening-hours file, and
`time_offset.relecture` computes the date on which to review those hours, 30
days later.

### Set the starting state

```bash
terraform init
terraform apply
```

The apply shows the plan, `Plan: 2 to add, 0 to change, 0 to destroy.`, then
waits for your answer. Type `yes`.

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

**Your turn**: check with `ls` and `cat horaires.txt` that the file exists,
then list what Terraform tracks with `terraform state list`. You should see
both addresses.

### Change two values and predict

In `main.tf`, make two edits:

- `offset_days` goes from `30` to `60`;
- `filename` goes from `"horaires.txt"` to `"archives/horaires.txt"`.

Before running anything, predict the `Plan:` line: how many objects added,
changed, destroyed? Then run the plan:

```bash
terraform plan
```

Excerpt of the output, with the `content_*` checksum lines removed. Values in
angle brackets stand for dates that depend on the day you play the lab:

```text
Terraform used the selected providers to generate the following execution
plan. Resource actions are indicated with the following symbols:
  ~ update in-place
-/+ destroy and then create replacement

Terraform will perform the following actions:

  # local_file.horaires must be replaced
-/+ resource "local_file" "horaires" {
      ~ filename             = "horaires.txt" -> "archives/horaires.txt" # forces replacement
      ~ id                   = "dc6a37a4..." -> (known after apply)
        # (3 unchanged attributes hidden)
    }

  # time_offset.relecture will be updated in-place
  ~ resource "time_offset" "relecture" {
        id           = "<creation date>"
      ~ offset_days  = 30 -> 60
      ~ rfc3339      = "<creation + 30 days>" -> "<creation + 60 days>"
        # (...)
    }

Plan: 1 to add, 1 to change, 1 to destroy.
```

The plan keeps the two cases clearly apart:

- `~` and `will be updated in-place`: the review date stays the same object,
  with the same `id`. Only values change;
- `-/+` and `must be replaced`: the file will not be moved. The old one is
  deleted, a new one is created. Its future `id` is unknown,
  `(known after apply)`.

A replacement counts twice in the `Plan:` line: once in `to add`, once in
`to destroy`.

**Your turn**: which argument caused the replacement? Look for the
`# forces replacement` mark in your output.

### Save the plan and read it back

A plan shown on screen commits to nothing: the next apply computes its own.
To apply exactly what you read, save it to a file:

```bash
terraform plan -out=changement.tfplan
```

```text
Saved the plan to: changement.tfplan

To perform exactly these actions, run the following command to apply:
    terraform apply "changement.tfplan"
```

The file is not readable as is. `terraform show` reads it back:

```bash
terraform show changement.tfplan
```

You find the same plan, down to the line
`Plan: 1 to add, 1 to change, 1 to destroy.`

### Find the actions in JSON

The same plan converts to JSON, the form a program reads:

```bash
terraform show -json changement.tfplan > changement.json
jq '.resource_changes[] | .address, .change.actions' changement.json
```

```text
"local_file.horaires"
[
  "delete",
  "create"
]
"time_offset.relecture"
[
  "update"
]
```

Each affected resource carries an `actions` field:

- `["update"]`: in-place update, the `~` of the plan;
- `["delete", "create"]`: replacement, the `-/+` of the plan. With
  `create_before_destroy`, the order is reversed, `["create", "delete"]`, but
  it is still a replacement.

### Apply the saved plan

**Your turn**: before running the command, remember the permissions of the
`archives` directory. What will happen to the opening-hours file?

```bash
terraform apply changement.tfplan
```

The apply asks no question: the plan has already been read. Excerpt of the
output:

```text
local_file.horaires: Destroying... [id=dc6a37a4...]
local_file.horaires: Destruction complete after 0s
local_file.horaires: Creating...
time_offset.relecture: Modifying... [id=<creation date>]
time_offset.relecture: Modifications complete after 0s [id=<creation date>]

│ Error: Create local file error
│ +Original Error: open archives/horaires.txt: permission denied
```

The order of the `Creating` and `Modifying` lines can change from one run to
the next: Terraform handles both resources at the same time. The deletion
always comes before the creation.

Look at what is left:

```bash
ls
ls archives
terraform state list
```

```text
archives
changement.json
changement.tfplan
main.tf
terraform.tfstate
terraform.tfstate.backup

time_offset.relecture
```

The old file was deleted, the new one could not be written: there is no
opening-hours file at all any more. The review date, on the other hand, moved
to 60 days. An `apply` is not all or nothing: what succeeded stays done, and
the state keeps it.

### Fix and run again

Give yourself back the right to write in `archives`:

```bash
chmod 755 archives
```

**Your turn**: predict what Terraform will answer if you run the same saved
plan again, then try:

```bash
terraform apply changement.tfplan
```

```text
│ Error: Saved plan is stale
│
│ The given plan file can no longer be applied because the state was changed
│ by another operation after the plan was created.
```

The plan was computed on a state that no longer exists: Terraform refuses to
apply it. Make a new plan, then apply it:

```bash
terraform plan -out=changement.tfplan
terraform apply changement.tfplan
ls archives
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
...
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

horaires.txt
```

The new plan only proposes creating the file: the date is already up to date.
After a failed apply, you do not clean up by hand: you fix the cause, make a
new plan, and the state knows where to resume.

## 🤖 Exercise 2: an apply with nobody to answer

Without a saved plan or `-auto-approve`, `terraform apply` shows the plan then
waits for someone to type `yes`. In a CI or a script, nobody answers.

In `main.tf`, change `offset_days` from `60` to `90`. Then run the apply with
an empty input, as a CI does:

```bash
terraform apply < /dev/null
```

```text
Plan: 0 to add, 1 to change, 0 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value:
│ Error: error asking for approval: EOF
```

`EOF` means the input ended without an answer. Terraform stops with an error,
exit code 1, and changes nothing.

**Your turn**: run `terraform apply` again and answer `no` on the keyboard.
Terraform prints `Apply cancelled.`: any answer other than `yes` cancels.
Check that nothing changed:

```bash
terraform state show time_offset.relecture
```

The `offset_days` line still reads `60`. Run `terraform apply` again, answer
`yes` this time, and check that the value moved to `90`.

In a script, never send an automatic `yes`: it approves a plan nobody read.
Save the plan, read it, then apply that file, as in exercise 1.

## 🔍 Exercise 3: record a deletion without undoing it

Delete by hand the file Terraform manages:

```bash
rm archives/horaires.txt
```

A normal `plan` would propose recreating the file. Sometimes you only want
Terraform to acknowledge reality, for example for an object deleted on
purpose. That is what `-refresh-only` is for:

```bash
terraform plan -refresh-only
```

```text
  # local_file.horaires has been deleted
  - resource "local_file" "horaires" {
...
This is a refresh-only plan, so Terraform will not take any actions to undo
these.
```

The plan notes the deletion and proposes no action to undo it.

**Your turn**: apply it with `terraform apply -refresh-only` (answer `yes`),
then run `terraform state list` and `terraform plan`.

```text
time_offset.relecture

  # local_file.horaires will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`local_file.horaires` left the state: Terraform recorded the deletion without
touching anything. But the file is still described in the code, so the next
plan proposes creating it. `-refresh-only` updates the state, it does not
change what you declared. For the file to go away for good, you also have to
remove its block from the code.

## 🧹 Clean up

Destroy what is left, answering `yes`:

```bash
terraform destroy
```

```text
Destroy complete! Resources: 1 destroyed.
```

`destroy` removes the resources, not the scratch directory: the `archives`
directory and the plan and state files are still there. Delete the whole
directory:

```bash
cd ~
rm -r essai-horaires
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
