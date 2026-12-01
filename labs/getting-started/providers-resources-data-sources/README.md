# What a data source reads, and when it reads it

The lesson presents the three basic blocks: the provider, the resource that
creates, the data source that reads. This course shows you when the read
happens. You will see a data source fail as early as `plan`, a value that is
read and already known next to a generated value that is not known yet, and a
file being read that moves the plan without being touched by `destroy`.

You work in a scratch directory in your home directory, with a `consignes.txt`
file, a `random_pet` and a `terraform_data`. The challenge is about another file
and other blocks, which you will write on your own at the end.

Related lesson: [Providers, resources and data sources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-providers-resources-data-sources
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/local` 2.9.1 and `hashicorp/random` 3.9.1 providers.

## 📖 Exercise 1: a data source reads during the plan

Declare two providers and a `local_file` data source that reads a
`consignes.txt` file. That file does not exist yet:

```bash
mkdir -p ~/essai-data && cd ~/essai-data
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

data "local_file" "consignes" {
  filename = "${path.module}/consignes.txt"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform plan
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
data.local_file.consignes: Reading...

Planning failed. Terraform encountered an error while generating this plan.


Error: Read local file data source error

  with data.local_file.consignes,
  on main.tf line 14, in data "local_file" "consignes":
  14: data "local_file" "consignes" {

The file at given path cannot be read.

+Original Error: open ./consignes.txt: no such file or directory
```

The `plan` fails, before any `apply`. A data source is read during the plan:
the object it points to must already exist. It never creates it, even when it is
missing. Create the file by hand, and run again:

```bash
echo "porte nord" > consignes.txt
terraform plan | tail -2
```

```text
Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

The read succeeds, and the plan offers nothing: a data source on its own creates
no object.

## ⏳ Exercise 2: what is known at plan time, what is only known afterwards

Add a randomly picked name, and a poster that combines that name with the
content that was read:

```bash
cat >> main.tf <<'EOF'

resource "random_pet" "mascotte" {
  length = 1
}

resource "terraform_data" "affiche" {
  input = "${random_pet.mascotte.id} : ${trimspace(data.local_file.consignes.content)}"
}

output "affiche" {
  value = terraform_data.affiche.output
}
EOF
terraform plan | grep -E "data.local_file|^  # |id +=|input +=|affiche +="
```

```text
data.local_file.consignes: Reading...
data.local_file.consignes: Read complete after 0s [id=5f2c7a86a7a41db8055cba73d2b4d3dec94d3260]
  # random_pet.mascotte will be created
      + id        = (known after apply)
  # terraform_data.affiche will be created
      + id     = (known after apply)
      + input  = (known after apply)
  + affiche = (known after apply)
```

The data source is read during the plan (`Read complete`): its content is
known. The name will only exist once the `random_pet` is created: `(known after
apply)`. The poster depends on both, so it stays unknown until `apply`. Apply:

```bash
terraform apply -auto-approve | grep -E "Apply complete|^affiche"
terraform state list
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
affiche = "squid : porte nord"
data.local_file.consignes
random_pet.mascotte
terraform_data.affiche
```

`2 added`: only the two resources are created. The data source is in the state
too, with the `data.` prefix, but Terraform did not create it. Your name will
differ, it is picked at random.

## 🔁 Exercise 3: change the file being read, then destroy everything

Change the content of `consignes.txt` without touching the code:

```bash
echo "porte sud" > consignes.txt
terraform plan | grep -E "^  # |input +=|^Plan:"
terraform apply -auto-approve | grep -E "Apply complete|^affiche"
```

```text
  # terraform_data.affiche will be updated in-place
      ~ input  = "squid : porte nord" -> "squid : porte sud"
Plan: 0 to add, 1 to change, 0 to destroy.
Apply complete! Resources: 0 added, 1 changed, 0 destroyed.
affiche = "squid : porte sud"
```

The code did not change, and yet the plan offers an update. The data source is
read again on every plan, and what depends on it follows. A plan that moves "by
itself" often has this cause: some data being read changed elsewhere. Now
destroy everything Terraform manages:

```bash
terraform destroy -auto-approve | tail -1
cat consignes.txt; terraform state list | wc -l
```

```text
Destroy complete! Resources: 2 destroyed.
porte sud
0
```

`2 destroyed`: the two resources. `consignes.txt` is still there, with its
content, and the state is empty. Terraform only destroys what it created.

## 🧹 Clean up

Remove the scratch directory. The last command counts the scratch directories
left:

```bash
cd ~
rm -rf ~/essai-data; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-providers-resources-data-sources
dsoxlab check getting-started-providers-resources-data-sources
```

```text
╭─ Result: getting-started-providers-resources-data-sources ─╮
│  0 / 100 pts                                               │
│  ░░░░░░░░░░░░░░░░░░░░  0/7 tests                           │
╰────────────────────────────────────────────────────────────╯
```

0 out of 7: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: declare three providers, decide for each block
whether it creates or reads, and link the blocks with references.

```bash
dsoxlab run getting-started-providers-resources-data-sources
dsoxlab challenge getting-started-providers-resources-data-sources
```
