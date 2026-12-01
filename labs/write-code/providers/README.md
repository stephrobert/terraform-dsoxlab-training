# Where a provider comes from, and which configuration serves a resource

The lesson explains the source address, the difference between local name and
alias, and how a configuration is passed to a module. This course makes you see
what Terraform does with each of them. You will see the address it fills in
when the source is missing, the configuration it picks when the local name does
not match the resource type, and the error it returns when a module expects a
configuration that is not passed to it.

You work in scratch directories in your home directory, with the
`hashicorp/local` provider and the files `memo.txt`, `original.txt` and
`double.txt`. The challenge is about another provider and other resources,
which you will handle on your own at the end.

Related lesson: [Providers in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/providers-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-providers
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
`hashicorp/local` provider 2.9.1 and jq 1.7.

## 📍 Exercise 1: the address Terraform fills in

Declare a provider under the local name `fichier`, without a `source`:

```bash
mkdir -p ~/essai-providers && cd ~/essai-providers
cat > main.tf <<'EOF'
terraform {
  required_providers {
    fichier = {
      version = "~> 2.5"
    }
  }
}
EOF
terraform init -input=false
```

```text
Initializing the backend...

Initializing provider plugins...
- Finding hashicorp/fichier versions matching "~> 2.5"...

Error: Failed to query available provider packages

Could not retrieve the list of available versions for provider
hashicorp/fichier: provider registry registry.terraform.io does not have a
provider named registry.terraform.io/hashicorp/fichier

All modules should specify their required_providers so that external
consumers will get the correct providers when using a module. To see which
modules are currently depending on hashicorp/fichier, run the following
command:
    terraform providers
```

Without a `source`, Terraform builds the address from the local name: it adds
the public registry `registry.terraform.io` and the `hashicorp` namespace.
`hashicorp/fichier` does not exist, so `init` fails. This fill-in only works by
luck, when the local name happens to match a HashiCorp provider. Write the
source:

```bash
cat > main.tf <<'EOF'
terraform {
  required_providers {
    fichier = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}
EOF
terraform init -input=false | grep -E "Finding|Installed|successfully"
terraform version -json | jq .provider_selections
```

```text
- Finding hashicorp/local versions matching "~> 2.5"...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
{
  "registry.terraform.io/hashicorp/local": "2.9.1"
}
```

`provider_selections` gives the full address, registry included, and the
selected version. It answers the question "which provider does this project
really use?".

## 🏷️ Exercise 2: a local name that does not match the type

Add a `local_file` resource. Its prefix is `local`, while the provider is
declared under the name `fichier`:

```bash
cat >> main.tf <<'EOF'

resource "local_file" "memo" {
  filename = "${path.module}/memo.txt"
  content  = "relire le plan\n"
}
EOF
terraform plan -out=essai.tfplan | grep -E "Warning|^Plan:|implicitly|resource name"
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
Warning: Duplicate required provider
Provider "registry.terraform.io/hashicorp/local" was implicitly required via
Either the local name in required_providers must match the resource name, or
{"adresse":"local_file.memo","config":"local"}
```

The plan goes through, with a warning. Terraform attaches the resource by its
prefix: it creates an implicit provider with the local name `local`, and
ignores your `fichier`. The JSON confirms it with `"config":"local"`. Attach
the resource explicitly:

```bash
cat > main.tf <<'EOF'
terraform {
  required_providers {
    fichier = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "memo" {
  provider = fichier

  filename = "${path.module}/memo.txt"
  content  = "relire le plan\n"
}
EOF
terraform plan -out=essai.tfplan | grep -E "Warning|^Plan:"
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
terraform apply essai.tfplan | tail -1
cat memo.txt
```

```text
Plan: 1 to add, 0 to change, 0 to destroy.
{"adresse":"local_file.memo","config":"fichier"}
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
relire le plan
```

The warning is gone and the resource points to `fichier`. With a local name
that differs from the type, every resource needs this `provider =`. That is why
the local name is usually kept equal to the type.

## 📦 Exercise 3: pass a configuration to a module

Write an `archive` module that writes two files. The second one must go through
an extra configuration, which the module declares it expects with
`configuration_aliases`. The root defines an aliased configuration `secours`,
but does not pass it to the module yet:

```bash
mkdir -p ~/essai-modules/modules/archive && cd ~/essai-modules
cat > modules/archive/main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source                = "hashicorp/local"
      version               = ">= 2.5"
      configuration_aliases = [local.copie]
    }
  }
}

resource "local_file" "original" {
  filename = "${path.root}/original.txt"
  content  = "version 1\n"
}

resource "local_file" "double" {
  provider = local.copie
  filename = "${path.root}/double.txt"
  content  = "version 1\n"
}
EOF
cat > main.tf <<'EOF'
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

provider "local" {}

provider "local" {
  alias = "secours"
}

module "archive" {
  source = "./modules/archive"
}
EOF
terraform init -input=false
```

```text
Initializing the backend...

Initializing modules...
- archive in modules/archive

Error: Missing required provider configuration

  on main.tf line 16:
  16: module "archive" {

The child module requires an additional configuration for provider
hashicorp/local, with the local name "local.copie".

Refer to the module's documentation to understand the intended purpose of
this additional provider configuration, and then add an entry for local.copie
in the "providers" meta-argument in the module block to choose which provider
configuration the module should use for that purpose.
```

The module inherits the default configuration on its own, but not an aliased
one. Terraform refuses as early as `init`, and the message names the missing
entry. Pass both configurations with `providers`:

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

provider "local" {}

provider "local" {
  alias = "secours"
}

module "archive" {
  source = "./modules/archive"

  providers = {
    local       = local
    local.copie = local.secours
  }
}
EOF
terraform init -input=false | grep -E "archive in|successfully"
terraform plan -out=essai.tfplan | grep -E "^  # |^Plan:"
```

```text
- archive in modules/archive
Terraform has been successfully initialized!
  # module.archive.local_file.double will be created
  # module.archive.local_file.original will be created
Plan: 2 to add, 0 to change, 0 to destroy.
```

The name `copie` only exists inside the module. The root decides which
configuration stands behind it. The plan JSON shows the result:

```bash
terraform show -json essai.tfplan | jq -c '.configuration.root_module.module_calls.archive.module.resources[] | {adresse: .address, config: .provider_config_key}'
terraform apply essai.tfplan | tail -1
ls *.txt
```

```text
{"adresse":"local_file.double","config":"local.secours"}
{"adresse":"local_file.original","config":"local"}
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
double.txt
original.txt
```

`double` uses `local.secours`, the root's configuration, and not a name of the
module's own. To send it elsewhere, you change `providers` in the root, without
touching the module.

## 🧹 Clean up

Everything these exercises created lives in the two scratch directories: the
files, the state and the downloaded providers. Remove them. The last command
counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-providers ~/essai-modules; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-providers
dsoxlab check write-code-providers
```

```text
╭── Result: write-code-providers ───╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/5 tests  │
╰───────────────────────────────────╯
```

0 out of 5: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: write an explicit source, add a second
configuration of the same provider, and attach the right resource to it. The
tests check it in the plan JSON, as you just did.

```bash
dsoxlab run write-code-providers
dsoxlab challenge write-code-providers
```
