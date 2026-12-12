# Finish the order service deployment

## The situation

**Exam objectives covered: 1c (apply and its options, Professional) and 1e
(manage state and import, Professional).**

The order service is deployed with Terraform: a KV mount `commandes`, its
configuration `commandes/config`, a mount `journal` and a policy
`commandes-ecriture` that gives access to both mounts. A colleague saved the
plan in `plan-avant.tfplan`, then applied it. The apply stopped halfway, with
exit code 1.

Meanwhile, the operations team had already created a `journal` mount by hand in
Vault. It is the right one: other services already write to it.

In the same Vault, the HR team has its own `rh` mount, which has nothing to do
with this deployment.

## Target capability

After a partially failed apply, establish what really exists, then finish the
change with a new reviewed plan, without recreating what succeeded and without
starting again from an empty state.

## 🎯 Challenge: finish the deployment

### 📦 Starting point

`challenge/work` contains:

| File | What it holds |
| --- | --- |
| `versions.tf`, `providers.tf` | the Vault provider, already set for the lab server |
| `main.tf` | the four objects of the order service |
| `terraform.tfstate` | the state, as the interrupted apply left it |
| `plan-avant.tfplan` | the plan saved before the apply |

The Vault server answers on `http://127.0.0.1:8200`, token `root`.

### ✅ Goal

The order service deployment is finished, and Terraform manages its four
objects.

### 📋 What you must get

1. The `commandes` mount is the one the apply created: it was not recreated.
2. The `journal` mount is managed by Terraform, and it is the operations team's
   mount.
3. The state is the same state, moved forward: not an empty state, not a new
   state, not a backup put back.
4. The `rh` mount and its secret `rh/paie` have not changed.
5. The `commandes-ecriture` policy exists, covers both mounts, and Terraform
   manages it.
6. A new `terraform plan` no longer announces any change.

### ⚠️ The heart of the matter

| What you want | What it takes |
| --- | --- |
| Know where the apply stopped | read the state **and** Vault, not only the error message |
| Finish the change | a new plan, reviewed before the apply |
| An object that exists outside the state | decide whether it is the right one before acting |

A recreated KV mount is an empty mount.

### 🔍 Validation

`dsoxlab check state-partial-apply-recovery` checks, by running things:

- the accessor of each mount: Vault draws a new one at each creation;
- the lineage and the serial of the state;
- the HR team's secret, read in Vault;
- the policy text, read in Vault, and the addresses in the state;
- a new plan, which must announce nothing.

No test opens your `.tf` files.

An unrecoverable mistake, such as a recreated mount or a lost state, is undone
with `dsoxlab reset state-partial-apply-recovery`, which resets everything.

Stuck? `dsoxlab hint state-partial-apply-recovery`.
