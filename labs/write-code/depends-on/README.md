# Read the graph, see the parallelism, measure the cost of a depends_on

The lesson sets the criterion: a resource that uses data from upstream
references it, and `depends_on` is only for a dependency no reference can
express. It also says that a needless `depends_on` makes the plan more
conservative. This course makes you see those three facts: read the graph
Terraform builds, watch two resources run in parallel then in order, and
measure what an extra `depends_on` costs in a plan.

You work in a scratch directory in your home directory, with a network, a
server, two copies and a web page. The challenge is about a delivery whose
dependencies you will sort out on your own, at the end.

Related lesson: [depends_on in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/depends-on/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-depends-on
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/local` 2.9.1 provider.

## 🕸️ Exercise 1: read the dependency graph

Declare three `terraform_data` resources, built into Terraform. The server
quotes the network output, the backup quotes nothing:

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
terraform init -input=false | grep successfully
terraform graph | grep -- '->'
```

```text
Terraform has been successfully initialized!
  "terraform_data.serveur" -> "terraform_data.reseau";
```

`terraform graph` writes the graph in DOT format, which Graphviz can draw. Each
line with an arrow is a dependency: the server (`serveur`) waits for the network
(`reseau`). The reference `terraform_data.reseau.output` was enough to create
that link. The backup (`sauvegarde`) has no arrow, so Terraform creates it in
parallel with the other two.

Add a `depends_on` to the backup, then read the graph again:

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "reseau" {
  input = "10.0.0.0/24"
}

resource "terraform_data" "serveur" {
  input = "rattache a ${terraform_data.reseau.output}"
}

resource "terraform_data" "sauvegarde" {
  input      = "quotidienne"
  depends_on = [terraform_data.serveur]
}
EOF
terraform graph | grep -- '->'
```

```text
  "terraform_data.sauvegarde" -> "terraform_data.serveur";
  "terraform_data.serveur" -> "terraform_data.reseau";
```

One more arrow. In the graph, a reference and a `depends_on` give the same
link. The difference shows elsewhere, in exercise 3.

## ⏱️ Exercise 2: in parallel, then in order

Two resources write to a log at the start and at the end of their work, with a
two-second pause in between:

```bash
cat > journal.tf <<'EOF'
resource "terraform_data" "copie_a" {
  provisioner "local-exec" {
    command = "echo debut-a >> journal.txt; sleep 2; echo fin-a >> journal.txt"
  }
}

resource "terraform_data" "copie_b" {
  provisioner "local-exec" {
    command = "echo debut-b >> journal.txt; sleep 2; echo fin-b >> journal.txt"
  }
}
EOF
terraform apply -auto-approve -input=false | grep -E "^Apply"
head -2 journal.txt | cut -d- -f1
```

```text
Apply complete! Resources: 5 added, 0 changed, 0 destroyed.
debut
debut
```

The 5 resources are the three from exercise 1 and the two copies. The first two
lines of the log are two `debut` (start): both copies started before either one
finished. With no link between them, Terraform runs them at the same time. The
order between `debut-a` and `debut-b` changes from one run to the next, which
is why the command only shows the first word.

Now link `copie_b` to `copie_a` with a reference. `triggers_replace` replaces
`copie_b` when the quoted value changes, which runs its provisioner again.
Empty the log and replace `copie_a`:

```bash
sed -i "/copie_b/a\\  triggers_replace = terraform_data.copie_a.id" journal.tf; grep -A1 copie_b journal.tf
rm journal.txt; terraform apply -auto-approve -input=false -replace=terraform_data.copie_a | grep -E "^Apply"
cat journal.txt
```

```text
resource "terraform_data" "copie_b" {
  triggers_replace = terraform_data.copie_a.id
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
debut-a
fin-a
debut-b
fin-b
```

`copie_b` only starts once `copie_a` has finished (`fin`). A reference does not
only wait for the value to be known: it waits for upstream to finish being
applied. The new `id` of `copie_a` replaced `copie_b` in the same apply, hence
the 2 replaced resources.

## 💸 Exercise 3: what an extra depends_on costs

A web page is generated from a template read by a data source. A deployment
(`deploiement`) carries the application version number. The data source
declares a `depends_on` on that deployment, although it uses none of its data:

```bash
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
echo "<h1>Accueil</h1>" > gabarit.html
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | grep -E "^Apply"
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

Move to version 1.1. The template does not change:

```bash
terraform plan -input=false -var version_app=1.1 | grep -E "^  # |^Plan"
```

```text
  # data.local_file.gabarit will be read during apply
  # (depends on a resource or a module with changes pending)
  # local_file.page must be replaced
  # terraform_data.deploiement will be updated in-place
Plan: 1 to add, 1 to change, 1 to destroy.
```

The deployment changes, so Terraform defers reading the template until the
apply. The page content becomes unknown at plan time, and Terraform plans to
replace the page. The file will still be identical. Remove the `depends_on` and
run the same plan again:

```bash
sed -i '/depends_on = \[terraform_data.deploiement\]/d' page.tf; grep -c depends_on page.tf
terraform plan -input=false -var version_app=1.1 | grep -E "^  # |^Plan"
```

```text
0
  # terraform_data.deploiement will be updated in-place
Plan: 0 to add, 1 to change, 0 to destroy.
```

Only the deployment changes. The template is read at plan time, the page stays
in place. On real infrastructure, the page would be a machine or a database: a
`depends_on` without a reason can replace a resource every time its neighbour
changes.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-ordre; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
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
