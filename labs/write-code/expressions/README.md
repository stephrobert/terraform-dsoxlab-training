# Generate text, predict a conversion, read named values

The lesson presents expressions: references, types and conversions, `null`,
operators and values unknown at plan time. This course makes you practise three
gestures it does not detail: generate a text file with the `%{ for }` and
`%{ if }` directives, predict when Terraform converts a value from one type to
another, and read the named values `path.module`, `path.root` and
`terraform.workspace`.

You work in scratch directories in your home directory, with a generated
`[upstream]` configuration and a `sonde` module, without any provider. The
challenge is about other expressions, which you will write on your own at the
end.

Related lesson: [Expressions in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/expressions-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-expressions
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2 and jq 1.7.

## 📝 Exercise 1: generate a file with directives

A heredoc (`<<EOT` ... `EOT`) writes text over several lines. Inside it,
`%{ for }` repeats lines and `%{ if }` picks one. Generate a configuration block
from a list of sites:

```bash
mkdir -p ~/essai-gabarit && cd ~/essai-gabarit
cat > main.tf <<'EOF'
variable "sites" {
  type    = list(string)
  default = ["lyon", "nantes", "lille"]
}

variable "maintenance" {
  type    = bool
  default = false
}

output "config" {
  value = <<EOT
[upstream]
%{ for s in var.sites ~}
server ${s}.interne:8080
%{ endfor ~}
%{ if var.maintenance ~}
mode = maintenance
%{ else ~}
mode = normal
%{ endif ~}
EOT
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve > /dev/null; terraform output -raw config
```

```text
Terraform has been successfully initialized!
[upstream]
server lyon.interne:8080
server nantes.interne:8080
server lille.interne:8080
mode = normal
```

One `server` line per site, and the mode picked by the variable. Change the
variable:

```bash
terraform apply -auto-approve -var maintenance=true > /dev/null; terraform output -raw config
```

```text
[upstream]
server lyon.interne:8080
server nantes.interne:8080
server lille.interne:8080
mode = maintenance
```

The `~` before the closing brace removes the line break that follows the
directive. Remove it on the `for` line, to see what it does:

```bash
sed -i 's/^%{ for s in var.sites ~}/%{ for s in var.sites }/' main.tf
terraform apply -auto-approve > /dev/null; terraform output -raw config
```

```text
[upstream]

server lyon.interne:8080

server nantes.interne:8080

server lille.interne:8080
mode = normal
```

Without the `~`, the directive's line break stays in the text on every loop
turn. Hence the empty lines. For a file another program will read, these lines
can be enough to make it invalid.

## 🧮 Exercise 2: when Terraform converts a value

Terraform converts a value on its own when an operation expects another type.
Test it in the console, which needs no configuration:

```bash
echo '"5" + 1' | terraform console
echo '"cinq" + 1' | terraform console
```

```text
6

Error: Invalid operand

  on <console-input> line 1:
  (source code not available)

Unsuitable value for left operand: a number is required.

```

`+` expects numbers. The string `"5"` converts, `"cinq"` cannot. The same logic
applies to collections. A bracketed list that mixes types is actually a tuple:

```bash
echo 'type(["a", 1, true])' | terraform console
echo 'tolist(["a", 1, true])' | terraform console
```

```text
tuple([
    string,
    number,
    bool,
])
tolist([
  "a",
  "1",
  "true",
])
```

A tuple accepts one type per position. A list accepts a single type for all its
elements. To go from one to the other, Terraform looks for a common type: here
`string`, and `1` becomes `"1"`. Without a common type, it refuses:

```bash
echo 'tolist(["a", {nom = "b"}])' | terraform console
```

```text

Error: Invalid function argument

  on <console-input> line 1:
  (source code not available)

Invalid value for "v" parameter: cannot convert tuple to list of any single
type.

```

The same conversion applies when you pass a tuple to a variable typed
`list(string)`: it succeeds or fails depending on what the tuple holds.

## 📍 Exercise 3: path.module, path.root and terraform.workspace

Create a `sonde` module that shows both paths as seen from inside, and a root
that shows its own:

```bash
mkdir -p ~/essai-chemins/modules/sonde && cd ~/essai-chemins
cat > modules/sonde/main.tf <<'EOF'
output "chemins" {
  value = {
    module = path.module
    root   = path.root
  }
}
EOF
cat > main.tf <<'EOF'
module "sonde" {
  source = "./modules/sonde"
}

output "racine" {
  value = {
    module    = path.module
    workspace = terraform.workspace
  }
}

output "dans_le_module" {
  value = module.sonde.chemins
}
EOF
terraform init -input=false | grep -E "sonde in|successfully"
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
- sonde in modules/sonde
Terraform has been successfully initialized!
Outputs:

dans_le_module = {
  "module" = "modules/sonde"
  "root" = "."
}
racine = {
  "module" = "."
  "workspace" = "default"
}
```

`path.module` is the directory of the module where the expression is written.
`path.root` is always the root. A module that reads a file shipped with it must
therefore use `path.module`, otherwise it looks for the file in the caller's
project. `terraform.workspace` gives the current workspace. Create another one:

```bash
terraform workspace new recette | head -1
terraform apply -auto-approve > /dev/null; terraform output -json racine | jq -r .workspace
terraform workspace list
```

```text
Created and switched to workspace "recette"!
recette
  default
* recette
```

The same configuration now reads `recette`. This is what lets a name or a size
vary with the workspace.

## 🧹 Clean up

Everything these exercises created lives in the two scratch directories,
workspaces included. Remove them. The last command counts the scratch
directories left:

```bash
cd ~
rm -rf ~/essai-gabarit ~/essai-chemins; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-expressions
dsoxlab check write-code-expressions
```

```text
╭─ Result: write-code-expressions ──╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests  │
╰───────────────────────────────────╯
```

0 out of 6: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: make an argument optional without writing an
empty string, reference a resource, predict the result of a comparison between
types, and respect operator precedence.

```bash
dsoxlab run write-code-expressions
dsoxlab challenge write-code-expressions
```
