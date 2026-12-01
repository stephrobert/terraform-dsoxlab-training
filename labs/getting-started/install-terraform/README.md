# What `terraform init` installs, and what the lock file pins

The lesson installs the Terraform CLI and sets up a provider cache. This course
looks at what happens next, at a project's first `terraform init`. You will see
what the configuration asks for and where the provider is stored, how the lock
file keeps a version even when the constraint allows a newer one, and how the
cache avoids downloading a provider again.

You work in scratch directories in your home directory, with only the
`hashicorp/random` provider. The challenge is about three other providers and
another constraint, which you will write on your own at the end.

Related lesson: [Install Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-install-terraform
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2.
You need network access: `init` downloads providers from the registry.

## 📦 Exercise 1: read what the configuration asks for

Write a configuration that requires an exact version of the `random` provider,
then initialise:

```bash
mkdir -p ~/essai-install && cd ~/essai-install
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "3.6.0"
    }
  }
}

resource "random_id" "badge" {
  byte_length = 4
}
EOF
terraform init -input=false | grep -E "Finding|Installed"
```

```text
- Finding hashicorp/random versions matching "3.6.0"...
- Installed hashicorp/random v3.6.0 (signed by HashiCorp)
```

`terraform providers` shows what the configuration requires, and `find` shows
where `init` put the provider binary:

```bash
terraform providers
find .terraform/providers -type f
```

```text

Providers required by configuration:
.
└── provider[registry.terraform.io/hashicorp/random] 3.6.0

.terraform/providers/registry.terraform.io/hashicorp/random/3.6.0/linux_amd64/terraform-provider-random_v3.6.0_x5
```

Read the path from left to right: the registry, the publisher, the provider, the
version, then the platform. A provider is a program compiled for one specific
system and architecture: `linux_amd64` here. Finally, look at what the lock file
recorded:

```bash
grep -E "version|constraints" .terraform.lock.hcl
```

```text
  version     = "3.6.0"
  constraints = "3.6.0"
```

`version` is the installed version, `constraints` the constraint written in the
code at the time of `init`.

## 🧷 Exercise 2: the lock file keeps its version

Loosen the constraint: `~> 3.6` accepts any 3.x version from 3.6 onwards. Run
`init` again:

```bash
sed -i 's/"3.6.0"/"~> 3.6"/' main.tf
terraform init -input=false | grep -E "Reusing|Installed|Finding"
grep -E "version|constraints" .terraform.lock.hcl
```

```text
- Reusing version 3.6.0 of hashicorp/random from the dependency lock file
  version     = "3.6.0"
  constraints = "3.6.0"
```

Newer versions exist, and the constraint allows them. Yet `init` reuses the
3.6.0 recorded in the lock file: that is its job, so that everyone gets the same
version. The lock file did not even update its `constraints` line. To move up,
you have to ask:

```bash
terraform init -upgrade -input=false | grep -E "Finding|Installed"
grep -E "version|constraints" .terraform.lock.hcl
```

```text
- Finding hashicorp/random versions matching "~> 3.6"...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
  version     = "3.9.1"
  constraints = "~> 3.6"
```

`-upgrade` looks for the newest version the constraint allows, 3.9.1, and
rewrites the lock file. An upgrade is therefore always a deliberate action,
which leaves a trace in the lock file, and so in the repository.

## 🗄️ Exercise 3: the cache avoids a second download

Without a cache, every project downloads its own copy of every provider. The
`TF_PLUGIN_CACHE_DIR` variable points to a shared directory. Create it, delete
the project's `.terraform/`, and run `init` again:

```bash
mkdir -p ~/essai-cache
export TF_PLUGIN_CACHE_DIR=~/essai-cache
rm -rf .terraform
terraform init -input=false | grep -E "Installed|Using"
(cd ~ && find essai-cache -type f)
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
essai-cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/LICENSE.txt
essai-cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/terraform-provider-random_v3.9.1_x5
```

The provider was downloaded once, and stored in the cache. Create a second
project with the same configuration and the same lock file, and initialise it:

```bash
mkdir -p ~/essai-install2 && cp main.tf .terraform.lock.hcl ~/essai-install2/ && cd ~/essai-install2
terraform init -input=false | grep -E "Installed|Using"
find .terraform/providers -type l
readlink .terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64 | grep -o "essai-cache.*"
```

```text
- Using hashicorp/random v3.9.1 from the shared cache directory
.terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
essai-cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
```

`Using ... from the shared cache directory`: nothing was downloaded. The
provider directory in the project is a link (`-type l`) to the cache. The cache
does not bypass the lock file: Terraform checks that the cached binary matches
the checksums recorded in `.terraform.lock.hcl`.

## 🧹 Clean up

Remove the cache variable from your session, then delete the scratch
directories. The last command counts the scratch directories left:

```bash
unset TF_PLUGIN_CACHE_DIR
cd ~
rm -rf ~/essai-install ~/essai-install2 ~/essai-cache; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-install-terraform
dsoxlab check getting-started-install-terraform
```

```text
╭─ Result: getting-started-install-terraform ─╮
│  0 / 100 pts                                │
│  ░░░░░░░░░░░░░░░░░░░░  0/4 tests            │
╰─────────────────────────────────────────────╯
```

0 out of 4: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: constrain the CLI version and three providers,
produce a lock file valid on two platforms, and prove that an impossible version
is refused.

```bash
dsoxlab run getting-started-install-terraform
dsoxlab challenge getting-started-install-terraform
```
