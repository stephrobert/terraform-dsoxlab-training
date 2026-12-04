# Terraform keeps a memory: the state

The lesson presents the three building blocks of a configuration: the
provider, the resource Terraform creates, and the data source it only reads.
This course makes you see what Terraform keeps of each one in its memory, the
state. You compare a script and Terraform run twice, you take the memory away to
see what Terraform decides without it, you edit a file by hand, you look for a
sensitive value in the state, then you read a file without managing it.

You work in a scratch directory in your home directory, with a file named
`serveurs-tf.txt`. The challenge is about another configuration, which you will
complete on your own at the end.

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
Terraform v1.17.2
on linux_amd64
```

The outputs in this course were captured on 1 and 4 December 2026 with
Terraform 1.17.2 and the `hashicorp/local` provider 2.9.1. With another version,
a message may look slightly different.

## 📜 Exercise 1: run a script twice, then run Terraform twice

A script does what it is told every time it runs, without knowing what it has
already done. Write a script that adds a server to a list, and run it twice:

```bash
mkdir -p ~/essai-memoire && cd ~/essai-memoire
cat > script.sh <<'EOF'
#!/bin/sh
echo "serveur web" >> serveurs.txt
EOF
sh script.sh; sh script.sh; wc -l serveurs.txt
```

```text
2 serveurs.txt
```

Two runs, two lines: the server is declared twice. Now write the same intent in
Terraform, in a `main.tf` file:

```bash
cat > main.tf <<'EOF'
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
EOF
terraform init -input=false | grep -E "Installing|Installed|successfully"
```

```text
- Installing hashicorp/local v2.9.1...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Apply twice in a row:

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
(`0 added`): Terraform knows the file already exists and matches the code. The
file keeps a single line. This is the idempotence the lesson talks about.

## 🧠 Exercise 2: take the memory away, and Terraform wants to recreate everything

How does Terraform know the file already exists? It does not scan your disk: it
reads `terraform.tfstate`, written by the first `apply`. Move that file aside,
then ask for a plan:

```bash
mv terraform.tfstate ~/memoire-de-cote.tfstate
ls serveurs-tf.txt
terraform plan | grep -E "will be created|^Plan:"
```

```text
serveurs-tf.txt
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

`serveurs-tf.txt` is still there, and yet Terraform offers to create it.
Without a state, it no longer knows it already did. An `apply` at this point
would overwrite the existing file. Put the memory back:

```bash
mv ~/memoire-de-cote.tfstate terraform.tfstate
terraform plan | tail -3
```

```text

Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

With its state, Terraform finds the file again and offers nothing. Remember
this: you never delete a state, and you back it up like valuable data.

## 🔍 Exercise 3: a manual change is detected

Now change the file without going through Terraform, as a colleague in a hurry
would. Then ask for a plan:

```bash
echo "serveur base" >> serveurs-tf.txt
terraform plan | grep -E "Refreshing|will be created|^Plan:"
```

```text
local_file.serveurs: Refreshing state... [id=e2d02c5d2e7969e543c19199005103b4cef156f9]
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

The `Refreshing state` line shows that Terraform reads the real object again
before planning. The `local` provider compares the file content with the
checksum kept in the state (the `id` shown). They no longer match: the file is
not the one Terraform wrote, so it offers to recreate it. Apply, then look at
the file:

```bash
terraform apply -auto-approve | tail -1
cat serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
serveur web
```

The line added by hand is gone. Terraform brings reality back in line with the
code: the code is the reference, not the last manual change.

## 🙈 Exercise 4: a sensitive output stays in clear text in the state

Add an output marked `sensitive`, which builds a token from the file `id`:

```bash
cat > sorties.tf <<'EOF'
output "jeton" {
  value     = "jeton-${local_file.serveurs.id}"
  sensitive = true
}
EOF
terraform apply -auto-approve | tail -3
terraform output
```

```text
Outputs:

jeton = <sensitive>
jeton = <sensitive>
```

The screen hides the value, after `apply` as well as with `terraform output`.
Ask for it explicitly, then look for it in the state:

```bash
terraform output -raw jeton; echo
grep -c "jeton-" terraform.tfstate
```

```text
jeton-e2d02c5d2e7969e543c19199005103b4cef156f9
1
```

`-raw` prints the value in clear text, and `grep` finds it in
`terraform.tfstate`. `sensitive` controls the display, not the storage: the
state holds secrets in clear text. One more reason to protect it, and never to
commit it.

## 📖 Exercise 5: read a file without managing it

A data source reads an object that already exists. Terraform uses it, but does
not create it and will not destroy it. In a second scratch directory, write a
file by hand, then a configuration that reads it and copies its content into a
managed file:

```bash
mkdir -p ~/essai-lecture && cd ~/essai-lecture
echo "Nadia, poste 4412" > astreinte.txt
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

data "local_file" "astreinte" {
  filename = "${path.module}/astreinte.txt"
}

resource "local_file" "affiche" {
  filename = "${path.module}/affiche.txt"
  content  = "Ce soir, appelez : ${data.local_file.astreinte.content}"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve | grep -E "Reading|Read complete|Creating|Creation|Apply complete"
cat affiche.txt
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
data.local_file.astreinte: Reading...
data.local_file.astreinte: Read complete after 0s [id=8807653e8416fda5aa10803236dcd29a98952f08]
local_file.affiche: Creating...
local_file.affiche: Creation complete after 0s [id=965e4b602afefdbe7a7ffec624f3f936e3e41616]
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
Ce soir, appelez : Nadia, poste 4412
```

Two blocks, but only one object created (`1 added`). For the data source,
Terraform prints `Reading` and `Read complete`, never `Creating`. Now look at
how the state files the two:

```bash
terraform state list
terraform show -json | jq -r '.values.root_module.resources[] | "\(.mode)  \(.address)"'
```

```text
data.local_file.astreinte
local_file.affiche
data  data.local_file.astreinte
managed  local_file.affiche
```

The state keeps both, but not in the same role. The `mode` field separates
them: `managed` for what Terraform created and will have to destroy, `data` for
what it only read. The data source address also starts with `data.`.
`astreinte.txt` does not belong to Terraform: a `destroy` would leave it in
place.

## 🧹 Clean up

Destroy what Terraform created in the first directory, then remove both
scratch directories. The second one only holds local files: removing it is
enough. The last command counts the scratch directories left:

```bash
cd ~/essai-memoire
terraform destroy -auto-approve | tail -1
cd ~
rm -rf ~/essai-memoire ~/essai-lecture; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
Destroy complete! Resources: 1 destroyed.
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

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
