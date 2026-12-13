# Terraform keeps a memory: the state

The lesson presents the three building blocks of a configuration: the provider,
the resource Terraform creates, and the data source it only reads. This course
shows you what the lesson does not: Terraform's memory, the state. You will
take it away to see what Terraform decides without it, link two resources,
damage a file by hand, read a file without managing it, and look for a
sensitive value in the state.

You work in a scratch directory in your home directory. The challenge is about
another configuration, which you will complete on your own at the end.

Related lesson: [Providers, resources and data sources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-terraform-overview
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. Check your Terraform version:

```bash
terraform version
```

```text
Terraform v1.17.3
on linux_amd64
```

The lab needs Terraform 1.15 or later. Create the scratch directory and move
into it:

```bash
mkdir -p ~/essai-memoire
cd ~/essai-memoire
```

## 📚 Exercise 1: run a command twice, then run Terraform twice

A command does what you ask every time you run it, without knowing what it
already did. Add the same server to a list twice:

```bash
echo "serveur web" >> serveurs.txt
echo "serveur web" >> serveurs.txt
wc -l serveurs.txt
```

```text
2 serveurs.txt
```

Two runs, two lines: the server is declared twice. Now write the same intent in
Terraform. Create a `main.tf` file with your editor (`nano main.tf`, for
example) and this content:

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "serveurs" {
  filename = "${path.module}/serveurs-tf.txt"
  content  = "serveur web\n"
}
```

`${path.module}` is the directory that holds `main.tf`, here
`~/essai-memoire`. The file is therefore created next to your configuration.

Install the provider. `terraform init` prints many lines. The `grep -E` keeps
only those that contain one of the words separated by `|`: `Installing`,
`Installed` or `successfully`. You will meet this filter throughout the
course, with other words.

```bash
terraform init -input=false | grep -E "Installing|Installed|successfully"
```

```text
- Installing hashicorp/local v2.9.1...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

You are going to run `terraform apply -auto-approve` twice in a row. The
`-auto-approve` option skips the confirmation question. `| tail -1` keeps only
the last line of the output, the summary. **Before you run it, predict** how many resources the first run adds, then the second, and how many
lines the file has at the end.

```bash
terraform apply -auto-approve | tail -1
terraform apply -auto-approve | tail -1
wc -l serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
1 serveurs-tf.txt
```

The first `apply` creates the file (`1 added`). The second does nothing
(`0 added`): Terraform knows the file already exists and matches the code.
Running again changes nothing when nothing has changed: this is idempotence.

## 📚 Exercise 2: take the memory away

How does Terraform know the file already exists? It does not scan your disk: it
reads `terraform.tfstate`, created by the first `apply`. Put that file aside:

```bash
mv terraform.tfstate ~/memoire-de-cote.tfstate
```

The `serveurs-tf.txt` file is still there. **Predict** what `terraform plan`
will propose, then run it:

```bash
terraform plan | grep -E "will be created|Plan:"
```

```text
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

Terraform proposes to create a file that exists. Without its state, it no
longer knows it already did it, and an `apply` now would overwrite the file.
Put the memory back with the reverse of the previous `mv`, then run
`terraform plan` again. You should read:

```text
Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

Remember this: you never delete a state, and you back it up like precious data.

## 📚 Exercise 3: link two resources

The lesson shows that a resource can read an attribute of another one. You are
going to add a random label and write it into the file. The `random` provider
offers the `random_id` resource, which draws a random value.

Change `main.tf` in two places:

1. in `required_providers`, add `random`, following the `local` model: source
   `hashicorp/random`, version `~> 3.6`;
2. add this resource:

   ```hcl
   resource "random_id" "etiquette" {
     byte_length = 4
   }
   ```

Run a plan without doing anything else:

```bash
terraform plan
```

```text
╷
│ Error: Inconsistent dependency lock file
│
│ The following dependency selections recorded in the lock file are
│ inconsistent with the current configuration:
│   - provider registry.terraform.io/hashicorp/random: required by this configuration but no version is selected
│
│ To update the locked dependency selections to match a changed
│ configuration, run:
│   terraform init -upgrade
╵
```

Read the message: which provider is missing, and which command installs a
provider? The message suggests `terraform init -upgrade`, which would also
upgrade `local`. To add a provider, a plain `terraform init` is enough: run the
install command from exercise 1 again.

```text
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Apply to create the label:

```bash
terraform apply -auto-approve | tail -1
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Which attributes does this resource expose? The state knows.
`terraform state show` displays everything Terraform remembers about a
resource:

```bash
terraform state show random_id.etiquette
```

```text
# random_id.etiquette:
resource "random_id" "etiquette" {
    b64_std     = "xpbrVg=="
    b64_url     = "xpbrVg"
    byte_length = 4
    dec         = "3331779414"
    hex         = "c696eb56"
    id          = "xpbrVg"
}
```

Your values differ, since they are drawn at random. The same value is written
in several forms. Find the attribute that gives it in hexadecimal: that is the
one you are going to write into the file.

Replace the `content` of the `local_file` with a line to complete:

```hcl
  content  = "serveur web ${???}\n"
```

The `???` stands for that attribute of the `random_id` resource named
`etiquette`. A reference is written `TYPE.NAME.ATTRIBUTE`. If the plan fails
with `Reference to undeclared resource`, the reference is misspelled: compare
it with the resource name. **Predict** what the plan announces for the file:

```bash
terraform plan | grep -E "will be|must be|Plan:"
```

```text
  # local_file.serveurs must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
```

The `local_file` is **replaced**, not changed: with this provider, changing the
content of a file destroys and recreates it. Apply, keeping the lines that
contain `complete`:

```bash
terraform apply -auto-approve | grep complete
cat serveurs-tf.txt
```

```text
local_file.serveurs: Destruction complete after 0s
local_file.serveurs: Creation complete after 0s [id=c122ed86537b1ca944893405497f82b08fc96e44]
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
serveur web c696eb56
```

The file now carries the label. The reference also created a link: the file
depends on the label. You will see that link at work in the next exercise.

## 📚 Exercise 4: drift does not lose the identity

A colleague in a hurry edits the file without going through Terraform:

```bash
echo "serveur base" >> serveurs-tf.txt
```

Write down the current label of the file. **Predict**: on the next plan, which
resource will be recreated? Will the label change?

```bash
terraform plan | grep -E "Refreshing|will be|must be|Plan:"
```

```text
random_id.etiquette: Refreshing state... [id=xpbrVg]
local_file.serveurs: Refreshing state... [id=c122ed86537b1ca944893405497f82b08fc96e44]
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

The `Refreshing state` lines show that Terraform reads every real object again
before planning. The `local` provider compares the file with the fingerprint
kept in the state (the `id` shown): they no longer match, so it proposes to
recreate the file. `random_id` does not appear in the plan: nothing touched it,
it keeps its value. Apply, then read the file again:

```bash
terraform apply -auto-approve | tail -1
cat serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
serveur web c696eb56
```

The line added by hand is gone, and the label is the same as before the drift.
The state kept the value drawn the first time: Terraform does not draw it again
on every `apply`.

Now do the opposite: ask Terraform to replace the label, without applying. The
`-replace=` option takes the address of a resource, here `random_id.etiquette`.
Build the `terraform plan` command with that option and the same `grep` as
above. **Predict** first: how many resources will be replaced?

```text
random_id.etiquette: Refreshing state... [id=xpbrVg]
local_file.serveurs: Refreshing state... [id=c122ed86537b1ca944893405497f82b08fc96e44]
  # local_file.serveurs must be replaced
  # random_id.etiquette will be replaced, as requested
Plan: 2 to add, 0 to change, 2 to destroy.
```

The command was `terraform plan -replace=random_id.etiquette`, followed by the
same `grep`. Two replacements for a single request: this is the link created in
exercise 3. The file depends on the label, so a new label means a new file. You
applied nothing, the label is still the one in the state.

## 📚 Exercise 5: read a file without managing it

A data source reads data that already exists, without creating or managing it.
Write the name of your team into a file:

```bash
echo "plateforme" > equipe.txt
```

Add at the end of `main.tf` a data source that reads this file, and an output
that displays its content. Fill the `???` with the path of the file, written
like the `filename` of the `local_file`:

```hcl
data "local_file" "equipe" {
  filename = ???
}

output "equipe" {
  value = chomp(data.local_file.equipe.content)
}
```

The `chomp` function removes the final newline that `echo` added. Apply and
read the output:

```bash
terraform apply -auto-approve | grep -E "Reading|Read complete|Apply complete"
terraform output equipe
```

```text
data.local_file.equipe: Reading...
data.local_file.equipe: Read complete after 0s [id=3ba270f891d5d198184111729e547e13df376d97]
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
"plateforme"
```

`0 added`: reading a data source does not count as a creation. Terraform reads
the file again on every plan and every `apply`, and keeps its content in the
state. Now list what the state holds:

```bash
terraform state list
```

```text
data.local_file.equipe
local_file.serveurs
random_id.etiquette
```

Three entries. Which one will Terraform never create or destroy? The `data.`
prefix answers: it is data that is read, not a managed resource. `equipe.txt`
is read, never managed: no managed resource claims it.

Compare with the text files of the directory:

```bash
ls *.txt
```

```text
equipe.txt  serveurs-tf.txt  serveurs.txt
```

**Question**: which file, created by you, appears nowhere in the state? It is
`serveurs.txt`, the one from exercise 1. No block declares it, neither
`resource` nor `data`: Terraform does not know it exists.

## 📚 Exercise 6: a sensitive output stays in clear text in the state

Create a `sorties.tf` file with an output that builds a token from the label.
The `???` takes the value that hides an output on screen:

```hcl
output "jeton" {
  value     = "jeton-${random_id.etiquette.hex}"
  sensitive = ???
}
```

Apply. After an `apply`, Terraform displays the outputs, and `tail -1` keeps the
last one:

```bash
terraform apply -auto-approve | tail -1
```

```text
jeton = <sensitive>
```

Now list all the outputs:

```bash
terraform output
```

```text
equipe = "plateforme"
jeton = <sensitive>
```

The screen hides the token, after `apply` as in the list of outputs.
**Predict**: what does `terraform output jeton` give, when you name the output?
Then look for the token in the state. The `-c` option of `grep` counts the
matching lines:

```bash
terraform output jeton
grep -c "jeton-" terraform.tfstate
```

```text
"jeton-c696eb56"
1
```

Naming the output displays the value in clear text, and `grep` finds it in
`terraform.tfstate`. `sensitive` controls the display, not the storage: the
state holds secrets in clear text. One more reason to protect it, and never to
commit it.

## 🧹 Clean up

Everything you created lives in the scratch directory: local files and their
state. Removing the directory is therefore enough. With a real provider (a
cloud, a hypervisor), you run `terraform destroy` first: removing the state
would leave the machines running, with nothing left to find them.

```bash
cd ~
rm -rf ~/essai-memoire
ls essai-memoire
```

```text
ls: cannot access 'essai-memoire': No such file or directory
```

The directory is gone. Then leave the lab session and reset the lab.
`dsoxlab reset` copies the challenge starting files back into
`challenge/work`. It asks you to confirm: answer `y`.

```bash
exit
dsoxlab reset getting-started-terraform-overview
dsoxlab check getting-started-terraform-overview
```

```text
╭─ Result: getting-started-terraform-overview ─╮
│  0 / 100 pts                                 │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests             │
╰──────────────────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: complete a configuration that generates a
name, writes it into a report, reads a file without managing it, and prove from
the state that Terraform remembers what it created.

```bash
dsoxlab run getting-started-terraform-overview
dsoxlab challenge getting-started-terraform-overview
```
