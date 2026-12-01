# Read an output from a script, and what sensitive really hides

The lesson presents the arguments of an `output` block, how sensitivity
propagates, `nonsensitive()` and `precondition`. This course takes the other
side: the one who reads the outputs. You will see how a script gets a value
without quotes, what `sensitive` hides and what it leaves readable, and why a
module's output does not show up at the root on its own.

You work in scratch directories in your home directory, with the outputs
`nom_projet`, `adresses`, `jeton` and `contact`, without any provider. The
challenge is about other outputs, which you will write on your own at the end.

Related lesson: [Outputs in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/outputs-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-outputs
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

## 📤 Exercise 1: get an output in a script

Declare a string and a map as outputs:

```bash
mkdir -p ~/essai-outputs && cd ~/essai-outputs
cat > main.tf <<'EOF'
locals {
  serveurs = {
    web = "10.0.0.11"
    api = "10.0.0.12"
  }
}

output "nom_projet" {
  value = "vitrine"
}

output "adresses" {
  value = local.serveurs
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

adresses = {
  "api" = "10.0.0.12"
  "web" = "10.0.0.11"
}
nom_projet = "vitrine"
```

Read a single output, first as is, then with `-raw` inside a shell command:

```bash
terraform output nom_projet
echo "projet=$(terraform output -raw nom_projet)"
```

```text
"vitrine"
projet=vitrine
```

Without an option, Terraform shows the value in HCL syntax, quotes included. A
script that copies it into a file name or a URL would keep those quotes. `-raw`
returns the bare string. Try it on the map:

```bash
terraform output -raw adresses
```

```text

Error: Unsupported value for raw output

The -raw option only supports strings, numbers, and boolean values, but
output value "adresses" is object.

Use the -json option for machine-readable representations of output values
that have complex types.
```

`-raw` can only return a simple value. For a map, a list or an object, go
through `-json` and `jq`:

```bash
terraform output -json adresses | jq -r .api
```

```text
10.0.0.12
```

## 🔐 Exercise 2: what sensitive hides, and what it leaves readable

Add a sensitive variable and the output that exposes it:

```bash
cat >> main.tf <<'EOF'

variable "jeton" {
  type      = string
  sensitive = true
  default   = "tk-4f9a2c"
}

output "jeton" {
  value     = var.jeton
  sensitive = true
}
EOF
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

adresses = {
  "api" = "10.0.0.12"
  "web" = "10.0.0.11"
}
jeton = <sensitive>
nom_projet = "vitrine"
```

In the list of outputs, the token is hidden. Now ask for it by name, then in
JSON, then in the state:

```bash
terraform output jeton
terraform output -json | jq -c .jeton
jq .outputs.jeton.value terraform.tfstate
```

```text
"tk-4f9a2c"
{"sensitive":true,"type":"string","value":"tk-4f9a2c"}
"tk-4f9a2c"
```

All three commands return the token in clear text. `sensitive` stops a secret
from showing by accident in a plan, an apply or a CI log. It does not protect
against someone who asks for the value, nor against reading the state. The
state is protected separately: encrypted storage and restricted access.

## 🔗 Exercise 3: a module's output

Write an `annuaire` module that declares an output, and call it from the root:

```bash
mkdir -p ~/essai-module/modules/annuaire && cd ~/essai-module
cat > modules/annuaire/main.tf <<'EOF'
output "contact" {
  value = "ops@exemple.test"
}
EOF
cat > main.tf <<'EOF'
module "annuaire" {
  source = "./modules/annuaire"
}
EOF
terraform init -input=false | grep -E "annuaire in|successfully"
terraform apply -auto-approve | tail -1
terraform output
```

```text
- annuaire in modules/annuaire
Terraform has been successfully initialized!
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Warning: No outputs found

The state file either has no outputs defined, or all the defined outputs are
empty. Please define an output in your configuration with the `output`
keyword and run `terraform refresh` for it to become available. If you are
using interpolation, please verify the interpolated value is not empty. You
can use the `terraform console` command to assist.
```

`terraform output` only lists the root's outputs. Yet the module's output
exists: the root can read it under the name `module.annuaire.contact`.
`terraform console` evaluates an expression without applying anything:

```bash
echo "module.annuaire.contact" | terraform console
```

```text
"ops@exemple.test"
```

To make it visible as an output of the project, the root must expose it again
in an output of its own:

```bash
cat >> main.tf <<'EOF'

output "contact" {
  value = module.annuaire.contact
}
EOF
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

contact = "ops@exemple.test"
```

A module's outputs are its interface towards the caller. Only the root's
outputs leave the project, towards you, a script or another project.

## 🧹 Clean up

Everything these exercises created lives in the two scratch directories. Remove
them. The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-outputs ~/essai-module; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-outputs
dsoxlab check write-code-outputs
```

```text
╭─── Result: write-code-outputs ────╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 out of 8: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: expose a secret without displaying it,
constrain the type of an output, publish a fingerprint without ever publishing
the secret, and block an output until a condition is met.

```bash
dsoxlab run write-code-outputs
dsoxlab challenge write-code-outputs
```
