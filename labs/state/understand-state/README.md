# Attach an existing object to the state without recreating it

The state links each address in the code, such as `random_integer.quota`, to a
real object. When the object already exists, created by hand or inherited, a
plain `apply` makes another one. This course makes you attach a value already
in service with an `import` block, see what happens when the code does not
describe the object exactly, and read the ID format each type expects.

You work in a scratch directory in your home directory, with a `random_integer`
number. The challenge is about another object, which you will attach on your
own at the end.

Related lesson: [Comprendre le state](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/comprendre-state/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run state-understand-state
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course.

The outputs were captured on 4 December 2026 with Terraform 1.17.2 and the
`hashicorp/random` provider 3.9.1.

## 🔗 Exercise 1: attach a quota already in service

An application runs with a quota of `4242`, drawn long ago between 1000 and
9999. Describe this number, then ask for a plan:

```bash
mkdir -p ~/essai-import && cd ~/essai-import
cat > main.tf <<'EOF'
resource "random_integer" "quota" {
  min = 1000
  max = 9999
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform plan | grep -E "^  # |^Plan:|result"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
  # random_integer.quota will be created
      + result = (known after apply)
Plan: 1 to add, 0 to change, 0 to destroy.
```

Terraform does not know the quota in service: its state is empty. It offers to
create one, with a value drawn at random. Do not apply. Add an `import` block
instead, in a separate file:

```bash
cat > import.tf <<'EOF'
import {
  to = random_integer.quota
  id = "4242,1000,9999"
}
EOF
terraform plan | grep -E "^  # |^Plan:|result|import"
```

```text
random_integer.quota: Preparing import... [id=4242,1000,9999]
  # random_integer.quota will be imported
        result = 4242
Plan: 1 to import, 0 to add, 0 to change, 0 to destroy.
```

`to` gives the address in the code, `id` points to the existing object. The plan
now announces an import, and `result` is already 4242. Apply, then look at what
the state recorded:

```bash
terraform apply -auto-approve | tail -1
terraform state show random_integer.quota
```

```text
Apply complete! Resources: 1 imported, 0 added, 0 changed, 0 destroyed.
# random_integer.quota:
resource "random_integer" "quota" {
    id     = "4242"
    max    = 9999
    min    = 1000
    result = 4242
}
```

`1 imported, 0 added`: nothing was created. The quota in service is now managed
by Terraform, with its original value.

## 📏 Exercise 2: code that does not describe the object exactly

The code must describe the object as it is. Change the upper bound, as if you
had copied it wrong, then ask for a plan:

```bash
sed -i 's/max = 9999/max = 5000/' main.tf
terraform plan | grep -E "^  # |^Plan:|forces replacement|result"
```

```text
  # random_integer.quota must be replaced
      ~ max    = 9999 -> 5000 # forces replacement
      ~ result = 4242 -> (known after apply)
Plan: 1 to add, 0 to change, 1 to destroy.
```

The import worked, but the code does not match the attached object. For
`random_integer`, changing a bound forces a replacement: applying this plan
would draw a new quota, and the import would have been for nothing. Put the
right value back:

```bash
sed -i 's/max = 5000/max = 9999/' main.tf
terraform plan | tail -1
```

```text
and found no differences, so no changes are needed.
```

After an import, always read the next plan. An empty plan proves that the code
describes the object as it is.

## 🧾 Exercise 3: the import block has done its job

The import is recorded in the state. The block can stay in the code, or go.
Remove it, then ask for a plan:

```bash
rm import.tf
terraform plan | tail -1
terraform state list
```

```text
and found no differences, so no changes are needed.
random_integer.quota
```

The quota stays in the state, and the plan stays empty. The `import` block
serves once, when the object is attached. Many teams keep it in the code for
review, then remove it once the import is applied.

## 🪪 Exercise 4: each type has its own ID format

For `random_integer`, the ID holds the value and both bounds. Try an import
with the value alone, in a new directory:

```bash
mkdir -p ~/essai-import2 && cd ~/essai-import2
cat > main.tf <<'EOF'
resource "random_integer" "quota" {
  min = 1000
  max = 9999
}

import {
  to = random_integer.quota
  id = "4242"
}
EOF
terraform init -input=false > /dev/null
terraform plan 2>&1 | grep -v '^$' | tail -6
```

```text
random_integer.quota: Preparing import... [id=4242]
Planning failed. Terraform encountered an error while generating this plan.
╷
│ Error: Import Random Integer Error
│ 
│ Invalid import usage: expecting {result},{min},{max} or
│ {result},{min},{max},{seed}
╵
```

The provider refuses and gives the format it expects. Each resource type has
its own: a name for one, a path or a value for another. It is written in the
**Import** section of the resource's page, in the provider documentation. Read
it before you write an `id`.

## 🧹 Clean up

All the resources of this exercise are local: deleting the directories also
deletes their state. The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-import ~/essai-import2; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset state-understand-state
dsoxlab check state-understand-state
```

The expected result is 0: the challenge is waiting for you, untouched.

## 🎯 The challenge

Your turn, on your own this time: a password is already in service. Attach it
to its address without regenerating it, then write the application's
configuration with that value.

```bash
dsoxlab run state-understand-state
dsoxlab challenge state-understand-state
```
