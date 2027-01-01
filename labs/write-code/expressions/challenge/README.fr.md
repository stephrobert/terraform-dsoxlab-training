# Ce que les expressions calculent vraiment

## 🎯 Challenge : écrire des expressions qui calculent juste

### Point de départ

`challenge/work` contient un projet cohérent mais incomplet. `versions.tf` et
`variables.tf` sont **fournis, à ne pas modifier** : `seuil` (number) vaut 3,
`perm_forcee` (string) vaut `""` par défaut. `main.tf` déclare `random_pet.hote`
et `local_file.marqueur`, mais le `file_permission` de ce dernier est un `???`.
`outputs.tf` est troué sur quatre outputs. `terraform apply` échoue en l'état.

### ✅ Objectif

1. **`main.tf`, `file_permission`** : la permission devient facultative. Quand
   `perm_forcee` vaut `""`, l'argument est omis, comme s'il n'était pas écrit.
   Sinon, il prend la valeur de `perm_forcee`.
2. **`ref_hote`** : l'id de `random_pet.hote`.
3. **`egalite_stricte`** : le résultat de la comparaison entre `var.seuil` et
   la **chaîne** `"3"`.
4. **`calcul`** : `1` plus le double de `var.seuil`, en une seule expression,
   et de type nombre.
5. **`perm_effective`** : la permission réellement appliquée à
   `local_file.marqueur`, lue sur la ressource.

Après `apply`, un second `terraform plan` ne doit plus rien proposer.

### 🧭 Ce que le lab vous fait constater

- **La comparaison `==` et l'arithmétique** ne traitent pas les types de la même
  façon.
- **L'ordre d'évaluation** d'une expression sans parenthèses décide du résultat.
- **Un argument omis** prend la valeur par défaut du provider, qu'on lit ensuite
  dans le state.

### 🔍 Validation

```bash
dsoxlab check write-code-expressions
```

Six tests lisant `terraform show -json`, `output -json` et des codes retour : la
référence à la ressource, l'égalité, le calcul (et son type nombre), l'omission
de la permission (sa valeur par défaut, puis une permission forcée), et
l'idempotence. Aucun ne lit vos `.tf`.
