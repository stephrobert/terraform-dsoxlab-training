# Upgrade the billing versions, dev first

## The situation

**Exam objectives covered: 3a (version constraints, Professional) and 5b
(provider upgrades, Professional).**

The billing service runs in two environments, `dev` and `preprod`. Each one is
a Terraform root with its state and its lock file. Both use the
hashicorp/vault provider at 5.9.0, hashicorp/random, and the platform team's
`coffre` module, at tag `v1.0.0`.

The platform team asks for two upgrades:

- the Vault provider to **5.10.0**;
- the `coffre` module to tag **v2.0.0**, which they just released. Its
  interface changed.

Nothing else must move. The service is running: its objects in Vault must stay
the ones it has today.

One computer of the team still has Terraform 1.16 (`ancien/terraform`). Once
the upgrades are done, that version must no longer be able to touch either
root.

## Target capability

Upgrade one version cycle at a time on one environment, before promoting to
the next one, keeping a state snapshot before each change, without recreating
objects, and making the configuration refuse the older binary.

## 🎯 Challenge: upgrade dev, then preprod

### 📦 Starting point

`challenge/work` contains:

| Path | What it holds |
| --- | --- |
| `dev/`, `preprod/` | the two roots, applied, with their state and lock file |
| `depots/coffre.git` | the Git repository of the `coffre` module, with tags `v1.0.0` and `v2.0.0` |
| `ancien/terraform` | Terraform 1.16, the older binary |

The Vault server answers on `http://127.0.0.1:8200`, token `root`. The
Terraform registry must be reachable.

### ✅ Goal

`dev` then `preprod` use hashicorp/vault 5.10.0 and the `coffre` module at tag
`v2.0.0`, with no other version change, with the same objects in Vault, and
refuse Terraform 1.16.

### 📋 What you must get, in each root

1. The lock file selects hashicorp/vault 5.10.0. hashicorp/random keeps the
   version it has today.
2. The `coffre` module is installed at tag `v2.0.0`.
3. The `facturation-<env>` mount and the service token are the ones of today:
   nothing was recreated.
4. The `photos/` directory of the root holds at least one state snapshot,
   taken before a change.
5. The state is the same state, moved forward: not a new state.
6. `ancien/terraform` is refused by the configuration.
7. A new `terraform plan` announces no change.

### ⚠️ The heart of the matter

| What you want | What it takes |
| --- | --- |
| Upgrade one provider without upgrading another | know what `init -upgrade` goes over |
| Upgrade a module whose interface changes | read what changed between the two tags before fixing the call |
| Be able to go back | a state snapshot before changing anything |
| Promote to `preprod` | reproduce what was validated on `dev`, not redo it by guesswork |

### 🔍 Validation

`dsoxlab check environments-upgrade-compatibility` checks, by running things:

- the versions selected by the lock file of each root;
- the installed module tag, read in `.terraform/modules/modules.json`;
- the accessor of the mount and of the token, read in Vault;
- the lineage and serial of the state, and those of the snapshots;
- the answer of `ancien/terraform` in each root;
- a new plan in each root, which must announce nothing.

No test opens your `.tf` files.

An unrecoverable mistake, such as a recreated mount or a lost state, is undone
with `dsoxlab reset environments-upgrade-compatibility`, which resets
everything.

Stuck? `dsoxlab hint environments-upgrade-compatibility`.
