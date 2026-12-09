# Count indexes by position, and the position lies

## 🎯 Challenge: pick count or for_each, and prove it

### Starting point

`challenge/work` holds a small project. `terraform.tf` and `variables.tf` are
**complete, do not touch them**. Three variables drive everything: `sites` (a
`list(string)`, `["intranet", "extranet", "wiki"]`), `runners` (a number, `3`) and
`audit` (a bool, `false`).

`main.tf` ships the **working count version** of `local_file.site`, on
purpose. `runners.tf`, `audit.tf` and `outputs.tf` come with `???` holes.

### ✅ Objective

**First run `init` then `apply`** on the count version: you now have
`site[0]`, `[1]`, `[2]` in the state. A `plan -var 'sites=["intranet","wiki"]'`
shows the trap: removing one site recreates another.

Then:

1. **Migrate `local_file.site`** to `for_each` keyed by name, and add the
   `moved` blocks so the migration destroys nothing.
2. **`random_pet.runner`**: interchangeable copies, so `count = var.runners`.
3. **`local_file.audit`**: optional, so `count = var.audit ? 1 : 0`.
4. **Outputs**: `noms_runners` (splat over the runners), `chemins_sites` (a
   `for` expression over the site map, since splat does not apply to
   `for_each`), `audit` (`one()` over the 0-or-1 audit).

After your final apply, a second `terraform plan` must propose nothing.

### 🧭 The trap to avoid

- **`count` indexes by integer, `for_each` by key.** Removing an element from the
  middle of a `count` list shifts all the following ones.
- **A block never carries both**: `count` and `for_each` together raise
  `Invalid combination of "count" and "for_each"`.
- **Migrating without `moved`** destroys and recreates every instance.

### 🔍 Validation

```bash
dsoxlab check write-code-count
```

Eight tests reading `terraform show -json` and `output -json`: the index type of
the `site` instances, the plan actions on removal, the non-destructive
migration (a `moved` proof rebuilt from `challenge/reference/`), the count
reduction, the conditional audit, and idempotence. None reads your `.tf`.
