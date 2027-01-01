# Explicit source and provider alias

## 🎯 Challenge: explicit source and alias

### Starting point

`challenge/work` holds an incomplete project, `versions.tf` and `main.tf`, both
holed (`???`). Only HashiCorp's `random` provider is used, and the lab runs
offline. `terraform apply` fails as is.

### ✅ Objective

1. **`versions.tf`**: the `random` provider's source is written explicitly,
   even though Terraform can fill in that prefix for a HashiCorp provider.
2. **`main.tf`, second `provider` block**: it becomes a second configuration of
   the same provider, named `secondaire`.
3. **`main.tf`, `random_pet.autre`**: this resource is served by the
   `secondaire` configuration. `random_pet.defaut` stays on the default
   configuration: leave it alone.

After `apply`, a second `terraform plan` must propose nothing.

### 🧭 What the lab makes you observe

- **The explicit source resolves** to a full address, registry included.
- **A second configuration** of the same provider only serves a resource if
  that resource designates it.
- **The wiring is read in the plan JSON** (`provider_config`,
  `provider_config_key`), never in your `.tf` files.

### 🔍 Validation

```bash
dsoxlab check write-code-providers
```

Five tests reading `terraform version -json`, the plan JSON and `show -json`:
the resolved source, the declared `secondaire` configuration, the wiring of both
resources, their presence, and idempotence. None reads your `.tf` files.
