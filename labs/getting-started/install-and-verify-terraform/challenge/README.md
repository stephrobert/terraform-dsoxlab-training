# Challenge: install the version the project requires, and verify it

## Starting point

`challenge/work` contains:

- `.terraform-version`, which sets the project's Terraform version. Do not
  change it;
- `telechargements/`, where a Terraform archive at that version has already
  been dropped. Nobody has checked it;
- `projet/main.tf`, a configuration that uses the `hashicorp/random` provider.
  It is complete, leave it alone.

There is no `bin/` and no provider cache.

## Goal

Install, in the working directory, the exact version `.terraform-version`
requires, with the binary method and both of its checks, then make a provider
cache serve the project.

## Requirements

1. `bin/terraform` is executable, and `bin/terraform version -json` reports
   the version written in `.terraform-version`.
2. `telechargements/` holds the checksum list for that version
   (`terraform_<version>_SHA256SUMS`), its signature (`.sig`) and HashiCorp's
   key (`hashicorp.asc`). The signature verifies with that key, and it is
   HashiCorp's.
3. The archive for your platform in `telechargements/` is the one the checksum
   list announces.
4. `bin/terraform` is the `terraform` file of that archive.
5. `cache-providers/`, in the working directory, holds the project's `random`
   provider.
6. The last `terraform init` of `projet/` used that cache.

## The trap

| Check | What it proves | What it does not prove |
|---|---|---|
| `sha256sum -c` | the archive matches the list | that the list comes from HashiCorp |
| `gpg --verify` | the list was signed by the imported key | that this key is HashiCorp's |
| the key fingerprint | the key is the one HashiCorp publishes | nothing about the archive itself |

You need all three. An archive with the right name that reports the right
version to `terraform version` may well not be Terraform at all.

The cache shows in the project: when it serves, `init` puts a link to the
cache there instead of a copy of the provider.

## Validation

```bash
dsoxlab check getting-started-install-and-verify-terraform
```

The tests query the binary with `terraform version -json`, verify the
signature in a throwaway gpg keyring, and read from disk the checksums, the
archive content and the links in `projet/.terraform/`. None of them needs the
network.

Stuck? `dsoxlab hint getting-started-install-and-verify-terraform`.
