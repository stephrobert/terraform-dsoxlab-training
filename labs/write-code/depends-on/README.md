# Reference or depends_on: read the graph, fix an order, measure an excess

The lesson sets the criterion: a resource that uses data from the upstream
references it, and `depends_on` is only for a dependency no reference can
express. This course makes you apply that criterion both ways. You will replace
a hard-coded path with a reference, fix an order no reference can express, make
a data source wait, and measure what one `depends_on` too many costs in a plan.

The examples keep French names, the same as the French course, so the outputs
below are the ones you will see. You work in two scratch directories in your
home directory, with a network, a note, a workshop and a web page. The
challenge is about a delivery whose dependencies you will sort out on your own,
at the end.

Related lesson: [depends_on in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/depends-on/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-depends-on
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The examples use `terraform_data` and the `local` provider, which
only create files on your disk.

## 🕸️ Exercise 1: read the dependency graph

`terraform graph` shows the links Terraform found between blocks. It is the
most direct way to check an order. Declare three resources: the server quotes
the network's output, the backup quotes nothing.

```bash
mkdir -p ~/essai-ordre && cd ~/essai-ordre
cat > main.tf <<'EOF'
resource "terraform_data" "reseau" {
  input = "10.0.0.0/24"
}

resource "terraform_data" "serveur" {
  input = "rattache a ${terraform_data.reseau.output}"
}

resource "terraform_data" "sauvegarde" {
  input = "quotidienne"
}
EOF
terraform init -input=false
terraform graph | grep -- '->'
```

```text
  "terraform_data.serveur" -> "terraform_data.reseau";
```

The graph is in DOT format. Each line with an arrow is a dependency: the server
waits for the network. The reference `terraform_data.reseau.output` was enough
to create that link. The backup has no arrow: Terraform creates it at the same
time as the others.

Now make the backup come after the server, with a `depends_on`. The backup uses
no data from the server: add the line `depends_on = [___]` to its block, with
the server's address. How many arrows do you expect? Run
`terraform graph | grep -- '->'` again.

<details>
<summary>The line and the graph</summary>

The line is `depends_on = [terraform_data.serveur]`.

```text
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

One more arrow. In the graph, a reference and a `depends_on` give the same
link. The difference shows in exercise 5.

</details>

## ✏️ Exercise 2: a hard-coded path creates no link

A provisioner command is text. If it hard-codes a file name, Terraform does not
see that it needs the resource that creates that file. Add a note and a
resource that archives it:

```bash
cat > note.tf <<'EOF'
resource "local_file" "note" {
  filename = "${path.module}/note.txt"
  content  = "a relire lundi"
}

resource "terraform_data" "archive" {
  provisioner "local-exec" {
    command = "cp note.txt archive.txt"
  }
}
EOF
terraform init -input=false
terraform graph | grep -- '->'
```

```text
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

No arrow between `archive` and `note`: both would be created at the same time,
and `cp` could look for `note.txt` before it exists. In `note.tf`, replace
`note.txt` in the command with a reference to the note's file name. A reference
inside a string is written `${...}`, and the attribute that holds a
`local_file`'s path is `filename`. Read the graph again, then apply:

```bash
terraform graph | grep -- '->'
terraform apply -auto-approve -input=false
```

<details>
<summary>The command, the graph and the apply</summary>

The command becomes `"cp ${local_file.note.filename} archive.txt"`.

```text
  "terraform_data.archive" -> "local_file.note";
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

In the apply, the note is created before the archive, and the command that runs
holds the real path:

```text
local_file.note: Creation complete after 0s [id=2c2b8f83575fe354d0daadec3349a4476544cb43]
terraform_data.archive: Creating...
terraform_data.archive (local-exec): Executing: ["/bin/sh" "-c" "cp ./note.txt archive.txt"]
Apply complete! Resources: 5 added, 0 changed, 0 destroyed.
```

The 5 resources are the three from exercise 1, the note and the archive.

</details>

## 🚧 Exercise 3: an order no reference can express

Sometimes the upstream provides no useful data: it only prepares a directory or
a file, as a side effect. Nothing can be referenced then. In a second scratch
directory, a workshop takes two seconds to open and writes its status. An
inventory copies that status:

```bash
mkdir -p ~/essai-atelier && cd ~/essai-atelier
cat > main.tf <<'EOF'
resource "terraform_data" "atelier" {
  provisioner "local-exec" {
    command = "mkdir -p atelier && sleep 2 && echo ouvert > atelier/etat.txt"
  }
}

resource "terraform_data" "inventaire" {
  provisioner "local-exec" {
    command = "cp atelier/etat.txt inventaire.txt"
  }
}
EOF
terraform init -input=false
terraform apply -auto-approve -input=false
```

Read the end of the output. Which resource failed, and why?

```text
terraform_data.inventaire (local-exec): cp: cannot stat 'atelier/etat.txt': No such file or directory
terraform_data.atelier: Creation complete after 2s [id=152175bb-0bcd-cbf9-b08e-e44b672450ff]

│ Error: local-exec provisioner error
│
│   with terraform_data.inventaire,
│   on main.tf line 8, in resource "terraform_data" "inventaire":
│    8:   provisioner "local-exec" {
│
│ Error running command 'cp atelier/etat.txt inventaire.txt': exit status 1.
│ Output: cp: cannot stat 'atelier/etat.txt': No such file or directory
```

<details>
<summary>The answer</summary>

The inventory ran `cp` while the workshop was still waiting its two seconds:
nothing linked them, so Terraform started them together. The workshop exposes
no data that would hold that path, so no reference can express the link. This
is the case for `depends_on`.

</details>

Add a `depends_on` towards the workshop in the inventory's block, then apply
again. Read the line about the inventory in the plan:

```text
  # terraform_data.inventaire is tainted, so must be replaced
```

A resource whose provisioner failed stays in the state, marked `tainted`:
Terraform replaces it on the next run. To see the full order, delete the files
and rebuild both resources:

```bash
rm -rf atelier inventaire.txt
terraform apply -auto-approve -input=false -replace=terraform_data.atelier -replace=terraform_data.inventaire
```

```text
terraform_data.atelier: Creating...
terraform_data.atelier: Creation complete after 2s [id=975ef70e-8c61-a11b-b1c1-2fcf35e6cc35]
terraform_data.inventaire: Creating...
terraform_data.inventaire: Creation complete after 0s [id=126f4a79-47bf-b283-3a37-6f143bd30bb8]
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

The inventory only starts once the workshop is done. Your IDs will differ.

## 📖 Exercise 4: a data source that reads a literal path

A data source is read at plan time. If it reads a file that Terraform will
create during the apply, it looks for it too early. Create `lecture.tf`:

```hcl
data "local_file" "etat" {
  filename = "${path.module}/atelier/etat.txt"
}

output "etat" {
  value = data.local_file.etat.content
}
```

The data source comes from the `local` provider: run `terraform init
-input=false` again. Then delete the files and rebuild the workshop:

```bash
rm -rf atelier inventaire.txt
terraform apply -auto-approve -input=false -replace=terraform_data.atelier
```

```text
│ Error: Read local file data source error
│
│   with data.local_file.etat,
│   on lecture.tf line 1, in data "local_file" "etat":
│    1: data "local_file" "etat" {
│
│ The file at given path cannot be read.
│
│ +Original Error: open ./atelier/etat.txt: no such file or directory
```

The plan fails before creating anything: the file does not exist yet when the
data source reads it. Its path is hard-coded, so nothing tells Terraform to wait
for the workshop. Add the missing `depends_on` to the data source, then run
exactly the same command again.

<details>
<summary>The line and the output</summary>

The line is `depends_on = [terraform_data.atelier]`.

```text
  # data.local_file.etat will be read during apply
terraform_data.atelier: Creation complete after 2s [id=f5d2c0cf-3244-64d6-0032-5e601eef46fb]
data.local_file.etat: Reading...
data.local_file.etat: Read complete after 0s [id=2f427b0ef03228acef8c8aa0b157cb61ad545be3]
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.

Outputs:

etat = <<EOT
ouvert
EOT
```

The workshop has to be rebuilt, so Terraform postpones the read to the apply,
after it. With no change pending on the workshop, the data source would be read
at plan time, as usual.

</details>

Add a second output to `lecture.tf`, `taille_etat`, set to the length of the
content read. The `length()` function gives the length of a string. Apply: the
output must show `taille_etat = 7`, that is `ouvert` and its line break.

The configuration is now stable. A CI pipeline checks that with
`-detailed-exitcode`, which returns 0 when there is nothing to do and 2 when
changes remain. Predict the code, then run:

```bash
terraform plan -input=false -detailed-exitcode
echo $?
```

```text
No changes. Your infrastructure matches the configuration.
0
```

## 💸 Exercise 5: what one depends_on too many costs

The `depends_on` of exercise 4 was needed. This one is not. A web page is
generated from a template read by a data source. A deployment carries the
application's version number, and the data source declares a `depends_on`
towards it, although it uses none of its data and the template already exists:

```bash
echo "<h1>Accueil</h1>" > gabarit.html
cat > page.tf <<'EOF'
variable "version_app" {
  type    = string
  default = "1.0"
}

resource "terraform_data" "deploiement" {
  input = var.version_app
}

data "local_file" "gabarit" {
  filename   = "${path.module}/gabarit.html"
  depends_on = [terraform_data.deploiement]
}

resource "local_file" "page" {
  filename = "${path.module}/page.html"
  content  = data.local_file.gabarit.content
}
EOF
terraform apply -auto-approve -input=false
```

The last line:

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Move to version 1.1. The template does not change. Before running the plan,
predict: how many resources will be replaced?

```bash
terraform plan -input=false -var version_app=1.1
```

In the output, read the lines that start with `#` and the `Plan:` line.

```text
  # data.local_file.gabarit will be read during apply
  # (depends on a resource or a module with changes pending)
  # local_file.page must be replaced
  # terraform_data.deploiement will be updated in-place
Plan: 1 to add, 1 to change, 1 to destroy.
```

The deployment changes, so Terraform postpones reading the template to the
apply, as in exercise 4. The page's content becomes unknown at plan time, and
Terraform plans to replace it, although the file will be identical. Remove the
`depends_on` line from `page.tf` and run the same plan again: which lines
disappear?

<details>
<summary>The answer</summary>

```text
  # terraform_data.deploiement will be updated in-place
Plan: 0 to add, 1 to change, 0 to destroy.
```

Only the deployment changes. The template is read at plan time, the page stays
in place. On a real infrastructure, the page would be a machine or a database:
a `depends_on` without a reason can get a resource replaced every time its
neighbour changes.

</details>

## 🧹 Cleanup

Everything these exercises created is in the two scratch directories. Delete
them, then count the scratch directories left:

```bash
cd ~
rm -rf ~/essai-ordre ~/essai-atelier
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
dsoxlab reset write-code-depends-on
dsoxlab check write-code-depends-on
```

```text
╭── Result: write-code-depends-on ──╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: in a delivery that fails, remove the
`depends_on` that duplicates a reference, and add the ones no reference can
replace.

```bash
dsoxlab run write-code-depends-on
dsoxlab challenge write-code-depends-on
```
