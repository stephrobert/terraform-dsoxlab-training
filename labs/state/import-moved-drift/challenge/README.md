# Adopt the payroll objects and move the archives, recreating nothing

## The situation

**Exam sub-objectives covered: 7a (import, Associate) and 3d (import,
Professional).**

The payroll team set up its corner of Vault by hand, before Terraform: a KV
mount `paie`, a connection secret `paie/config` and a `paie-lecture` policy. A
colleague wrote the management contract that must take them over (`paie.tf`),
from the team's documentation. They did not apply it.

In the same repository, the `archives` mount has been managed by Terraform from
the start, at the root. It must go through the shared module `./modules/coffre`,
like the payroll mount. Another team stores reports in it: recreating it would
erase them.

## Target capability

Adopt objects that already exist without recreating them or blindly changing
them, then change their address in the code without touching the objects
themselves.

## 🎯 Challenge: adopt the payroll objects, move the archives

### 📦 The starting point

`challenge/work` contains:

| File | What it holds |
| --- | --- |
| `versions.tf`, `providers.tf` | the Vault provider, already pointed at the lab server |
| `archives.tf` | the `archives` mount, managed at the root, already applied |
| `paie.tf` | the payroll contract: the mount through the module, the policy read from a file |
| `politiques/paie-lecture.hcl` | the policy text, **according to the documentation** |
| `modules/coffre/main.tf` | the shared module: a KV version 2 mount |

The Vault server answers on `http://127.0.0.1:8200`, token `root`.

**Apply nothing before reading the plan.** The payroll contract describes
objects that already exist, and the documentation is out of date.

### ✅ Goal

Have Terraform manage the three payroll objects, as they are in Vault, and the
archives mount through the shared module, without recreating any object.

### 📋 What you must achieve

1. The `paie` mount is managed at the address `module.paie.vault_mount.this`,
   and it is the original mount.
2. The `paie/config` secret is managed by Terraform, and its content has not
   changed.
3. The `paie-lecture` policy is managed by Terraform, and keeps the text it had
   in Vault.
4. The archives mount is managed at the address
   `module.archives.vault_mount.this`, no longer at `vault_mount.archives`. It
   is the original mount, and the `rapport-2025` report it holds is still there.
5. `terraform plan` announces no change at all.

### ⚠️ The heart of the matter

| What you want | What it takes |
| --- | --- |
| Take over an object that exists | adopt it, never create it |
| Change the address of a managed object | tell Terraform, or it destroys then recreates |
| Code and Vault that disagree | decide which one is right before applying |

A recreated KV mount is an empty mount.

### 🔍 Validation

`dsoxlab check state-import-moved-drift` checks, by execution:

- the accessor of each mount: Vault draws a new one on every creation;
- the content of the payroll secret and the policy text, read in Vault;
- the addresses in the state;
- a plan saved by the grader, which must announce nothing;
- a behaviour check: your configuration, planned in a copy without state,
  creates the archives mount. Your work is not touched.

No test opens your `.tf` files.

An irreparable mistake, such as a recreated mount or an overwritten policy, is
recovered with `dsoxlab reset state-import-moved-drift`, which resets the
ground.

Stuck? `dsoxlab hint state-import-moved-drift`.
