# The count = 0 trap, self after creation, a check that never blocks

The lesson presents the four validation levels: `validation`, `precondition`,
`postcondition` and the `check` block. This course makes you write them one by
one and see what each one stops, or does not stop: a `precondition` that stays
silent when there is no instance, a validation that reads another variable, a
`terraform validate` that judges no value, a `postcondition` that reads `self`,
an output `precondition`, and a `check` block that makes a plan "never up to
date".

The examples keep French names and messages, the same as the French course, so
the outputs below are the ones you will see. You work in two scratch
directories in your home directory, with replicas, a zone, a port and a random
draw. The challenge is about other variables and other resources: you will
write it on your own, at the end.

Related lesson: [Custom conditions](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/custom-conditions/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-validation-check-preconditions
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The examples use `terraform_data` and the `random` and `local`
providers, which only create values and files on your disk.

## 🕳️ Exercise 1: a silent precondition at zero instances

A `precondition` is checked for each instance of a resource. This exercise
shows what happens when there is none. Create the scratch directory and its
file:

```bash
mkdir -p ~/essai-garde && cd ~/essai-garde
cat > main.tf <<'EOF'
variable "replicas" {
  type    = number
  default = 1
}

variable "zone" {
  type    = string
  default = ""
}

resource "terraform_data" "replica" {
  count = var.replicas
  input = "replica-${count.index}"

  lifecycle {
    precondition {
      condition     = var.zone != ""
      error_message = "La zone doit être renseignée."
    }
  }
}
EOF
terraform init -input=false
```

The last useful line of the `init`:

```text
Terraform has been successfully initialized!
```

With one replica and an empty zone, the plan is refused:

```bash
terraform plan -input=false
```

```text
Planning failed. Terraform encountered an error while generating this plan.

│ Error: Resource precondition failed
│
│   on main.tf line 17, in resource "terraform_data" "replica":
│   17:       condition     = var.zone != ""
│     ├────────────────
│     │ var.zone is ""
│
│ La zone doit être renseignée.
```

Ask for zero replicas, the zone still empty:

```bash
terraform plan -input=false -var replicas=0
```

```text
No changes. Your infrastructure matches the configuration.
```

The plan passes: with no instance, the rule is checked nowhere. A rule about an
input, which must hold whatever the number of instances, belongs in the
variable's `validation`.

Open `main.tf` in your editor. Delete the resource's `lifecycle` block, and put
its two lines `condition` and `error_message` in a `validation` block of the
`zone` variable, under `default`. Run the same plan again:

```bash
terraform plan -input=false -var replicas=0
```

```text
│ Error: Invalid value for variable
│
│   on main.tf line 6:
│    6: variable "zone" {
│     ├────────────────
│     │ var.zone is ""
│
│ La zone doit être renseignée.
│
│ This was checked by the validation rule at main.tf:10,3-13.
```

At zero replicas, the empty zone is now refused. The line number depends on
your file. Check that a zone that is set passes:

```bash
terraform plan -input=false -var replicas=0 -var zone=eu
```

```text
No changes. Your infrastructure matches the configuration.
```

## 🔗 Exercise 2: a validation that reads another variable

A validation can compare its variable to another one: this is a cross
validation. The number of replicas must not exceed a maximum, which can itself
be set.

Create a `limites.tf` file that declares a `replicas_max` variable, of type
`number`, default value `3`. Then add this block to the `replicas` variable in
`main.tf`, and complete the condition:

```hcl
  validation {
    condition     = ___
    error_message = "${var.replicas} réplicas demandés, le maximum est ${var.replicas_max}."
  }
```

Before running the command, predict: is `-var replicas=5` refused? And if you
add `-var replicas_max=8`?

```bash
terraform plan -input=false -var zone=eu -var replicas=5
```

<details>
<summary>The condition and the output</summary>

The condition is `var.replicas <= var.replicas_max`.

```text
│ Error: Invalid value for variable
│
│   on main.tf line 1:
│    1: variable "replicas" {
│     ├────────────────
│     │ var.replicas is 5
│     │ var.replicas_max is 3
│
│ 5 réplicas demandés, le maximum est 3.
```

Terraform shows both values the condition read. With `-var replicas_max=8`
added, the plan passes and announces
`Plan: 5 to add, 0 to change, 0 to destroy.`

</details>

Now set the default value of `replicas` to `5` in `main.tf`. The rule is broken
without any `-var`. Before running `terraform validate -json`, predict: what is
`valid`?

```bash
terraform validate -json
```

```text
{
  "format_version": "1.0",
  "valid": true,
  "error_count": 0,
  "warning_count": 0,
  "diagnostics": []
}
```

`validate` checks syntax and types. It judges no value, not even a default
value written in the file. The plan does refuse:

```bash
terraform plan -input=false -var zone=eu
```

```text
│ 5 réplicas demandés, le maximum est 3.
```

So a green `validate` says nothing about your variables' rules. Set the default
value of `replicas` back to `1`.

## 💬 Exercise 3: two rules, one message per rule

A variable can carry several `validation` blocks, each with its own message.
Create `port.tf` with a `port` variable and its first rule:

```hcl
variable "port" {
  type    = number
  default = 8080

  validation {
    condition     = var.port >= 1024
    error_message = "Le port ${var.port} est privilégié : choisissez 1024 ou plus."
  }
}
```

Add a second `validation` block yourself: the port must be an integer, with the
message `Le port doit être un entier, pas ${var.port}.` The `floor()` function
rounds a number down to the integer below.

Predict how many errors each of these three plans shows: port `80`, port
`80.5`, port `8080.5`.

```bash
terraform plan -input=false -var zone=eu -var port=80.5
```

<details>
<summary>The rule and the outputs</summary>

The condition is `floor(var.port) == var.port`. For `80.5`, both rules are
broken:

```text
│ Error: Invalid value for variable
│ Le port 80.5 est privilégié : choisissez 1024 ou plus.
│ This was checked by the validation rule at port.tf:5,3-13.

│ Error: Invalid value for variable
│ Le port doit être un entier, pas 80.5.
│ This was checked by the validation rule at port.tf:10,3-13.
```

Port `80` shows only the first error, and `8080.5` only the second. Terraform
evaluates every rule and shows one error per broken rule. A single condition
that tested everything would have one message, without saying what is wrong.

</details>

## 🎲 Exercise 4: a postcondition reads self

A `postcondition` is checked after creation, on the created object, which
Terraform calls `self`. It is for a value known only once the resource exists:
here the result of a random draw. With a seed (`seed`), the draw always gives
the same number.

```bash
mkdir -p ~/essai-tirage && cd ~/essai-tirage
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
  }
}

resource "random_integer" "tirage" {
  min  = 1
  max  = 100
  seed = "lundi"

  lifecycle {
    postcondition {
      condition     = self.result % 2 == 0
      error_message = "Le tirage ${self.result} est impair."
    }
  }
}
EOF
terraform init -input=false
terraform apply -auto-approve -input=false
```

The end of the apply:

```text
random_integer.tirage: Creating...
random_integer.tirage: Creation complete after 0s [id=37]

│ Error: Resource postcondition failed
│
│   on main.tf line 17, in resource "random_integer" "tirage":
│   17:       condition     = self.result % 2 == 0
│     ├────────────────
│     │ self.result is 37
│
│ Le tirage 37 est impair.
```

The apply fails. Yet the resource was created. Is it in the state?

```bash
terraform state list
```

```text
random_integer.tirage
```

Yes: a `postcondition` does not undo what was just created. It stops the
apply, and marks the result as refused. In `main.tf`, change the seed to
`mercredi`, then run the apply again. Read in the output what Terraform does
with draw 37, and the new draw.

```text
  ~ seed   = "lundi" -> "mercredi" # forces replacement
random_integer.tirage: Destroying... [id=37]
random_integer.tirage: Creation complete after 0s [id=80]
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

Changing the seed replaces the resource, and 80 is even. One last try: in
`main.tf`, replace the word `postcondition` with `precondition`, then run
`terraform validate`. Read the error: it says in which blocks `self` is
allowed.

```text
│ Error: Invalid "self" reference
│
│   on main.tf line 17, in resource "random_integer" "tirage":
│   17:       condition     = self.result % 2 == 0
│
│ The "self" object is not available in this context. This object can be used
│ only in resource provisioner, connection, and postcondition blocks.
```

Before creation, the object does not exist yet: a `precondition` cannot read
`self`. Put `postcondition` back.

## 📤 Exercise 5: an output precondition

An `output` can carry a `precondition`: it refuses to publish a value that
breaks a rule. Create `sorties.tf`: a `seuil` (threshold) variable of type
`number`, default value `50`, and a `tirage` output that publishes
`random_integer.tirage.result`. In the output, add a `precondition` block: the
draw must be greater than or equal to the threshold, with the message
`Tirage ${random_integer.tirage.result} sous le seuil ${var.seuil}.`

Apply. The output must end with:

```text
Outputs:

tirage = 80
```

Predict the result of a plan with `-var seuil=90`, then run it:

```bash
terraform plan -input=false -var seuil=90
```

<details>
<summary>The block and the output</summary>

```hcl
output "tirage" {
  value = random_integer.tirage.result

  precondition {
    condition     = random_integer.tirage.result >= var.seuil
    error_message = "Tirage ${random_integer.tirage.result} sous le seuil ${var.seuil}."
  }
}
```

```text
│ Error: Module output value precondition failed
│
│   on sorties.tf line 10, in output "tirage":
│   10:     condition     = random_integer.tirage.result >= var.seuil
│     ├────────────────
│     │ random_integer.tirage.result is 80
│     │ var.seuil is 90
│
│ Tirage 80 sous le seuil 90.
```

The plan is refused. The draw itself has not moved: the rule is about what the
module publishes, not about the resource.

</details>

## 🩺 Exercise 6: a check warns, and the plan is never up to date

A `check` block watches without blocking. This one checks that a backup report
exists and is not empty, by reading it with a data source placed inside the
`check`. Create `sante.tf`:

```hcl
check "rapport_present" {
  data "local_file" "rapport" {
    filename = "${path.module}/rapport.txt"
  }

  assert {
    condition     = length(data.local_file.rapport.content) > 0
    error_message = "Le rapport est vide."
  }
}
```

The data source comes from the `local` provider. Add it to
`required_providers`, written like `random`, source `hashicorp/local`, version
`2.9.1`. Then run `terraform init -input=false` again and apply, while
`rapport.txt` does not exist:

```bash
terraform apply -auto-approve -input=false
```

```text
│ Warning: Read local file data source error
│
│   with data.local_file.rapport,
│   on sante.tf line 2, in check "rapport_present":
│    2:   data "local_file" "rapport" {
│
│ The file at given path cannot be read.

Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

Outside a `check`, this data source would make the plan fail. Inside a
`check`, its error becomes a warning, and the apply succeeds. The verdict of the
conditions is in the state, in the `checks` array of `terraform show -json`:

```bash
terraform show -json | jq -c '.checks[] | [.address.kind, .status]'
```

```text
["check","fail"]
["output_value","pass"]
["resource","pass"]
```

Each line gives a level and its status: the `check` failing, the output
`precondition` and the resource `postcondition` passing. The `seuil` variable
has no `validation`, so there is no `var` line.

Create the report with `echo "sauvegarde OK" > rapport.txt`, apply, and read
the array again: the `check` switches to `pass`. Then open `rapport.txt` in
your editor, delete its content, save and apply again: this time the warning
quotes the `assert` message, and the apply still succeeds.

```text
│ Warning: Check block assertion failed
│     │ data.local_file.rapport.content is ""
│
│ Le rapport est vide.

Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

Put `sauvegarde OK` back in the report and apply. Everything is in place. A CI
pipeline often asks for `terraform plan -detailed-exitcode`, which returns 0
when there is nothing to do and 2 when changes remain. Predict the code, then
run the plan and read it:

```bash
terraform plan -input=false -detailed-exitcode
echo $?
```

```text
 <= data "local_file" "rapport" {
Plan: 0 to add, 0 to change, 0 to destroy.
2
```

The plan announces no change, and yet the code is 2. The data source of a
`check` is read again at every plan: the plan always contains that read. To
check it, rename `sante.tf` to `sante.tf.off` and run both commands again: the
code drops to 0. Then give `sante.tf` its name back.

## 🧹 Cleanup

Everything these exercises created is in the two scratch directories. Delete
them, then count the scratch directories left:

```bash
cd ~
rm -rf ~/essai-garde ~/essai-tirage
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge's starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-validation-check-preconditions
dsoxlab check write-code-validation-check-preconditions
```

```text
╭─ Result: write-code-validation-check-preconditions ─╮
│  0 / 100 pts                                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests                    │
╰─────────────────────────────────────────────────────╯
```

0 out of 5: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: make the four levels coexist in one
configuration, and prove, from JSON and exit codes, which one stops the
operation and which one only warns.

```bash
dsoxlab run write-code-validation-check-preconditions
dsoxlab challenge write-code-validation-check-preconditions
```
