# Hand a reviewed plan over to an authorised apply

In a deployment chain, one step prepares the plan, a person reviews it, another
step applies it. In between, the plan file travels. By default, nothing
guarantees that the apply step receives the plan that was reviewed, produced by
the right commit, for the right environment, from an authorised branch. This
lab shows what Terraform checks on its own, what it lets through, and how to
refuse it with simple commands: a checksum, a recorded commit, a branch read.

The `environments-terraform-in-automation` lab already practised the exit
codes of `plan -detailed-exitcode`, what a saved plan freezes and the state
lock. This lab builds on it.

The course works in `cours/depot`, a Git repository with two roots, `alpha`
and `beta`. The challenge is about `depot/`.

Related page: [Hand a reviewed plan over to an authorised apply](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/environnements/acheminer-plan-revu-jusqu-a-apply/).

## 🔧 Before you start

The lab relies on Terraform 1.17 and Git. Start it from your computer, if it is
not already started in the learning workspace (TUI):

```bash
dsoxlab run environments-reviewed-plan-handoff
```

You are in the challenge directory. Do not touch `depot/` during the course.

The roots read a sensitive variable in `secrets/` or `cours/secrets/`, outside
the repository, the way a CI injects a secret. These are **fake example
values**, starting with `EXEMPLE-`. They act as a witness: you must be able to
search for them everywhere without finding them.

Look at the history of the course repository:

```bash
git -C cours/depot log --oneline --all
```

```text
def91ed Essai d'un autre message
96c7011 Nouveau message d'accueil
c7ea588 Version de départ
```

`main` carries the new welcome message, not applied yet. The `essai` branch, a
contribution, carries another message. Your commit identifiers differ.

## 📚 1. Prepare a plan and its manifest

Move to the `alpha` root and save the plan. `-var-file` reads the sensitive
variable, `-out` stores the plan in a file:

```bash
cd cours/depot/envs/alpha
terraform plan -var-file=../../../secrets/alpha.tfvars -out=alpha.tfplan
```

The reviewer will read this file. To be able to prove later that it is still
the same one, write down its checksum, along with the lock file's, which fixes
the provider versions. `sha256sum` computes one checksum per file:

```bash
sha256sum alpha.tfplan .terraform.lock.hcl > alpha.manifeste
cat alpha.manifeste
```

```text
405404cf5a4c6be8a68a5bc0a6bcfa291bf07cc920d854eff6b42da1c87cae6a  alpha.tfplan
0863b1e5ac7ded77b81a77daeeb282685433f061f118e4a62e3ce039483ef3b4  .terraform.lock.hcl
```

The plan also comes from a precise commit. `git rev-parse HEAD` prints the
full identifier of the current commit; keep it aside:

```bash
git rev-parse HEAD > alpha.commit
```

Your checksums and commit differ. The plan, its manifest and its commit are
what goes to review.

## 📚 2. Get it reviewed

The reviewer reads the plan as text, without computing anything again:

```bash
terraform show alpha.tfplan
```

Excerpt:

```text
  # local_file.accueil must be replaced
-/+ resource "local_file" "accueil" {
      ~ content              = <<-EOT # forces replacement
          - bonjour
          + bonjour v2
            jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
        EOT

Plan: 1 to add, 0 to change, 1 to destroy.
```

The change reads clearly: the message goes from `bonjour` to `bonjour v2`. The
deployed file only holds the checksum of the token, never the token itself.

Question: will the deployed file be changed in place or replaced, and which
line of the plan says so?

**Answer:** replaced. The first line says so (`must be replaced`), and
`# forces replacement` names the attribute that requires it, `content`. The
summary confirms it: `1 to add, 0 to change, 1 to destroy`.

## 📚 3. Apply the reviewed plan, and only that one

The apply step checks the manifest first. `sha256sum -c` computes each
checksum again and compares it to the recorded one.

Predict: what does the check answer if the plan has disappeared? Put it aside
to see:

```bash
mv alpha.tfplan mis-de-cote.tfplan
sha256sum -c alpha.manifeste
echo $?
```

**Answer:**

```text
sha256sum: alpha.tfplan: No such file or directory
alpha.tfplan: FAILED open or read
.terraform.lock.hcl: OK
sha256sum: WARNING: 1 listed file could not be read
```

```text
1
```

`echo $?` prints the exit code of the previous command: 0 if it succeeded,
something else if it failed. A code other than 0: the step stops there. Put the plan back and check again:

```bash
mv mis-de-cote.tfplan alpha.tfplan
sha256sum -c alpha.manifeste
```

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

Now apply **the file**, not a new plan. A saved plan is applied without
confirmation, since it was already reviewed:

```bash
terraform apply alpha.tfplan
cat ../../../deploiement/alpha/accueil.txt
```

Excerpt:

```text
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

```text
bonjour v2
jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
```

A `terraform apply` without a file would compute a plan at apply time: it
would no longer be the one that was reviewed.

Predict: what does a second `terraform apply` of the same file do?

```bash
terraform apply alpha.tfplan
```

**Answer:**

```text
Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

The first apply moved the state forward. The plan was computed on the old
state: Terraform refuses to apply it a second time.

## 📚 4. Substitute the plan, the commit, the environment

Prepare a new change, reviewed, with its manifest and its commit. `-var` gives
a value to a variable on the command line:

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=relu -out=alpha.tfplan
sha256sum alpha.tfplan .terraform.lock.hcl > alpha.manifeste
git rev-parse HEAD > alpha.commit
```

**The substituted plan.** Someone replaces the file with another plan, after
the review:

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=intrus -out=alpha.tfplan
```

Predict: does the check notice?

```bash
sha256sum -c alpha.manifeste
```

**Answer:**

```text
alpha.tfplan: FAILED
.terraform.lock.hcl: OK
sha256sum: WARNING: 1 computed checksum did NOT match
```

Yes. Terraform itself would have applied it without a word: it is a valid
plan, computed on the current state. Only the checksum taken at review time
gives it away.

Your turn: put the reviewed plan and its manifest back, with the three
commands at the start of this step.

**The changed commit.** A commit lands on `main` after the review. Predict:
does the manifest notice it?

```bash
git commit --allow-empty -m "Commit arrivé après la revue"
sha256sum -c alpha.manifeste
```

**Answer:** no.

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

The plan did not move, but the repository is no longer at the commit that
produced it. `alpha.commit` is what tells. `cmp` compares two files; with `-`
instead of a name, it reads what the pipe sends it:

```bash
git rev-parse HEAD | cmp - alpha.commit
echo $?
```

```text
- alpha.commit differ: byte 1, line 1
```

```text
1
```

**The changed environment.** Prepare a plan for `beta`, then try to apply it
in `alpha`. `-chdir` makes Terraform work in another directory; the paths that
follow start from that directory:

```bash
terraform -chdir=../beta plan -var-file=../../../secrets/beta.tfvars -out=beta.tfplan
terraform apply ../beta/beta.tfplan
```

Predict before running the second command.

**Answer:**

```text
Error: Saved plan does not match the given state

The given plan file can not be applied because it was created from a
different state lineage.
```

Terraform refuses on its own. A plan carries the identity of the state it was
computed on, its `lineage`, and `alpha` and `beta` each have their own. This
refusal comes free; the two previous ones did not.

This refusal depends on the states. The apply step can also check for itself
which environment the artifacts were prepared for. Your turn: write `beta` into
the file `../beta/beta.environnement`, as the preparation of `beta` would. Then
write, from `alpha`, the check that refuses this file. `echo` writes a text,
`>` stores it in a file, and the `-x` option of `grep` only accepts the whole
line.

**Answer:**

```bash
echo beta > ../beta/beta.environnement
grep -x alpha ../beta/beta.environnement
echo $?
```

```text
1
```

The file says `beta`, not `alpha`: `grep` finds nothing and the check fails.

## 📚 5. An untrusted contribution

The `essai` branch is a contribution nobody reviewed. Its author prepares their
own plan, manifest and commit:

```bash
git switch essai
terraform plan -var-file=../../../secrets/alpha.tfvars -out=alpha.tfplan
sha256sum alpha.tfplan .terraform.lock.hcl > alpha.manifeste
git rev-parse HEAD > alpha.commit
```

Predict: do your two checks stop it?

```bash
sha256sum -c alpha.manifeste
git rev-parse HEAD | cmp - alpha.commit
echo $?
```

**Answer:** no. Everything matches, since everything comes from the same
person:

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

```text
0
```

The question "where does this plan come from?" is missing.
`git branch --show-current` prints the current branch. The same `grep -x` as
for the environment refuses anything that is not `main`:

```bash
git branch --show-current | grep -x main
echo $?
```

```text
1
```

What about the state lock? Look at the root:

```bash
ls -a
```

```text
.
..
.terraform
.terraform.lock.hcl
alpha.commit
alpha.manifeste
alpha.tfplan
main.tf
terraform.tfstate
terraform.tfstate.backup
```

No `.terraform.tfstate.lock.info`: the lock is free. It would have been free
during the apply of the contribution too. A lock prevents two writes at the
same time; it says nothing about what is written, or who writes it.

Go back to `main`:

```bash
git switch main
```

## 📚 6. A script that stops at the first refusal

So far, each check was typed by hand, followed by `echo $?`. In a pipeline,
they live in a script, and the plan travels in another directory than the
root. Store the plan and its manifest in `revue/`, next to `envs/`:

```bash
mkdir -p ../../revue
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=script -out=../../revue/alpha.tfplan
sha256sum ../../revue/alpha.tfplan .terraform.lock.hcl > ../../revue/alpha.manifeste
cat ../../revue/alpha.manifeste
```

```text
f6dfeb2defd319afe8e11ae11c0a25029fb7920e95b0f0c7c4904a3c92a71cf0  ../../revue/alpha.tfplan
0863b1e5ac7ded77b81a77daeeb282685433f061f118e4a62e3ce039483ef3b4  .terraform.lock.hcl
```

The manifest keeps the paths as you typed them. Predict: does the check pass
from `cours/depot`, two directories up?

```bash
cd ../..
sha256sum -c revue/alpha.manifeste
```

**Answer:** no, neither file is found.

```text
sha256sum: ../../revue/alpha.tfplan: No such file or directory
../../revue/alpha.tfplan: FAILED open or read
sha256sum: .terraform.lock.hcl: No such file or directory
.terraform.lock.hcl: FAILED open or read
sha256sum: WARNING: 2 listed files could not be read
```

The paths in the manifest start from the directory where it was written. The
check runs from that same directory. Go back there:

```bash
cd envs/alpha
```

Now write the `verifier` script in this directory, with your editor
(`nano verifier`). `set -eu` stops the script at the first command that fails.
Fill in the two lines marked `...`:

```bash
set -eu
# the plan and the lock file are the ones in the manifest
...
# we are on main
...
terraform apply ../../revue/alpha.tfplan
```

**Answer:**

```bash
set -eu
# the plan and the lock file are the ones in the manifest
sha256sum -c ../../revue/alpha.manifeste
# we are on main
git branch --show-current | grep -x main
terraform apply ../../revue/alpha.tfplan
```

Run it on the reviewed plan:

```bash
bash verifier
cat ../../../deploiement/alpha/accueil.txt
```

Excerpt:

```text
../../revue/alpha.tfplan: OK
.terraform.lock.hcl: OK
main
...
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

```text
script
jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
```

Someone now replaces the plan stored in `revue/`, after the review:

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=intrus -out=../../revue/alpha.tfplan
```

Predict: on which line does `verifier` stop, and does the deployed file
change?

```bash
bash verifier
echo $?
cat ../../../deploiement/alpha/accueil.txt
```

**Answer:** it stops on `sha256sum -c`, and nothing changes.

```text
../../revue/alpha.tfplan: FAILED
.terraform.lock.hcl: OK
sha256sum: WARNING: 1 computed checksum did NOT match
```

```text
1
```

```text
script
jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
```

`set -e` stopped the script on the first failing check. Neither the branch
check nor `terraform apply` ran.

The script does not pass `-var-file` to the apply: a saved plan already carries
the value of each variable, the sensitive one included. Predict: what does
Terraform do if you still give it another value?

```bash
terraform apply -var message=autre ../../revue/alpha.tfplan
```

**Answer:** it refuses.

```text
Error: Can't change variable when applying a saved plan

The variable message cannot be set using the -var and -var-file options when
applying a saved plan file, because a saved plan includes the variable values
that were set when it was created. The saved plan specifies "intrus" as the
value whereas during apply the value "autre" was set by a CLI argument. To
declare an ephemeral variable which is not saved in the plan file, use
ephemeral = true.
```

With exactly the plan's value, Terraform 1.17 accepts the option without a
word. So it cannot change anything about what is applied: when applying a saved
plan, you leave it out.

## 📚 7. Three protections, three questions

Each protection answers a different question. None answers all three.

**The state lock: two writes at the same time?** Prepare a plan:

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=double -out=alpha.tfplan
```

Open a second terminal. In the learning workspace, the "s Split the terminal"
button, above the lab's terminal, opens one below the first. Elsewhere, open
one on your computer. It does not necessarily open in the directory you are
in. In the **first** terminal, print the full path of the current directory:

```bash
pwd
```

In the **second** one, move to that directory: type `cd`, a space, then the
path printed.

In the **first** terminal, run an apply without a saved plan, which stops to
ask for confirmation. Do not answer yet:

```bash
terraform apply -var-file=../../../secrets/alpha.tfvars -var message=autre
```

While it waits, it holds the state lock. Predict: in the **second** terminal,
does the apply of the saved plan wait, fail or go through?

```bash
terraform apply alpha.tfplan
```

**Answer:** it fails at once. Excerpt:

```text
Error: Error acquiring the state lock

Error message: resource temporarily unavailable
```

Refused: another command holds the state. In the first terminal, answer `no`:

```text
Apply cancelled.
```

Run `terraform apply alpha.tfplan` again in the second terminal: this time, it
applies. The lock prevents two writes at the same time, and nothing more.

**Job exclusion: two steps on the same environment?** This setting does not
live on the computer, but in the forge that runs the jobs. GitHub Actions calls
it `concurrency`, GitLab CI `resource_group`: jobs of the same environment run
one after the other, and the second one only starts when the first one ends.
Question: how is it different from the state lock?

**Answer:** the lock only comes into play once Terraform runs, and only to
write: two jobs can each prepare a plan on the same state, and the second
apply will fail on `Saved plan is stale`. Exclusion prevents the second job
from starting before the first one ends.

**Approval: did someone say yes to this very plan?** The reviewer writes down
the checksum of the plan they approve, and the apply step requires that note.
Prepare a plan, then check the approval before the reviewer has given it:

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=approuve -out=alpha.tfplan
sha256sum -c alpha.approbation
```

```text
sha256sum: alpha.approbation: No such file or directory
```

Your turn: write the reviewer's approval into `alpha.approbation`, with a
single checksum, the plan's, then check it again.

**Answer:**

```bash
sha256sum alpha.tfplan > alpha.approbation
sha256sum -c alpha.approbation
```

```text
alpha.tfplan: OK
```

| Protection | It blocks | It lets through |
|---|---|---|
| State lock | two writes of the same state at the same time | a substituted plan, an unauthorised branch, a lone apply |
| Job exclusion | a second step on the same environment | a single step, whatever its plan |
| Approval | a plan nobody approved | an approved plan, applied from a wrong branch or another commit |

## 📚 8. Check that no witness value gets out

The witness value of `alpha` is `EXEMPLE-cours-alpha-51d0`. `grep -r` searches
for it in the whole directory:

```bash
grep -r EXEMPLE-cours-alpha-51d0 .
echo $?
```

```text
1
```

Not found. Now produce a review in JSON, as an automated review tool would. The
variable is marked `sensitive`. Predict: does `grep` find the value in
`revue.json`? `-l` only prints the names of the files found:

```bash
terraform show -json alpha.tfplan > revue.json
grep -r -l EXEMPLE-cours-alpha-51d0 .
```

**Answer:** yes.

```text
./revue.json
```

`terraform show -json` writes the values of the variables **in clear**,
including those marked `sensitive`. `terraform show` as text masks them.
Remove that file:

```bash
rm revue.json
```

The plan file also contains the value: it is a compressed archive, so `grep`
does not see it there, but it is there. A saved plan is protected like a
secret: you hand it over, you do not publish it.

## 📚 9. Clean up

Remove the course objects in each root. `apply -destroy` computes a plan that
removes everything the state manages; answer `yes`:

```bash
terraform apply -destroy -var-file=../../../secrets/alpha.tfvars
cd ../beta
terraform apply -destroy -var-file=../../../secrets/beta.tfvars
```

End of each output:

```text
Apply complete! Resources: 0 added, 0 changed, 1 destroyed.
```

Then remove the course directory. Git created read-only files in
`cours/depot/.git`: `-f` removes them too, without asking for a confirmation
for each one.

```bash
cd ../../../..
rm -rf cours
```

## 🎯 The challenge

Follow the statement (`dsoxlab challenge`). When you are done, run
`dsoxlab check environments-reviewed-plan-handoff`.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `FAILED` in `sha256sum -c` | the file changed since the checksum | review the new plan again |
| `FAILED open or read` | the file named in the manifest is missing | check the path, from the directory where you run the command |
| `Saved plan does not match the given state` | the plan comes from another state | apply it in the root that produced it |
| `Saved plan is stale` | the state changed since the plan | prepare and review a new plan |
| `Error acquiring the state lock` | another command writes the same state | wait for it to finish |
