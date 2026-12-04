# Contraintes de version et lock file

## 🎯 Challenge : contraindre et verrouiller les versions

### Point de départ

`challenge/work` contient `terraform.tf` (troué) et `main.tf` (fourni, deux
ressources triviales pour tirer les providers `local` et `random`).
`terraform init` échoue en l'état.

### ✅ Objectif

Complétez les trois contraintes de `terraform.tf` :

1. **`required_version`** : Terraform `1.15.0` ou toute version plus récente.
   Le bloc `terraform` n'accepte **aucune** variable (`Variables not allowed`).
2. **`local`** : la version `2.5.1`, et aucune autre, même une correction.
3. **`random`** : toute version de la série 3 à partir de `3.6`, corrections
   comprises, mais **jamais** une 4.

Après `apply`, un second `terraform plan` ne doit plus rien proposer.

### 🧭 Ce que le lab vous fait constater

- **Une contrainte exacte** fait résoudre `local` pile à `2.5.1`.
- **Une contrainte de série** garde `random` dans la série `3.x`.
- **Le lock file** enregistre des empreintes `h1:` et se committe.

### 🔍 Validation

```bash
dsoxlab check write-code-version-constraints
```

Quatre tests lisant `terraform version -json`, le lock file et des codes retour :
la version exacte de `local`, la série de `random`, les empreintes `h1:` du lock,
et l'idempotence. Aucun ne lit vos `.tf`.
