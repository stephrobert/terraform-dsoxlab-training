# Install Terraform and verify what you install

The lesson shows several ways to install Terraform, and the binary method with
its verification. This course makes you practise them: one version per folder
with mise, an archive checked by its signature and then by its checksum, a
modified archive that the check refuses, and a provider cache you watch at
work.

You work in test directories of your home folder, with Terraform 1.16.7 and
1.17.2. The challenge asks for another version, in another folder, which you
will install on your own at the end.

Related page (in French): [Installer Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-install-and-verify-terraform
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course.

You need `curl`, `unzip`, `gpg` and `sha256sum`, and mise installed and
activated in your shell, as method 1 of the lesson explains. Check your
Terraform version:

```bash
terraform version | head -2
```

```text
Terraform v1.17.2
on linux_amd64
```

The `head -2` cuts the message announcing a newer version: it depends on the
day you run the command. The outputs of this course were captured on
3 December 2026 with Terraform 1.17.2, mise 2026.11.14 and the
`hashicorp/random` provider 3.9.1.

## 📌 Exercise 1: one Terraform version for a single folder

mise can enforce a Terraform version in one folder, without touching the one
used by the rest of the machine. Create a test folder and ask for 1.16.7 there:

```bash
mkdir -p ~/essai-mise && cd ~/essai-mise
mise use --quiet terraform@1.16.7
cat mise.toml
```

```text
[tools]
terraform = "1.16.7"
```

`--quiet` removes the progress bar; an error would still show. mise installed
the version and wrote it to `mise.toml`. Now compare the version inside the folder
and outside:

```bash
terraform version | head -2
cd ~
terraform version | head -2
```

```text
Terraform v1.16.7
on linux_amd64
Terraform v1.17.2
on linux_amd64
```

The same `terraform` command answers 1.16.7 in `~/essai-mise` and 1.17.2 in
your home folder. This is what lets two projects live on different versions.
Your own version may be other than 1.17.2.

## 🔐 Exercise 2: verify an archive before installing it

Download 1.17.2 with the binary method, along with the checksum list, its
signature and HashiCorp's key:

```bash
mkdir -p ~/essai-binaire && cd ~/essai-binaire
VERSION="1.17.2"
BASE="https://releases.hashicorp.com/terraform/${VERSION}"
curl -fsSLO "${BASE}/terraform_${VERSION}_linux_amd64.zip"
curl -fsSLO "${BASE}/terraform_${VERSION}_SHA256SUMS"
curl -fsSLO "${BASE}/terraform_${VERSION}_SHA256SUMS.sig"
curl -fsSL https://www.hashicorp.com/.well-known/pgp-key.txt -o hashicorp.asc
ls
```

```text
hashicorp.asc
terraform_1.17.2_linux_amd64.zip
terraform_1.17.2_SHA256SUMS
terraform_1.17.2_SHA256SUMS.sig
```

The lesson imports the key into your personal gpg keyring. Here you create a
separate keyring, in the test folder: your keyring stays untouched, and the
final cleanup removes everything. The `GNUPGHOME` variable tells gpg which
keyring to use. First display the key fingerprint:

```bash
mkdir -m 700 gnupg
export GNUPGHOME=~/essai-binaire/gnupg
gpg --show-keys --with-fingerprint hashicorp.asc
```

```text
gpg: keybox '/home/<you>/essai-binaire/gnupg/pubring.kbx' created
pub   rsa4096 2021-04-19 [SC] [expires: 2030-03-01]
      C874 011F 0AB4 0511 0D02  1055 3436 5D94 72D7 468F
uid                      HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>
sub   rsa4096 2021-04-19 [E] [expires: 2030-03-01]
sub   rsa4096 2021-04-19 [S] [expired: 2022-04-20]
sub   rsa4096 2021-04-21 [S] [expires: 2030-03-01]
```

The first line shows the path of your home folder. The fingerprint
`C874 011F … 72D7 468F` must match the one HashiCorp publishes on its
[security page](https://www.hashicorp.com/security). If it differs, stop
there. Import the key, then verify the signature of the checksum list:

```bash
gpg --import hashicorp.asc
gpg --verify "terraform_${VERSION}_SHA256SUMS.sig" "terraform_${VERSION}_SHA256SUMS"
```

```text
gpg: /home/<you>/essai-binaire/gnupg/trustdb.gpg: trustdb created
gpg: key 34365D9472D7468F: public key "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" imported
gpg: Total number processed: 1
gpg:               imported: 1
gpg: Signature made mer. 11 nov. 2026 12:06:16 CET
gpg:                using RSA key 374EC75B485913604A831CC7C820C6D5CD27AB87
gpg: Good signature from "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" [unknown]
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: C874 011F 0AB4 0511 0D02  1055 3436 5D94 72D7 468F
     Subkey fingerprint: 374E C75B 4859 1360 4A83  1CC7 C820 C6D5 CD27 AB87
```

The line to read is `Good signature`. The `WARNING` after it is normal: you
have not signed the key yourself. The date is shown in your system language.
The checksum list does come from HashiCorp. What remains is to check the
archive against that list:

```bash
sha256sum -c --ignore-missing "terraform_${VERSION}_SHA256SUMS"
echo "code retour : $?"
```

```text
terraform_1.17.2_linux_amd64.zip: OK
code retour : 0
```

`--ignore-missing` skips the lines for other platforms, whose archives you did
not download. `OK` and exit code 0: the archive is the one HashiCorp
published.

## 🧨 Exercise 3: a modified archive, and a rebuilt list

The lesson says a modified file gives `FAILED`. Trigger it on a copy, in a
`suspect` subfolder. `printf 'x' >>` adds a single byte at the end of the
archive:

```bash
mkdir suspect
cp "terraform_${VERSION}_linux_amd64.zip" "terraform_${VERSION}_SHA256SUMS.sig" suspect/
cd suspect
printf 'x' >> "terraform_${VERSION}_linux_amd64.zip"
cp ../"terraform_${VERSION}_SHA256SUMS" .
sha256sum -c --ignore-missing "terraform_${VERSION}_SHA256SUMS"
echo "code retour : $?"
```

```text
terraform_1.17.2_linux_amd64.zip: FAILED
sha256sum: WARNING: 1 computed checksum did NOT match
sha256sum: terraform_1.17.2_SHA256SUMS: no file was verified
code retour : 1
```

One byte is enough: the checksum no longer matches, and the exit code is 1.
Someone who modifies the archive can also rebuild the checksum list. Simulate
it, then run both checks again:

```bash
sha256sum "terraform_${VERSION}_linux_amd64.zip" > "terraform_${VERSION}_SHA256SUMS"
sha256sum -c --ignore-missing "terraform_${VERSION}_SHA256SUMS"
gpg --verify "terraform_${VERSION}_SHA256SUMS.sig" "terraform_${VERSION}_SHA256SUMS"
echo "code retour : $?"
```

```text
terraform_1.17.2_linux_amd64.zip: OK
gpg: Signature made mer. 11 nov. 2026 12:06:16 CET
gpg:                using RSA key 374EC75B485913604A831CC7C820C6D5CD27AB87
gpg: BAD signature from "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" [unknown]
code retour : 1
```

`sha256sum` answers `OK`, since the list was rebuilt for the modified archive.
Only the signature catches the fraud: `BAD signature`. This is why you check
the signature first and the checksum second. A checksum alone proves a file is
not damaged, not that it comes from HashiCorp.

Go back to the sound archive, which passed both checks, and install its binary
in a `bin` folder of the test folder. You do not need `sudo` for a folder you
own:

```bash
cd ~/essai-binaire
unzip -q "terraform_${VERSION}_linux_amd64.zip" terraform -d bin
bin/terraform version | head -2
```

```text
Terraform v1.17.2
on linux_amd64
```

The name `terraform` after the archive tells `unzip` to extract that file
alone, without `LICENSE.txt`. The binary keeps its execute permission.

## 🗄️ Exercise 4: a provider cache that serves

Without a cache, each `terraform init` downloads the providers into the
project's `.terraform/`. Create a cache and a small project that uses the
`random` provider:

```bash
mkdir -p ~/essai-cache/cache ~/essai-cache/meteo && cd ~/essai-cache/meteo
cat > main.tf <<'EOF'
terraform {
  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "3.9.1"
    }
  }
}

resource "random_integer" "temperature" {
  min = -5
  max = 30
}
EOF
```

The lesson sets the cache in `~/.terraformrc`. Here you use the
`TF_PLUGIN_CACHE_DIR` variable, which only applies to this terminal and leaves
nothing behind. Run a first `init`, then look at the cache:

```bash
export TF_PLUGIN_CACHE_DIR=~/essai-cache/cache
terraform init | grep '^- '
cd ~/essai-cache && find cache -type f
```

```text
- Finding hashicorp/random versions matching "3.9.1"...
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/LICENSE.txt
cache/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64/terraform-provider-random_v3.9.1_x5
```

The first `init` downloaded the provider and stored it in the cache. Delete
`.terraform/` and run `init` again. The `stat -c '%F'` command shows the type
of the file `init` put in the project:

```bash
cd ~/essai-cache/meteo
rm -r .terraform
terraform init | grep '^- '
stat -c '%F' .terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
```

```text
- Reusing version 3.9.1 of hashicorp/random from the dependency lock file
- Using hashicorp/random v3.9.1 from the shared cache directory
symbolic link
```

`from the shared cache directory`: nothing was downloaded. In the project, the
provider is only a link to the cache. Remove the variable and do the same
again, to see the difference:

```bash
unset TF_PLUGIN_CACHE_DIR
rm -r .terraform
terraform init | grep '^- '
stat -c '%F' .terraform/providers/registry.terraform.io/hashicorp/random/3.9.1/linux_amd64
```

```text
- Reusing version 3.9.1 of hashicorp/random from the dependency lock file
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
directory
```

Without a cache, `init` downloads again, and the provider is a real copy in
the project. The link to the cache is the proof that the cache served.

## 🗑️ Exercise 5: uninstall the test version

Remove the 1.16.7 that mise installed in exercise 1:

```bash
cd ~/essai-mise
mise uninstall --quiet terraform@1.16.7
mise ls terraform
```

```text
terraform  1.16.7 (missing)  ~/essai-mise/mise.toml  1.16.7
```

The version has left the disk, but `mise.toml` still asks for it: mise marks
it `(missing)`. Remove the line from the file, or the file itself, so the
folder asks for nothing. If mise has installed other Terraform versions on
your machine, `mise ls` shows them too.

## 🧹 Cleanup

Delete the test directories, and with them the gpg keyring and the cache. The
last command counts the test directories left:

```bash
cd ~
unset GNUPGHOME
rm -rf ~/essai-mise ~/essai-binaire ~/essai-cache; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge's starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset getting-started-install-and-verify-terraform
dsoxlab check getting-started-install-and-verify-terraform
```

```text
╭─ Result: getting-started-install-and-verify-terraform ─╮
│  0 / 100 pts                                           │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests                       │
╰────────────────────────────────────────────────────────╯
```

0 out of 6: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: install the Terraform version a project
requires, with the binary method and both of its checks, while an unverified
archive is already waiting in the folder. Then make a provider cache serve
that project.

```bash
dsoxlab run getting-started-install-and-verify-terraform
dsoxlab challenge getting-started-install-and-verify-terraform
```
