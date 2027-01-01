# Where a provider comes from, and which configuration serves a resource

The lesson explains the source address, the difference between local name and
alias, and how a configuration is passed to a module. This course makes you
write each of them and read what Terraform does with it. You will see the
address it fills in when the source is missing, the configuration it picks when
the local name does not match the type, the error it returns for two
configurations without an alias, and the one it returns when a module expects a
configuration it is not given.

The examples keep French names, the same as the French course. You work in
three scratch directories in your home directory, with the `hashicorp/local`
provider and text files. The challenge is about another provider and other
resources, which you will handle on your own, at the end.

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

## 📍 Exercise 1: the address Terraform fills in

Declare a provider under the local name `fichier`, without `source`:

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
```

Without `source`, Terraform builds the address from the local name: it adds
the public registry `registry.terraform.io` and the `hashicorp` namespace.
`hashicorp/fichier` does not exist, so `init` fails. This fill-in only works by
luck, when the local name happens to match a HashiCorp provider.

Open `main.tf` and add, above `version`, the `source` line that designates the
`local` provider published by HashiCorp. A source is written
`<namespace>/<type>`. Before running again, predict the full address Terraform
will show:

```bash
terraform init -input=false
terraform version -json | jq .provider_selections
```

<details>
<summary>The line and the output</summary>

The line is `source  = "hashicorp/local"`. The lines to read:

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
really use?". Your version number may be newer.

</details>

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
terraform plan -out=essai.tfplan
```

The plan goes through, with a warning:

```text
Warning: Duplicate required provider
```

The plan JSON tells which configuration serves each resource, in the
`provider_config_key` field:

```bash
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
```

```text
{"adresse":"local_file.memo","config":"local"}
```

Terraform attaches the resource by its prefix. It creates an implicit provider
with the local name `local`, and ignores your `fichier`. To choose a resource's
configuration, you add the `provider` meta-argument, which takes a local name
without quotes. Add it as the first line of the `memo` block, run the plan again
and read the JSON again. What do you expect in `config`?

<details>
<summary>The line and the output</summary>

The line is `provider = fichier`.

```text
Plan: 1 to add, 0 to change, 0 to destroy.
{"adresse":"local_file.memo","config":"fichier"}
```

The warning is gone and the resource points to `fichier`. With a local name
different from the type, every resource needs this `provider =`. That is why
the local name usually stays equal to the type.

</details>

Apply the plan:

```bash
terraform apply essai.tfplan
cat memo.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
relire le plan
```

## 🔀 Exercise 3: two configurations of the same provider

The same provider can serve twice, for example on two regions of a cloud.
Each configuration is a `provider` block. Declare two for `local`, and two
files, a log and its copy:

```bash
mkdir -p ~/essai-alias && cd ~/essai-alias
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

provider "local" {}

resource "local_file" "journal" {
  filename = "${path.module}/journal.txt"
  content  = "entree du jour\n"
}

resource "local_file" "copie" {
  filename = "${path.module}/copie.txt"
  content  = "entree du jour\n"
}
EOF
terraform init -input=false
```

Terraform refuses before installing anything. It shows the same error twice:

```text
Error: Duplicate provider configuration

  on main.tf line 12:
  12: provider "local" {}

A default (non-aliased) provider configuration for "local" was already given
at main.tf:10,1-17. If multiple configurations are required, set the "alias"
argument for alternative configurations.
```

A provider has only one default configuration. Any other one must carry a name,
the `alias` argument. In the second `provider` block, add an alias named
`sauvegarde`, then run `init` again and read the configurations the plan
declares:

```bash
terraform init -input=false
terraform plan -out=essai.tfplan
terraform show -json essai.tfplan | jq '.configuration.provider_config'
```

<details>
<summary>The block and the output</summary>

```hcl
provider "local" {
  alias = "sauvegarde"
}
```

```text
{
  "local": {
    "name": "local",
    "full_name": "registry.terraform.io/hashicorp/local",
    "version_constraint": "~> 2.5"
  },
  "local.sauvegarde": {
    "name": "local",
    "full_name": "registry.terraform.io/hashicorp/local",
    "alias": "sauvegarde",
    "version_constraint": "~> 2.5"
  }
}
```

Two configurations of the same provider: the second one's key is
`<local name>.<alias>`, and it carries its `alias`.

</details>

Which configuration serves the copy, in your view? Check:

```bash
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
```

```text
{"adresse":"local_file.copie","config":"local"}
{"adresse":"local_file.journal","config":"local"}
```

Declaring an alias is not enough: a resource stays on the default
configuration until it designates the other one. Attach `local_file.copie` to
the `sauvegarde` configuration with the meta-argument from exercise 2. This
time, the value is the key you just read. Run the plan again and read the keys
again, then apply and check that nothing is left to do:

```bash
terraform plan -out=essai.tfplan
terraform show -json essai.tfplan | jq -c '.configuration.root_module.resources[] | {adresse: .address, config: .provider_config_key}'
terraform apply essai.tfplan
terraform plan -detailed-exitcode
echo $?
```

<details>
<summary>The line and the output</summary>

The line is `provider = local.sauvegarde`. The lines to read:

```text
{"adresse":"local_file.copie","config":"local.sauvegarde"}
{"adresse":"local_file.journal","config":"local"}
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
No changes. Your infrastructure matches the configuration.
0
```

The log stays on the default configuration, the copy goes through
`sauvegarde`. The 0 code from `-detailed-exitcode` says there is nothing left
to do.

</details>

## 📦 Exercise 4: pass a configuration to a module

A module inherits the default configuration on its own, but not an aliased
configuration. Write an `archive` module that writes two files. The second one
must go through an additional configuration, which the module declares it
expects with `configuration_aliases`. The root defines an aliased configuration
`secours`, but does not pass it to the module yet:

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

The message names the missing entry. In the `module` block, under `source`,
add this block and fill in the second line's value with the key of the root's
aliased configuration:

```hcl
  providers = {
    local       = local
    local.copie = ___
  }
```

On the left, the name the module expects. On the right, the root configuration
that fills it. Run `init` again, then the plan:

```bash
terraform init -input=false
terraform plan -out=essai.tfplan
terraform show -json essai.tfplan | jq -c '.configuration.root_module.module_calls.archive.module.resources[] | {adresse: .address, config: .provider_config_key}'
```

<details>
<summary>The value and the output</summary>

The line is `local.copie = local.secours`.

```text
{"adresse":"local_file.double","config":"local.secours"}
{"adresse":"local_file.original","config":"local"}
```

`double` uses `local.secours`, the root's configuration. The name `copie` only
exists inside the module: to send `double` elsewhere, you change `providers` in
the root, without touching the module.

</details>

Apply, then list the files created:

```bash
terraform apply essai.tfplan
ls *.txt
```

```text
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
double.txt
original.txt
```

## 🧹 Cleanup

Everything these exercises created is in the three scratch directories: the
files, the state and the downloaded providers. Delete them, then count the
scratch directories left:

```bash
cd ~
rm -rf ~/essai-providers ~/essai-alias ~/essai-modules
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
