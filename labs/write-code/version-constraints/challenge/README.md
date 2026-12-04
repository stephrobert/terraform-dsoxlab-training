# Version constraints and the lock file

## The situation

**Exam objective: 3a (version constraints, dependency lock file).**

A version constraint reads fast and is understood poorly, and the `terraform` block accepts no variable. The learner must set the right constraints and prove it via the actual selection and the lock file, without reopening a `.tf`.

## Target capability

Constrain the Terraform version with a literal, pin a provider to an exact version, limit another to a series, and know that the lock file freezes providers with `h1:` hashes and is committed. Know how to read the selection with `terraform version -json`.

## Where the learner starts

`challenge/work/` holds an incomplete project. No VM, no remote account: `local` and `random` are used. The lab runs anywhere `terraform` is on the PATH, with registry access for init.

The directory has `versions.tf` (holed) and `main.tf` (provided, two trivial resources):

```hcl
terraform {
  required_version = ???        # a LITERAL: the terraform block accepts no variable
  required_providers {
    local  = { source = "hashicorp/local", version = ??? }    # 2.5.1, and no other
    random = { source = "hashicorp/random", version = ??? }   # the 3 series from 3.6, never 4.0
  }
}
```

`terraform init` fails as-is: the `???` are not valid HCL.

## The state to reach

1. `required_version` is a **literal** that Terraform 1.15 and any newer version accept. A variable would raise `Variables not allowed`.
2. The `local` provider accepts only `2.5.1`: `terraform version -json` shows it resolved to that version.
3. The `random` provider accepts the 3 series from `3.6`: it resolves in the `3.x` series, never to `4.0`.
4. The lock file `.terraform.lock.hcl` is generated, with `h1:` hashes for both providers and local's `2.5.1`.
5. The project converges: `apply` succeeds and a second plan proposes nothing.

## How it is proven

The tests never open the learner's `.tf` files. They read `terraform version -json`, the lock file (a generated artifact) and return codes.

1. `terraform version -json`: `provider_selections` gives `registry.terraform.io/hashicorp/local` at exactly `2.5.1`. A different pin would show.
2. Still in `provider_selections`, `hashicorp/random` is in the `3.x` series and at least `3.6`.
3. `.terraform.lock.hcl` contains at least two `h1:` hashes and the `2.5.1` version.
4. `terraform apply` succeeds (the literal required_version is satisfied), then `terraform plan -detailed-exitcode` returns 0.

Reference: https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/version-constraints-terraform/ (in French)

## 🎯 Challenge: constrain and lock versions

### Starting point

`challenge/work` holds `versions.tf` (holed) and `main.tf` (provided, two trivial
resources to pull the `local` and `random` providers). `terraform init` fails
as-is.

### ✅ Objective

Complete the three constraints in `versions.tf`:

1. **`required_version`**: Terraform `1.15.0` or any newer version. The
   `terraform` block accepts **no** variable (`Variables not allowed`).
2. **`local`**: version `2.5.1`, and no other, not even a patch release.
3. **`random`**: any version of the 3 series from `3.6`, patch releases
   included, but **never** a 4.

After `apply`, a second `terraform plan` must propose nothing.

### 🧭 What the lab makes you observe

- **An exact constraint** resolves `local` to exactly `2.5.1`.
- **A series constraint** keeps `random` in the `3.x` series.
- **The lock file** records `h1:` hashes and is committed.

### 🔍 Validation

```bash
dsoxlab check write-code-version-constraints
```

Four tests reading `terraform version -json`, the lock file and return codes: the
exact version of `local`, the series of `random`, the lock's `h1:` hashes, and
idempotence. None reads your `.tf`.
