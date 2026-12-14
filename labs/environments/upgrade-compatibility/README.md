# Upgrade Terraform, a provider and a module step by step

A Terraform configuration depends on three things that each have their own
version: the `terraform` binary, the providers and the modules. Each one moves
at its own pace, and a careless upgrade changes more than intended. So you
upgrade one at a time, on a test environment, before promoting the same
combination to the next environment. Before touching the state of an
environment, you keep a snapshot of it.

The course works in `cours/`, on two roots already applied: `cours/qualif`, the
test root, and `cours/prod`. They use the `montage` module, pulled from a local
Git repository, `cours/montage.git`. The challenge is about `dev` and
`preprod`, and about another module.

Related page: [Upgrade Terraform, a provider and a module step by step](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/environnements/monter-versions-par-etapes/).

## 🔧 Before you start

The lab relies on a development Vault server, started by `dsoxlab` in a Docker
container, and on Terraform 1.17. The provider upgrade downloads its new
version from the Terraform registry: the computer needs Internet access. Start
the lab from your computer, if it is not already started in the learning
workspace (TUI):

```bash
dsoxlab run environments-upgrade-compatibility
```

You are in the challenge directory. The preparation put an older Terraform
binary there, `ancien/terraform`, version 1.16. Touch neither `dev` nor
`preprod` during the course.

## 📚 1. Read the three versions in place

Move to the test root:

```bash
cd cours/qualif
```

Which version of the binary runs, and with which providers?

```bash
terraform version
```

**Answer:**

```text
Terraform v1.17.3
on linux_amd64
+ provider registry.terraform.io/hashicorp/random v3.8.1
+ provider registry.terraform.io/hashicorp/vault v5.9.0
```

`terraform version` run inside a root also lists the providers installed for
it. Those versions come from the lock file, `.terraform.lock.hcl`, which
`terraform init` writes and reads back. The `-A1` option of `grep` also shows
the line that follows each matching line:

```bash
grep -A1 provider .terraform.lock.hcl
```

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.8.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.9.0"
```

Open `versions.tf`: which constraint lets random 3.8.1 through?

**Answer:** `version = "~> 3.8"`. It accepts any version 3.8 or above, as long
as the major stays 3. The lock file, though, kept 3.8.1: the lock file decides
which version is installed, not the constraint.

That leaves the module. Which tag does `main.tf` ask for?

```bash
grep ref= main.tf
```

**Answer:**

```text
  source = "git::file:///…/cours/montage.git?ref=v1.0.0"
```

The full path depends on your computer. `?ref=` names the Git tag. What
`main.tf` asks for is not necessarily what is installed: the installed version
is read in `.terraform/modules/modules.json`.

```bash
cat .terraform/modules/modules.json
```

Excerpt:

```text
{"Key":"montage","Source":"git::file:///…/cours/montage.git?ref=v1.0.0","Dir":".terraform/modules/montage"}
```

## 📚 2. Upgrade the provider alone, on the test root

Before touching an environment, you keep a snapshot of its state.
`terraform state pull` prints the current state, and `>` writes it to a file.
Your turn: keep a snapshot of the `qualif` state in the `photos/` directory.

**Answer:**

```bash
mkdir photos
terraform state pull > photos/avant-provider.tfstate
```

Now write down the accessor of the mount managed by the module. Vault gives a
new one each time a mount is created: if it does not change, the mount was not
recreated.

```bash
terraform state show module.montage.vault_mount.this
```

Excerpt:

```text
resource "vault_mount" "this" {
    accessor                     = "kv_e49abd58"
```

Your accessor will differ from this one: write yours down, it will serve as
proof. In `versions.tf`, move the Vault provider from `5.9.0` to `5.10.0`, then run a plan:

```bash
terraform plan
```

```text
Error: Inconsistent dependency lock file

The following dependency selections recorded in the lock file are
inconsistent with the current configuration:
  - provider registry.terraform.io/hashicorp/vault: locked version selection 5.9.0 doesn't match the updated version constraints "5.10.0"

To update the locked dependency selections to match a changed configuration,
run:
  terraform init -upgrade
```

The lock file holds 5.9.0, the configuration asks for 5.10.0: Terraform
refuses to go on. `init -upgrade` picks new versions and rewrites the lock
file. Predict: which versions will change?

```bash
terraform init -upgrade
grep -A1 provider .terraform.lock.hcl
```

**Answer:**

```text
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
- Installing hashicorp/vault v5.10.0...
- Installed hashicorp/vault v5.10.0 (signed by HashiCorp)
```

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.9.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.10.0"
```

Both. `-upgrade` goes over **every** provider and takes, for each one, the
most recent version its constraint accepts. `~> 3.8` accepts 3.9.1: random was
upgraded although you were not aiming at it. The version you get depends on
the day you try: it is the most recent one published that day. Two changes at once means two
possible causes for the first problem.

Your turn: bring random back to 3.8.1 by changing only `versions.tf`, then run
`terraform init -upgrade` again and read the lock file.

**Answer:** pin random to its exact version, `version = "3.8.1"`.
`init -upgrade` can then only pick that one:

```text
- Finding hashicorp/random versions matching "3.8.1"...
- Installing hashicorp/random v3.8.1...
```

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.8.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.10.0"
```

Predict: has the lock file of `prod` changed?

```bash
grep -A1 provider ../prod/.terraform.lock.hcl
```

**Answer:**

```text
provider "registry.terraform.io/hashicorp/random" {
  version     = "3.8.1"
--
provider "registry.terraform.io/hashicorp/vault" {
  version     = "5.9.0"
```

No. Each root has its own lock file. `prod` will only move when you decide.

## 📚 3. Read the plan after the upgrade

The CHANGELOG of the Vault provider announces for 5.10.0, among other things:

```text
* `vault_policy`: Added `allow_overwrite` to optionally prevent overwriting Vault policies.
* `resource/vault_token`: Added deprecation warning to guide users toward the new ephemeral `vault_token` resource for better security and batch token support.
```

The schema of `vault_policy` gains an attribute, and `vault_token` becomes
deprecated. Predict what the plan will say:

```bash
terraform plan
```

**Answer:**

Excerpt:

```text
No changes. Your infrastructure matches the configuration.

Warning: Deprecated Resource

  with vault_token.lecture,
  on main.tf line 10, in resource "vault_token" "lecture":
  10: resource "vault_token" "lecture" {

The vault_token resource is maintained for legacy persistence; for better
security and batch token support, use ephemeral "vault_token" instead.
```

Question: which CHANGELOG line does the plan repeat? Which one does not show
up, and why?

**Answer:** the plan repeats the deprecation of `vault_token`. It says nothing
about `allow_overwrite`: the module's `vault_policy` does not set that
attribute, so no object changes.

Apply, then read the mount again. The plan being empty, Terraform does not ask
for confirmation:

```bash
terraform apply
terraform state show module.montage.vault_mount.this
```

Excerpt:

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

```text
resource "vault_mount" "this" {
    accessor                     = "kv_e49abd58"
    allowed_managed_keys         = []
    allowed_response_headers     = []
```

Same accessor: the mount was not recreated. The state, though, gained empty
attributes, such as `allowed_managed_keys`: the apply rewrote it with the
schema of the new provider version.

## 📚 4. Move the module up one tag

One cycle at a time: the provider is upgraded on the test root, now it is the
module's turn. In `main.tf`, move the tag from `v1.0.0` to `v2.0.0`, then run a
plan:

```bash
terraform plan
```

```text
Error: Module source has changed

  on main.tf line 2, in module "montage":
   2:   source = "git::file:///…/cours/montage.git?ref=v2.0.0"

The source address was changed since this module was installed. Run
"terraform init" to install all modules required by this configuration.
```

The installed module is no longer the one `main.tf` asks for. Install it:

```bash
terraform init
```

End of the output:

```text
Error: Unsupported argument

  on main.tf line 3, in module "montage":
   3:   nom    = "cours-qualif"

An argument named "nom" is not expected here.
```

Tag v2.0.0 changes the interface of the module. Before fixing the call, read
what changed between the two tags. `git -C` runs the command in the given
repository, `diff` compares two tags:

```bash
git -C ../montage.git diff v1.0.0 v2.0.0
```

Excerpt:

```text
-variable "nom" {
+variable "chemin" {
   type = string
 }

+variable "proprietaire" {
+  type        = string
+  description = "Équipe propriétaire, affichée dans la description du montage."
+}
+
 resource "vault_mount" "this" {
-  path = var.nom
-  type = "kv-v2"
+  path        = var.chemin
+  type        = "kv-v2"
+  description = "Montage de ${var.proprietaire}"
 }
```

```text
-output "politique" {
+output "nom_politique" {
   value = vault_policy.lecture.name
 }
```

Question: which changes of the call does this tag impose?

**Answer:** three. The `nom` argument becomes `chemin`. A required argument
appears, `proprietaire`, with no default value. The `politique` output becomes
`nom_politique`, and `main.tf` reads it for the token.

Your turn: in the module call, replace `nom` with `chemin`, with the same
value, and add `proprietaire = "equipe-cours"`. Run `terraform init` again,
then check the installed tag in `.terraform/modules/modules.json`.

**Answer:** `init` finishes without error, and `modules.json` holds
`?ref=v2.0.0`. Now run a plan:

```bash
terraform plan
```

```text
Error: Unsupported attribute

  on main.tf line 13, in resource "vault_token" "lecture":
  13:   policies     = [module.montage.politique]
    ├────────────────
    │ module.montage is object with 1 attribute "nom_politique"

This object does not have an attribute named "politique".
```

`init` only reads the module call. The plan also reads what uses its outputs.
Your turn: fix the reference to the output in `main.tf`.

**Answer:** `module.montage.nom_politique`. Then predict: will the plan
recreate the mount?

```bash
terraform plan
```

**Answer:**

Excerpt:

```text
  # module.montage.vault_mount.this will be updated in-place
  ~ resource "vault_mount" "this" {
      + description                  = "Montage de equipe-cours"
        id                           = "cours-qualif"

Plan: 0 to add, 1 to change, 0 to destroy.
```

No: an in-place update. The path of the mount is the same, only its
description changes, and Vault can change it without recreating the mount.
Apply, answering `yes`, then read the mount again:

```bash
terraform apply
terraform state show module.montage.vault_mount.this
```

Excerpt:

```text
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
```

The `accessor` is the one you wrote down in step 2: the mount was not
recreated.

## 📚 5. Take a snapshot before changing anything

The test root is validated. Before touching `prod`, same move as in step 2:
go to `prod` (`cd ../prod`) and keep a snapshot of its state in
`photos/avant-montee.tfstate`. Then print the start of the snapshot:

```bash
head -5 photos/avant-montee.tfstate
```

Excerpt:

```text
  "terraform_version": "1.17.3",
  "serial": 5,
  "lineage": "72d5286d-290e-13de-7e40-87b7fe331342",
```

The `lineage` identifies this state since it was created, the `serial` grows
at each write. This snapshot lets you go back if the upgrade goes wrong. The
`state-backup-restore-state` lab shows how to put it back.

## 📚 6. Promote

Promoting means reproducing on `prod` exactly what was validated on the test
root. The lock file of the test root holds the validated versions: copy it,
along with `versions.tf`.

```bash
cp ../qualif/versions.tf ../qualif/.terraform.lock.hcl .
```

Predict: do you need `init -upgrade`, or is `init` enough?

**Answer:** `init` is enough, and it is the one to use. It installs what the
lock file holds, without choosing anything new:

```bash
terraform init
```

Excerpt:

```text
- Reusing version 5.10.0 of hashicorp/vault from the dependency lock file
- Reusing version 3.8.1 of hashicorp/random from the dependency lock file
- Installing hashicorp/vault v5.10.0...
```

Your turn: move the module of `prod` to tag `v2.0.0`, as in step 4. Read the
plan, then apply, and compare the start of the state with the snapshot.

**Answer:** in `main.tf`, `?ref=v2.0.0`, `chemin = "cours-prod"`,
`proprietaire = "equipe-cours"` and `module.montage.nom_politique`, then
`terraform init`, `terraform plan`, which changes the description in place,
and `terraform apply`.

```bash
head -5 terraform.tfstate
```

```text
  "terraform_version": "1.17.3",
  "serial": 7,
  "lineage": "72d5286d-290e-13de-7e40-87b7fe331342",
```

Same lineage, higher serial: it is the same state, which moved forward since
the snapshot.

## 📚 7. Go back to the older binary

A colleague kept Terraform 1.16 on their computer. They run a plan on `prod`,
whose state was just written by 1.17.3. Predict the answer:

```bash
../../ancien/terraform version
../../ancien/terraform plan
```

**Answer:**

```text
Terraform v1.16.7
```

```text
No changes. Your infrastructure matches the configuration.
```

The older binary accepts this state without a word. Do as the colleague does:
apply with it, then read the start of the state again.

```bash
../../ancien/terraform apply
head -5 terraform.tfstate
```

Excerpt:

```text
  "terraform_version": "1.16.7",
  "serial": 7,
  "lineage": "72d5286d-290e-13de-7e40-87b7fe331342",
```

The state now carries version 1.16.7. Nothing prevented the step back: the
configuration has to refuse it. The `terraform` block accepts a constraint on
the binary version. Add to the `terraform` block of `versions.tf`, filling the
blank:

```hcl
  required_version = "_____"
```

Choose a constraint that accepts 1.17.3 and refuses 1.16.7, then run the older
binary again. `echo $?` prints the exit code of the previous command: 0 if it
succeeded, something else if it failed.

```bash
../../ancien/terraform plan
echo $?
```

**Answer:** for example `">= 1.17.0"`, which accepts 1.17.3 and any later
version.

```text
Error: Unsupported Terraform Core version

  on versions.tf line 2, in terraform:
   2:   required_version = ">= 1.17.0"

This configuration does not support Terraform version 1.16.7. To proceed,
either choose another supported Terraform version or update this version
constraint. Version constraints are normally set for good reason, so updating
the constraint may lead to other errors or unexpected behavior.
```

```text
1
```

The older binary is refused before it reads the state. `terraform plan`, with
1.17.3, still answers `No changes`. On a real project, the constraint is set on
the test root and promoted with the rest.

## 📚 8. Clean up

Remove the course objects, in each root. `apply -destroy` computes a plan that
removes everything the state manages; answer `yes`:

```bash
terraform apply -destroy
cd ../qualif
terraform apply -destroy
```

End of each output:

```text
Apply complete! Resources: 0 added, 0 changed, 4 destroyed.
```

Then remove the course directory, with its repository. Git created read-only
files in `cours/montage.git`: `-f` removes them too, without asking for a
confirmation for each one.

```bash
cd ../..
rm -rf cours
```

`dev`, `preprod` and `ancien` stay: they belong to the challenge.

## 🎯 The challenge

Follow the statement (`dsoxlab challenge`). When you are done, run
`dsoxlab check environments-upgrade-compatibility`.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Inconsistent dependency lock file` | the constraint of a provider no longer matches the lock file | `terraform init -upgrade`, after pinning what must not move |
| a provider you were not aiming at changed version | `init -upgrade` goes over every provider | pin its exact version, run `init -upgrade` again |
| `Module source has changed` | the tag changed since the last `init` | `terraform init` |
| `Unsupported argument` after a tag change | the interface of the module changed | `git diff` between the two tags, then fix the call |
| `Unsupported Terraform Core version` | the binary does not satisfy `required_version` | use Terraform 1.17 |
