# Depends_on does not go where a reference suffices

## 🎯 Challenge: clean up a delivery's dependencies

### Starting point

`challenge/work` orchestrates a small delivery: a JSON manifest, a foundation
that prepares a directory, a publication that copies the manifest, and a read
of the published file. `terraform.tf` and `variables.tf` are **complete, not to
be modified**. The rest mixes the two opposite mistakes: a `depends_on` **too
many**, and **hidden** dependencies that are missing.

Three files need fixing: `main.tf`, `data.tf` and `outputs.tf`. The `???`
mark the values to write.

Run `terraform init` then `terraform apply`. You will first see syntax errors on
the `???`. Once those are filled, read the errors that remain: they tell which
block runs too early.

### ✅ Objective

1. No block keeps a `depends_on` that duplicates a reference it already
   carries.
2. Whenever a command needs data from another resource, it reads it through a
   reference, not through a hard-coded name.
3. Every order that no reference can express is declared, and only that one.
4. The `nom_livraison` output is the name drawn at random for the delivery, and
   `taille_publie` the length of the published content, as the data source reads
   it.

After your `apply`, `terraform plan` must propose nothing.

### 🧭 The rule that governs everything

> A block **never** declares in `depends_on` a resource it **already
> references** elsewhere.

The criterion: does the resource use any **data** from the upstream in its
arguments? If yes, a reference is enough. If no, and only then, `depends_on`.

### 🔍 Validation

```bash
dsoxlab check write-code-depends-on
```

Eight tests. They decode the JSON plan's `configuration` section, which exposes
for each block its `depends_on` and its expressions' `references`. The central
test refuses any `depends_on` duplicating a reference, wherever it is placed. No
test reads your `.tf`.
