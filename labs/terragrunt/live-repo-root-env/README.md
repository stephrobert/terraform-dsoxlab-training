# Structure a Terragrunt live repo without copying anything

When several Terragrunt units are written by copying, each one repeats the
module source, the shared values and the name of its environment. This course
moves each of these to the right level: the environment name into `root.hcl`,
the module source and the shared value into an `_env` folder. At every step you
check with `terragrunt render` and `terragrunt plan` where each value comes
from.

The course builds a small live repo with two units, `api` and `cron`, in a
`staging` environment. The challenge will ask you to tidy up another, larger
live repo.

Related lesson: [Structure a Terragrunt live repo](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terragrunt/structurer-live-repo/)

## 🔧 Before you start

This lab needs Terragrunt 1.2 and Terraform 1.17:

```bash
terragrunt --version
terraform version
```

Terragrunt runs OpenTofu when it finds it on the workstation, and Terraform
otherwise. This lab runs with Terraform. The `TG_TF_PATH` variable sets the
engine:

```bash
export TG_TF_PATH=terraform
```

Terragrunt also prefixes every engine line with the time and with
`STDOUT terraform:`. The `TG_LOG_FORMAT` variable removes this prefix, and the
outputs of this course are written without it:

```bash
export TG_LOG_FORMAT=bare
```

Both variables apply to the terminal where you set them. In a new terminal, set
them again.

Then start the lab from your workstation, unless it is already running in the
training workspace (TUI):

```bash
dsoxlab run terragrunt-live-repo-root-env
```

You are in `challenge/work`, the challenge directory. Do not touch it during the
course.

## 📚 Exercise 1: spot what gets copied

The course works in a separate directory. Create the module folder and the
folders of both units:

```bash
mkdir -p ~/essai-live/modules/write-file
mkdir -p ~/essai-live/live/staging/api
mkdir -p ~/essai-live/live/staging/cron
```

Create `~/essai-live/modules/write-file/main.tf`. This module writes the text
`content` into the file `filename`:

```hcl
terraform {
  required_version = ">= 1.6.0"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "= 2.9.1"
    }
  }
}

variable "filename" {
  type = string
}

variable "content" {
  type = string
}

resource "local_file" "this" {
  filename = var.filename
  content  = var.content
}

output "file_path" {
  value = local_file.this.filename
}

output "content" {
  value = local_file.this.content
}
```

Create `~/essai-live/live/staging/api/terragrunt.hcl`, a unit written without
sharing anything. `get_terragrunt_dir()` returns the unit folder:

```hcl
terraform {
  source = "../../../modules/write-file"
}

inputs = {
  filename = "${get_terragrunt_dir()}/api.txt"
  content  = "coucou from api in staging"
}
```

Your turn: write `~/essai-live/live/staging/cron/terragrunt.hcl` on the same
model. It writes `coucou from cron in staging` into `cron.txt`.

**Answer:**

```hcl
terraform {
  source = "../../../modules/write-file"
}

inputs = {
  filename = "${get_terragrunt_dir()}/cron.txt"
  content  = "coucou from cron in staging"
}
```

Run a plan in each unit:

```bash
cd ~/essai-live/live/staging/api
terragrunt plan
cd ../cron
terragrunt plan
```

The first plan of a unit downloads the provider (`Installed hashicorp/local
v2.9.1`). Look at the `content` line and the `Plan` line of each unit:

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

```text
      + content              = "coucou from cron in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

Predict: if the module moves to another folder, how many files must be fixed?
And if `coucou` becomes `salut`?

**Answer:**

Two files in both cases: each unit copies the source and the word. With ten
units, it would be ten files, and a missed one would go unnoticed. The name
`staging` is copied too. The next exercises move these three things up.

## 📚 Exercise 2: derive the environment from the path

A `root.hcl` file at the root of `live/` holds what applies to the whole
repository. The environment name is not hard-coded there: it is read from the
unit path.

`path_relative_to_include()` returns the unit path from the folder of
`root.hcl`. For the `api` unit, it is `staging/api`. `dirname()` removes the
last element of a path, `basename()` keeps the last element.

Create `~/essai-live/live/root.hcl` and fill in both blanks to get `staging`
from `staging/api`:

```hcl
locals {
  env_name = ________(_______(path_relative_to_include()))
}
```

**Answer:**

```hcl
locals {
  env_name = basename(dirname(path_relative_to_include()))
}
```

`dirname("staging/api")` gives `staging`, and `basename("staging")` gives
`staging`. For a `live/prod/api` unit, the same line would give `prod`.

The `api` unit now reads this value. An `include` block makes it take
`root.hcl`. `find_in_parent_folders("root.hcl")` walks up the folders until it
finds this file. Replace the content of `staging/api/terragrunt.hcl`:

```hcl
terraform {
  source = "../../../modules/write-file"
}

include "root" {
  path = find_in_parent_folders("root.hcl")
}

inputs = {
  filename = "${get_terragrunt_dir()}/api.txt"
  content  = "coucou from api in ${include.root.locals.env_name}"
}
```

Predict: what does `terragrunt plan` give in `api`?

```bash
cd ~/essai-live/live/staging/api
terragrunt plan
```

**Answer:**

```text
ERRO[0000] Error: Unsupported attribute
ERRO[0000]   11:   content  = "coucou from api in ${include.root.locals.env_name}"
ERRO[0000] This object does not have an attribute named "root".
```

The plan stops. An `include` merges the included file into the unit, but it does
not make its values readable. To read `include.root.locals`, add
`expose = true` to the block:

```hcl
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}
```

Run the plan again:

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

The text has not changed, but `staging` now comes from the folder.

## 📚 Exercise 3: move the source and the word into `_env`

The `_env` folder holds what is shared by a family of units. Its `_` says it
contains no unit to deploy. Create `~/essai-live/live/_env/write-file.hcl`:

```bash
mkdir ~/essai-live/live/_env
```

```hcl
terraform {
  source = "${dirname(find_in_parent_folders("root.hcl"))}/../modules/write-file"
}

locals {
  greeting = "coucou"
}
```

The source starts from the folder of `root.hcl`, so `live/`, and goes up to
`modules/`. The word `coucou` becomes a `local`: a named value that the units
will be able to read.

In `staging/api/terragrunt.hcl`, remove the `terraform` block and add a second
`include`, this time without `expose`:

```hcl
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}

include "env" {
  path = "${get_terragrunt_dir()}/../../_env/write-file.hcl"
}

inputs = {
  filename = "${get_terragrunt_dir()}/api.txt"
  content  = "coucou from api in ${include.root.locals.env_name}"
}
```

The unit has no source any more. Predict: where will it take it from?
`terragrunt render` prints the unit configuration once all files are merged:

```bash
cd ~/essai-live/live/staging/api
terragrunt render
```

**Answer:**

```hcl
terraform {
  source = "<root>/essai-live/live/../modules/write-file"
}
inputs = {
  content  = "coucou from api in staging"
  filename = "<root>/essai-live/live/staging/api/api.txt"
}
```

`<root>` stands for your home folder here. The source comes from `_env`, through
the merge of the `include`, even without `expose`. `expose` is only needed to
read the values of the included file. `render` shows the result of the merge:
neither the `include` blocks nor the `locals`.

Your turn: make `api` and `cron` read the word `coucou` from `_env`. Both units
then have the same structure, and only keep their name.

**Answer:**

Both `include` blocks carry `expose = true`, and `content` reads
`include.env.locals.greeting`. Here is `cron`:

```hcl
include "root" {
  path   = find_in_parent_folders("root.hcl")
  expose = true
}

include "env" {
  path   = "${get_terragrunt_dir()}/../../_env/write-file.hcl"
  expose = true
}

inputs = {
  filename = "${get_terragrunt_dir()}/cron.txt"
  content  = "${include.env.locals.greeting} from cron in ${include.root.locals.env_name}"
}
```

`api` is identical, with `api` instead of `cron`. The plan of each unit still
announces the same text:

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

```text
      + content              = "coucou from cron in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

## 📚 Exercise 4: an input the module does not know

A colleague wants to change the word. Instead of touching the `local`, they add
at the end of `_env/write-file.hcl`:

```hcl
inputs = {
  greeting = "salut"
}
```

Predict: what will the `api` unit write? Run `render`, then `plan`:

```bash
cd ~/essai-live/live/staging/api
terragrunt render
terragrunt plan
```

**Answer:**

The `inputs` block of `render`, then the useful lines of the plan:

```hcl
inputs = {
  content  = "coucou from api in staging"
  filename = "<root>/essai-live/live/staging/api/api.txt"
  greeting = "salut"
}
```

```text
      + content              = "coucou from api in staging"
Plan: 1 to add, 0 to change, 0 to destroy.
```

Nothing changes, and nothing says so. The `inputs` of the included file are
merged with those of the unit: `render` does show `greeting`, which is sent to
Terraform. But the module only declares `filename` and `content`, and Terraform
ignores a value that no variable expects. The text of the file comes from
`content`, which still reads the `local`.

An `input` passes a value to the module. A `local` builds values inside
Terragrunt. Remove the `inputs` block from `_env/write-file.hcl`.

## 📚 Exercise 5: add an environment

The team wants a `qa` environment with its own `api`. Create the folder and copy
the unit, without touching `root.hcl`:

```bash
mkdir -p ~/essai-live/live/qa/api
cp ~/essai-live/live/staging/api/terragrunt.hcl ~/essai-live/live/qa/api/
```

Predict the value of `content` for this new unit, then check:

```bash
cd ~/essai-live/live/qa/api
terragrunt render
```

**Answer:**

In the `render` output, the `content` line:

```text
  content  = "coucou from api in qa"
```

The file is an exact copy of the `staging` one, and yet it writes `qa`: the name
comes from the folder. A new environment needs no change to `root.hcl` or
`_env`.

## 📚 Exercise 6: apply and check

Apply each of the three units. `-auto-approve` applies without asking:

```bash
cd ~/essai-live/live/staging/api
terragrunt apply -auto-approve
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Your turn: apply `staging/cron` and `qa/api`.

**Answer:**

```bash
cd ~/essai-live/live/staging/cron
terragrunt apply -auto-approve
cd ~/essai-live/live/qa/api
terragrunt apply -auto-approve
```

Each apply prints the same `Apply complete!` line. Print the three files
produced. With several files, `head` writes the name of each one before its
content:

```bash
cd ~/essai-live/live
head staging/api/api.txt staging/cron/cron.txt qa/api/api.txt
```

```text
==> staging/api/api.txt <==
coucou from api in staging
==> staging/cron/cron.txt <==
coucou from cron in staging
==> qa/api/api.txt <==
coucou from api in qa
```

Each file is in the folder of its unit. The module adds no line break at the end
of the text: the last line sticks to the terminal prompt.

## 🧹 Cleanup

Destroy each unit, one by one:

```bash
cd ~/essai-live/live/staging/api
terragrunt destroy -auto-approve
```

```text
Plan: 0 to add, 0 to change, 1 to destroy.
Destroy complete! Resources: 1 destroyed.
```

Do the same in `staging/cron` and in `qa/api`. Then remove the practice
directory. It also holds the `.terragrunt-cache` folders of the units, where
Terraform kept its states. The last command counts the practice directories
left:

```bash
cd ~
rm -rf ~/essai-live
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Leave the lab session and reset the lab. `dsoxlab reset` copies the starting
files of the challenge back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset terragrunt-live-repo-root-env
dsoxlab check terragrunt-live-repo-root-env
```

```text
╭─ Result: terragrunt-live-repo-root-env ─╮
│  0 / 100 pts                            │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests        │
╰─────────────────────────────────────────╯
```

0 out of 4: that is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: tidy up the live repo of a shop, whose three
units copy everything, without changing what each one produces.

```bash
dsoxlab run terragrunt-live-repo-root-env
dsoxlab challenge terragrunt-live-repo-root-env
```

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `This object does not have an attribute named "root"` | the `include` has no `expose = true` | add `expose = true` to the `include` block |
| `Could not find a root.hcl in any of the parent folders` | `root.hcl` is missing, or not in a parent folder of the unit | create `live/root.hcl` |
| a plan that ignores a value from `_env` | the value is an `input` the module does not declare | a `local`, read through `include.<name>.locals` |
| initialisation talks about OpenTofu | `TG_TF_PATH` is not set in this terminal | `export TG_TF_PATH=terraform` |
