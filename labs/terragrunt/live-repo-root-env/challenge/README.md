# Tidy up the shop's live repo

## The situation

The shop deploys its welcome pages with Terragrunt. Its live repo has three
units on two environments: `catalogue` and `panier` in `recette`, `catalogue`
in `production`. Each unit writes a text file with the local module
`modules/message`.

The three units were written by copying. Each one copies the module source, the
welcome word `bienvenue` and the name of its environment. Last week the welcome
word changed in two units out of three, and the module is about to move to
another folder.

## Target capability

Restructure a live repo so that each shared value is written only once, without
changing what each unit produces, and prove it with what Terragrunt computes.

## 🎯 Challenge: one copy of each thing

### 📦 Starting point

`challenge/work` contains:

| File | What it holds |
| --- | --- |
| `modules/message/main.tf` | the module: it writes `content` into `filename` |
| `live/recette/catalogue/terragrunt.hcl` | a unit that copies everything |
| `live/recette/panier/terragrunt.hcl` | a unit that copies everything |
| `live/production/catalogue/terragrunt.hcl` | a unit that copies everything |

No unit is applied.

### ✅ Goal

The module source, the welcome word and the environment name are each written
only once, and every unit produces exactly the same file as before.

### 📋 What you must get

1. The module source and the welcome word live in `live/_env/message.hcl`, and
   nowhere else.
2. The environment name is derived from the unit folder, by `live/root.hcl`.
3. Each unit only keeps what sets it apart: the name of its file and its page.
4. Each unit still writes the same text into the same file:
   `bienvenue sur <page> en <environment>`, in `<page>.txt`, in the unit
   folder.

### ⚠️ The heart of the matter

| What you want | What it takes |
| --- | --- |
| A shared value the module does not know | a `local`, not an `input` |
| Read a value from an included file | `expose = true` on the `include` |
| Know what a unit will really receive | `terragrunt render`, then `terragrunt plan` |

Terragrunt picks OpenTofu when it finds it. This lab runs with Terraform: set
`export TG_TF_PATH=terraform` before you start.

### 🔍 Validation

`dsoxlab check terragrunt-live-repo-root-env` works on a copy of your folder,
never on your folder itself. In that copy, it does what your team would do, then
reads what Terragrunt makes of it:

- it changes the welcome word in `live/_env/message.hcl`: the content of the
  three units must follow;
- it copies a unit into a new environment folder: its content must carry that
  name;
- it changes the source in `live/_env/message.hcl`: the three units must use
  it;
- it moves the module and only fixes `live/_env/message.hcl`: the plan of each
  unit must create the right file.

No test judges the form of your files, only what Terragrunt and Terraform make
of them. You have nothing to apply.

Stuck? `dsoxlab hint terragrunt-live-repo-root-env`.
