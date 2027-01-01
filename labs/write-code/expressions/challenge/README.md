# What expressions really compute

## 🎯 Challenge: write expressions that compute correctly

### Starting point

`challenge/work` holds a coherent but incomplete project. `versions.tf` and
`variables.tf` are **provided, do not modify them**: `seuil` (number) is 3,
`perm_forcee` (string) defaults to `""`. `main.tf` declares `random_pet.hote`
and `local_file.marqueur`, but the latter's `file_permission` is a `???`.
`outputs.tf` is holed on four outputs. `terraform apply` fails as-is.

### ✅ Objective

1. **`main.tf`, `file_permission`**: the permission becomes optional. When
   `perm_forcee` is `""`, the argument is omitted, as if it were not written.
   Otherwise, it takes the value of `perm_forcee`.
2. **`ref_hote`**: the id of `random_pet.hote`.
3. **`egalite_stricte`**: the result of comparing `var.seuil` with the
   **string** `"3"`.
4. **`calcul`**: `1` plus twice `var.seuil`, in a single expression, and of
   number type.
5. **`perm_effective`**: the permission actually applied to
   `local_file.marqueur`, read from the resource.

After `apply`, a second `terraform plan` must propose nothing.

### 🧭 What the lab makes you observe

- **The `==` comparison and arithmetic** do not treat types the same way.
- **The evaluation order** of an expression without parentheses decides the
  result.
- **An omitted argument** takes the provider's default value, which you then
  read from the state.

### 🔍 Validation

```bash
dsoxlab check write-code-expressions
```

Six tests reading `terraform show -json`, `output -json` and return codes: the
reference to the resource, the equality, the calculation (and its number type),
the omission of the permission (its default value, then a forced permission),
and idempotence. None reads your `.tf`.
