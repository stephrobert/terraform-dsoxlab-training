# Read a family of files, refuse non-conforming data, read another state

The lesson explains what a data source is, when Terraform reads it, and which
meta-arguments it accepts. This course makes you practise three of these uses:
read every file in a directory with `for_each`, make the plan fail when the
data read has the wrong format, and read the outputs of another project with
`terraform_remote_state`, while seeing what this access opens up.

You work in scratch directories in your home directory, with on-call files, a
`seuils.json` file and two small projects, `essai-socle` and `essai-appli`. The
challenge is about another file and about when data sources are read, which you
will handle on your own at the end.

Related lesson: [Data sources in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/data-sources/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-data-sources
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/local` provider 2.9.1.

## 🔁 Exercise 1: read every file in a directory

Create three on-call files, one per team, and a data source that reads them
all. `fileset` lists the files that match the pattern, and `for_each` creates
one read per file:

```bash
mkdir -p ~/essai-lectures/equipes && cd ~/essai-lectures
echo "Alice" > equipes/reseau.txt
echo "Bruno" > equipes/stockage.txt
echo "Chloé" > equipes/securite.txt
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
  for_each = fileset(path.module, "equipes/*.txt")
  filename = "${path.module}/${each.value}"
}

output "responsables" {
  value = { for chemin, f in data.local_file.astreinte : trimsuffix(basename(chemin), ".txt") => trimspace(f.content) }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
terraform state list
```

```text
Terraform has been successfully initialized!
Outputs:

responsables = {
  "reseau" = "Alice"
  "securite" = "Chloé"
  "stockage" = "Bruno"
}
data.local_file.astreinte["equipes/reseau.txt"]
data.local_file.astreinte["equipes/securite.txt"]
data.local_file.astreinte["equipes/stockage.txt"]
```

Each file becomes an instance of the data source, addressed by its path. Add a
team, without touching the code:

```bash
echo "David" > equipes/base.txt
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

responsables = {
  "base" = "David"
  "reseau" = "Alice"
  "securite" = "Chloé"
  "stockage" = "Bruno"
}
```

The new file is read at the next plan. The list of reads follows the content of
the directory, not the code.

## ✅ Exercise 2: refuse badly formed data

Add a data source that reads a `seuils.json` file, with a `postcondition`: the
content must be JSON with a `cpu_max` key. First write a file with the wrong
key:

```bash
cat >> main.tf <<'EOF'

data "local_file" "seuils" {
  filename = "${path.module}/seuils.json"

  lifecycle {
    postcondition {
      condition     = can(jsondecode(self.content).cpu_max)
      error_message = "seuils.json doit être du JSON avec une clé cpu_max."
    }
  }
}

output "cpu_max" {
  value = jsondecode(data.local_file.seuils.content).cpu_max
}
EOF
echo '{"cpu": 80}' > seuils.json
terraform plan 2>&1 | sed -n '/^Planning failed/,$p'
```

```text
Planning failed. Terraform encountered an error while generating this plan.


Error: Resource postcondition failed

  on main.tf line 24, in data "local_file" "seuils":
  24:       condition     = can(jsondecode(self.content).cpu_max)
    ├────────────────
    │ self.content is "{\"cpu\": 80}\n"

seuils.json doit être du JSON avec une clé cpu_max.
```

The plan fails right after the read. In a `postcondition`, `self` stands for
what was just read, and Terraform shows its value under the condition. `can()`
returns `false` instead of an error when the key is missing. Without this
condition, the error would have shown up in the output, with a less clear
message. Fix the file:

```bash
echo '{"cpu_max": 80}' > seuils.json
terraform apply -auto-approve | sed -n '/^Outputs:/,$p' | grep cpu_max
```

```text
cpu_max = 80
```

## 🛰️ Exercise 3: read the outputs of another project

Create a first project, `essai-socle`, that publishes a subnet and a password
marked sensitive:

```bash
mkdir -p ~/essai-socle && cd ~/essai-socle
cat > main.tf <<'EOF'
output "sous_reseau" {
  value = "10.20.0.0/24"
}

output "mot_de_passe_admin" {
  value     = "Socle-2026!"
  sensitive = true
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -4
```

```text
Terraform has been successfully initialized!
Outputs:

mot_de_passe_admin = <sensitive>
sous_reseau = "10.20.0.0/24"
```

A second project, `essai-appli`, reads the state of the base project with
`terraform_remote_state`. The `local` backend points to a state file on disk.
In a team, it would be a bucket or HCP Terraform:

```bash
mkdir -p ~/essai-appli && cd ~/essai-appli
cat > main.tf <<'EOF'
data "terraform_remote_state" "socle" {
  backend = "local"

  config = {
    path = "${path.module}/../essai-socle/terraform.tfstate"
  }
}

output "reseau_du_socle" {
  value = data.terraform_remote_state.socle.outputs.sous_reseau
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

reseau_du_socle = "10.20.0.0/24"
```

The application gets the subnet without copying it. Yet it only asked for that
one value. Look at what else it can read:

```bash
echo 'data.terraform_remote_state.socle.outputs.mot_de_passe_admin' | terraform console
```

```text
"Socle-2026!"
```

The base project's password shows in clear text inside the application
project. Reading the outputs of a state means having access to that state. To
share a single value without opening the rest, the lesson recommends a
dedicated store, such as Vault or SSM Parameter Store.

## 🧹 Clean up

Everything these exercises created lives in the three scratch directories.
Remove them. The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-lectures ~/essai-socle ~/essai-appli; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-data-sources
dsoxlab check write-code-data-sources
```

```text
╭─ Result: write-code-data-sources ──╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/11 tests  │
╰────────────────────────────────────╯
```

0 out of 11: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: write three data sources, one read at plan
time, another deferred to apply by a reference, the third by a `depends_on`,
and prove each read moment in the plan JSON.

```bash
dsoxlab run write-code-data-sources
dsoxlab challenge write-code-data-sources
```
