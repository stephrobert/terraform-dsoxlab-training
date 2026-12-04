# Install Terraform and know what you run

The lesson shows how to install Terraform and verify the official archive.
This course covers what comes next: knowing which binary really answers to the
name `terraform`, spotting a valid signature made by the wrong key, knowing
which version file mise reads, and silencing the online check of
`terraform version` in a script.

You work in test directories of your home folder. The challenge asks for
something else, in another folder, which you will do on your own at the end.

Related page (in French): [Installer Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run getting-started-install-and-verify-terraform
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course.

You need `gpg` and `jq`, and mise installed, activated in your shell and set to
Terraform 1.17.2, as method 1 of the lesson explains. Check your Terraform
version:

```bash
terraform version | head -2
```

```text
Terraform v1.17.2
on linux_amd64
```

The `head -2` cuts the message announcing a newer version: that message is the
topic of exercise 4. The outputs of this course were captured on
4 December 2026 with Terraform 1.17.2 and mise 2026.11.14. In the paths shown,
`<you>` stands for your user name.

## 🔎 Exercise 1: which binary answers to the name `terraform`?

The shell runs the first `terraform` file it finds while walking through the
`PATH` directories, in order. Put a fake `terraform` in a test directory, and
place that directory at the front of the `PATH`:

```bash
mkdir -p ~/essai-chemin/bin && cd ~/essai-chemin
cat > bin/terraform <<'EOF'
#!/bin/sh
echo "Terraform v1.17.2"
echo "on linux_amd64"
EOF
chmod +x bin/terraform
export PATH=~/essai-chemin/bin:$PATH
terraform version
```

```text
Terraform v1.17.2
on linux_amd64
```

The answer is exactly the real binary's. `terraform version` tells you what the
program prints, not what it is. Ask the shell for every file with that name, in
the order it tries them:

```bash
type -a terraform
```

```text
terraform is /home/<you>/essai-chemin/bin/terraform
terraform is /home/<you>/.local/share/mise/installs/terraform/1.17.2/terraform
```

The first one in the list wins: the fake one. Compare the size of both files,
in bytes:

```bash
ls -lL $(type -ap terraform) | awk '{print $5, $9}'
```

```text
129310882 /home/<you>/.local/share/mise/installs/terraform/1.17.2/terraform
57 /home/<you>/essai-chemin/bin/terraform
```

`type -ap` prints only the paths, and `-L` follows a symbolic link, if any, to
the real file. The real Terraform weighs about 129 MB, the fake one 57 bytes.
Remove the fake one, then check that the real one is back. `hash -r` empties
the table where bash remembers the path of commands it already ran:

```bash
rm bin/terraform
hash -r
type -a terraform
```

```text
terraform is /home/<you>/.local/share/mise/installs/terraform/1.17.2/terraform
```

When an unexpected version answers, `type -a` is the first command to run: it
shows which file runs, and the ones it hides.

## 🪪 Exercise 2: a valid signature, made by the wrong key

`gpg --verify` checks that a file was signed by a key in your keyring. It does
not know who created that key. Play the forger: create a key in HashiCorp's
name in a separate keyring, and sign a made-up checksum list:

```bash
mkdir -p ~/essai-cle && cd ~/essai-cle
export GNUPGHOME=~/essai-cle/faussaire; mkdir -m 700 "$GNUPGHOME"
gpg --batch --passphrase '' --quick-gen-key \
  "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" rsa3072 sign 1d 2>/dev/null
echo "6f0e1d2c3b4a  terraform_1.17.2_linux_amd64.zip" > SHA256SUMS
gpg --batch --detach-sign SHA256SUMS
gpg --armor --export security@hashicorp.com > cle-recue.asc
ls
```

```text
cle-recue.asc
faussaire
SHA256SUMS
SHA256SUMS.sig
```

The `GNUPGHOME` variable tells gpg which keyring to use. Now switch to the
victim's side, with an empty keyring. The victim imports the key they were
given, then checks the signature:

```bash
export GNUPGHOME=~/essai-cle/victime; mkdir -m 700 "$GNUPGHOME"
gpg --import cle-recue.asc
gpg --verify SHA256SUMS.sig SHA256SUMS
```

```text
gpg: keybox '/home/<you>/essai-cle/victime/pubring.kbx' created
gpg: /home/<you>/essai-cle/victime/trustdb.gpg: trustdb created
gpg: key CD72589FB829EC18: public key "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" imported
gpg: Total number processed: 1
gpg:               imported: 1
gpg: Signature made Fri Dec  4 15:57:16 2026 CET
gpg:                using RSA key 024FCCB3695C16414F9C39DECD72589FB829EC18
gpg: Good signature from "HashiCorp Security (hashicorp.com/security) <security@hashicorp.com>" [unknown]
gpg: WARNING: This key is not certified with a trusted signature!
gpg:          There is no indication that the signature belongs to the owner.
Primary key fingerprint: 024F CCB3 695C 1641 4F9C  39DE CD72 589F B829 EC18
```

`Good signature`, HashiCorp's name, and the same `WARNING` as with the real
key: nothing in these lines tells the fraud apart. Only the last line does.
The fingerprint `024F CCB3 … B829 EC18` is not the one HashiCorp publishes on
its [security page](https://www.hashicorp.com/security), which ends with
`72D7 468F`. Your own key has yet another fingerprint: it is drawn at random
each time a key is created.

A name and an address can be copied. A fingerprint cannot be forged: compare it
with the official source before you trust a key.

## 🗂️ Exercise 3: which version file does mise read?

Two files are commonly used to pin a project's Terraform version: `mise.toml`,
written by mise, and `.terraform-version`, the tfenv format. Create a directory
holding only the second one, and ask mise which version it picks:

```bash
mkdir -p ~/essai-version && cd ~/essai-version
echo "1.16.7" > .terraform-version
mise current terraform
mise exec -- terraform version | head -1
```

```text
1.17.2
Terraform v1.17.2
```

mise 2026.11 ignores `.terraform-version`: it keeps your global version. A
project that pins its version only in this file therefore runs with whatever
each machine has. Reading these legacy files is enabled tool by tool. For this
terminal only, a variable is enough:

```bash
MISE_IDIOMATIC_VERSION_FILE_ENABLE_TOOLS=terraform mise current terraform
MISE_IDIOMATIC_VERSION_FILE_ENABLE_TOOLS=terraform mise ls terraform | grep 1.16.7
```

```text
1.16.7
terraform  1.16.7 (missing)  ~/essai-version/.terraform-version  1.16.7
```

mise now reads the file, and reports that 1.16.7 is not installed (`missing`).
Add a `mise.toml` to the same directory, then ask again:

```bash
printf '[tools]\nterraform = "1.17.2"\n' > mise.toml
mise trust --quiet .
MISE_IDIOMATIC_VERSION_FILE_ENABLE_TOOLS=terraform mise current terraform
```

```text
1.17.2
```

When both files exist, `mise.toml` wins. `mise trust` approves that file, which
you just wrote. For a project, keep a single version file, and check with
`mise current` that it is the one that counts.

## 🤫 Exercise 4: the online check of `terraform version`

On every `terraform version`, Terraform asks a HashiCorp service whether a
newer version exists. Run the command without `head`:

```bash
cd ~
terraform version
```

```text
Terraform v1.17.2
on linux_amd64

Your version of Terraform is out of date! The latest version
is 1.17.3. You can update by downloading from https://developer.hashicorp.com/terraform/install
```

On a server without outbound access, or in a CI that compares outputs, this
network call and this message get in the way. The `CHECKPOINT_DISABLE` variable
removes them:

```bash
CHECKPOINT_DISABLE=1 terraform version
```

```text
Terraform v1.17.2
on linux_amd64
```

The message is gone. The JSON output, meant for scripts, shows the same
difference in the `terraform_outdated` field:

```bash
terraform version -json | jq .terraform_outdated
CHECKPOINT_DISABLE=1 terraform version -json | jq .terraform_outdated
```

```text
true
false
```

Careful: with the check turned off, `false` means "not checked", not "up to
date". A script that watches for updates must leave the check on.

## 🧹 Cleanup

Delete the test directories, and with them both gpg keyrings. The last command
counts the test directories left:

```bash
cd ~
unset GNUPGHOME
rm -rf ~/essai-chemin ~/essai-cle ~/essai-version; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session, which also restores your original `PATH`, and
reset the lab. `dsoxlab reset` copies the challenge's starting files back into
`challenge/work`. It asks you to confirm: answer `y`.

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
requires, with the binary method and its checks, while an unverified archive is
already waiting in the folder. Then make a provider cache serve that project.

```bash
dsoxlab run getting-started-install-and-verify-terraform
dsoxlab challenge getting-started-install-and-verify-terraform
```
