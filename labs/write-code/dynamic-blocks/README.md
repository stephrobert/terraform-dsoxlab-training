# Generate source blocks, rename the iterator, read a label error

The lesson presents the `dynamic` block: its label, its `for_each`, its
`content`, the filter that belongs in the `for_each`, `iterator`, the `key` trap
on a set, nesting and the meta-argument wall. This course makes you generate
the files of an archive from a map, rename the iteration variable, see what
`key` is worth on a set, and read the error produced by a label that matches no
block.

You work in a scratch directory in your home directory, with the
`hashicorp/archive` provider. The challenge is about a cloud-init
configuration, which you will generate on your own, at the end.

Related lesson: [Dynamic blocks](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/blocs-dynamiques/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-dynamic-blocks
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2, the
`hashicorp/archive` 2.8.1 provider and jq 1.7.

## 📦 Exercise 1: one source block per file

The `archive_file` data source builds a zip. Each file in the zip is a `source`
block. Generate these blocks from a name → content map:

```bash
mkdir -p ~/essai-dynamiques && cd ~/essai-dynamiques
cat > main.tf <<'EOF'
variable "fichiers" {
  type = map(string)
  default = {
    "LISEZMOI.txt" = "Paquet de configuration\n"
    "app.conf"     = "port=8080\n"
    "logs.conf"    = "niveau=info\n"
  }
}

data "archive_file" "paquet" {
  type        = "zip"
  output_path = "${path.module}/paquet.zip"

  dynamic "source" {
    for_each = var.fichiers
    content {
      filename = source.key
      content  = source.value
    }
  }
}

output "contenu_du_zip" {
  value = [for s in data.archive_file.paquet.source : s.filename]
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform apply -auto-approve -input=false | sed -n '/^Outputs:/,$p'
```

```text
- Installed hashicorp/archive v2.8.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Outputs:

contenu_du_zip = [
  "LISEZMOI.txt",
  "logs.conf",
  "app.conf",
]
```

Three entries, three `source` blocks. The iteration variable is named after the
label, `source`, hence `source.key` and `source.value`. The files do not come
out in key order. The provider schema tells you why:

```bash
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/archive"].data_source_schemas.archive_file.block.block_types.source.nesting_mode'
```

```text
set
```

The provider stores these blocks in a set, which has no order. Do not rely on
the order of generated blocks when the schema says `set`. The number of blocks,
on the other hand, follows the variable:

```bash
terraform apply -auto-approve -input=false -var 'fichiers={"app.conf"="port=9090\n"}' | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

contenu_du_zip = [
  "app.conf",
]
```

One entry, one block. Now rename the iteration variable with `iterator`, and
replace `source.` with `f.` in the `content`:

```bash
sed -i -e 's/for_each = var.fichiers/for_each = var.fichiers\n    iterator = f/' -e 's/filename = source.key/filename = f.key/' -e 's/content  = source.value/content  = f.value/' main.tf
sed -n '/dynamic/,/^  }/p' main.tf
terraform apply -auto-approve -input=false | grep -E "^(Apply|Error)"
terraform output -json contenu_du_zip
```

```text
  dynamic "source" {
    for_each = var.fichiers
    iterator = f
    content {
      filename = f.key
      content  = f.value
    }
  }
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
["LISEZMOI.txt","logs.conf","app.conf"]
```

The result is the same. `iterator` becomes essential when two nested `dynamic`
blocks share the same label: without it, both iteration variables would have
the same name.

## 🔁 Exercise 2: key on a set

Now generate an archive of notes from a set of days:

```bash
cat > notes.tf <<'EOF'
data "archive_file" "notes" {
  type        = "zip"
  output_path = "${path.module}/notes.zip"

  dynamic "source" {
    for_each = toset(["lundi", "mardi"])
    content {
      filename = "${source.key}.txt"
      content  = "note du ${source.value}"
    }
  }
}

output "notes" {
  value = { for s in data.archive_file.notes.source : s.filename => s.content }
}
EOF
terraform apply -auto-approve -input=false | sed -n '/^notes/,$p'
```

```text
notes = {
  "lundi.txt" = "note du lundi"
  "mardi.txt" = "note du mardi"
}
```

On a set, `source.key` and `source.value` hold the same string. It works, but
`key` suggests a separate key that does not exist. Keep `key` for maps, where
the key carries its own information, and write `source.value` on a set.

## 🧱 Exercise 3: a label that matches no block

The label of a `dynamic` must be the exact name of a block in the schema. Make
a typo, `sources` instead of `source`:

```bash
cat > erreur.tf <<'EOF'
data "archive_file" "faute" {
  type        = "zip"
  output_path = "${path.module}/faute.zip"

  dynamic "sources" {
    for_each = var.fichiers
    content {
      filename = sources.key
      content  = sources.value
    }
  }
}
EOF
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
Error: Unsupported block type

  on erreur.tf line 5, in data "archive_file" "faute":
   5:   dynamic "sources" {

Blocks of type "sources" are not expected here.
```

The message does not mention `dynamic`: it says a `sources` block has no
business here, as if you had written it by hand. It is the same message for a
typo, for a block this provider does not expose, or for a meta-argument. When
it shows up on a `dynamic`, compare the label with the resource schema. Remove
the faulty file:

```bash
rm erreur.tf
terraform plan -input=false 2>&1 | grep -E "^(Error|No changes)"
```

```text
No changes. Your infrastructure matches the configuration.
```

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-dynamiques; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-dynamic-blocks
dsoxlab check write-code-dynamic-blocks
```

```text
╭─ Result: write-code-dynamic-blocks ─╮
│  0 / 100 pts                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests    │
╰─────────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: generate the parts of a cloud-init
configuration from a variable, keep literal what never varies, and get out of a
dead end on a block that `dynamic` cannot produce.

```bash
dsoxlab run write-code-dynamic-blocks
dsoxlab challenge write-code-dynamic-blocks
```
