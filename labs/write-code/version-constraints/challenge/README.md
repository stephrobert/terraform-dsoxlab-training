# Version constraints and the lock file

## 🎯 Challenge: constrain and lock versions

### Starting point

`challenge/work` holds `terraform.tf` (holed) and `main.tf` (provided, two trivial
resources to pull the `local` and `random` providers). `terraform init` fails
as-is.

### ✅ Objective

Complete the three constraints in `terraform.tf`:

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
