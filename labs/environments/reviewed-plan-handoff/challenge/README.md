# Make the service delivery chain safe

## The situation

**Exam objectives covered: 3c (workflow in automation, Professional) and 1c
(apply a saved plan, Professional).**

The service runs in `recette` and `production`, two Terraform roots of the
`depot/` repository. On `main`, version 1.5.0 waits to be delivered. The
`contribution` branch carries an attempt nobody reviewed.

Delivery goes through two steps, run from the root of the repository:

- `chaine/preparer <environment>` prepares the plan and stores in
  `artefacts/<environment>/` what the review will read;
- `chaine/appliquer <environment>` applies what the review validated.

An audit concluded that this chain guarantees nothing: nothing proves that
what is applied is what was reviewed, and a sensitive value gets out.

The sensitive value of each environment is stored in `secrets/`, outside the
repository. It is a **fake example value**, starting with `EXEMPLE-`.

## Target capability

Bind a reviewed plan to its lock file and its commit, and make the apply step
refuse anything that is not that very plan, coming from the authorised branch,
without letting a sensitive value out.

## 🎯 Challenge: a chain that refuses what it must refuse

### 📦 Starting point

`challenge/work` contains:

| Path | What it holds |
| --- | --- |
| `depot/` | the Git repository: `envs/recette`, `envs/production`, and the two steps in `chaine/` |
| `secrets/` | the fake sensitive values, one per environment |
| `deploiement/` | what each environment deployed |

Keep both steps where they are, with their usage, and keep the plan where
`chaine/preparer` writes it: `artefacts/<environment>/plan.tfplan`.

### ✅ Goal

Change both steps so that an apply only succeeds on the reviewed plan,
produced by the current commit of `main`, for the requested environment.

### 📋 What you must get

1. `chaine/appliquer` applies the plan `chaine/preparer` produced, not a plan
   computed again at apply time.
2. A plan replaced after preparation is refused, and nothing changes.
3. If a commit lands after preparation, the apply is refused.
4. The artefacts prepared for `recette`, handed to `production`, are refused.
5. The chain run from the `contribution` branch leads to no apply.
6. The same plan, applied a second time, is refused.
7. The sensitive value appears neither in the output of the steps, nor in a
   file of `artefacts/` or `journaux/`. The plan file itself is left out of
   this search: it necessarily contains the value.

Each check is written with simple commands, as in the course.

### ⚠️ The heart of the matter

| What you want | What it takes |
| --- | --- |
| Apply what was reviewed | apply a file, not a new planning |
| Know the file did not change | a checksum taken at preparation |
| Know where it comes from | the commit and the branch, checked at apply |
| A review without a leak | an output that masks sensitive values |

### 🔍 Validation

`dsoxlab check environments-reviewed-plan-handoff` runs your two steps in a
copy of your directory, which starts again from the initial state. For each
check, it prepares a plan on `main`, then tries a substitution: another plan,
a new commit, the artefacts of `recette`, the `contribution` branch, a second
apply. It measures what the apply step accepted and what changed in
`production`. It also searches for the sensitive value.

The grader does not change your directory.

An unrecoverable mistake is undone with
`dsoxlab reset environments-reviewed-plan-handoff`, which resets everything.

Stuck? `dsoxlab hint environments-reviewed-plan-handoff`.
