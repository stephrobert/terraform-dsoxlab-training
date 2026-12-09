# Count indexe par position, et la position ment

## 🎯 Challenge : choisir count ou for_each, et le prouver

### Point de départ

`challenge/work` déclare un petit projet. `terraform.tf` et `variables.tf` sont
**complets, à ne pas modifier**. Trois variables pilotent le tout : `sites`
(un `list(string)`, `["intranet", "extranet", "wiki"]`), `runners` (un nombre, `3`) et
`audit` (un booléen, `false`).

`main.tf` livre la **version count applicable** de `local_file.site`,
volontairement. `runners.tf`, `audit.tf` et `outputs.tf` arrivent troués
(`???`).

### ✅ Objectif

**Lancez d'abord `init` puis `apply`** sur la version count : vous avez alors
`site[0]`, `[1]`, `[2]` dans l'état. Un `plan -var 'sites=["intranet","wiki"]'`
montre le piège : retirer un site en recrée un autre.

Ensuite :

1. **Migrez `local_file.site`** vers `for_each` keyé par nom, et ajoutez les
   blocs `moved` pour que la migration ne détruise rien.
2. **`random_pet.runner`** : des copies interchangeables, donc
   `count = var.runners`.
3. **`local_file.audit`** : optionnel, donc `count = var.audit ? 1 : 0`.
4. **Sorties** : `noms_runners` (splat sur les runners), `chemins_sites` (une
   expression `for` sur la map des sites, car le splat ne s'applique pas à
   `for_each`), `audit` (`one()` sur l'audit 0-ou-1).

Après votre apply final, un second `terraform plan` ne doit plus rien proposer.

### 🧭 Le piège à éviter

- **`count` indexe par entier, `for_each` par clé.** Retirer un élément du milieu
  d'une liste `count` décale tous les suivants.
- **Un bloc ne porte jamais les deux** : `count` et `for_each` ensemble lèvent
  `Invalid combination of "count" and "for_each"`.
- **Migrer sans `moved`** détruit et recrée toutes les instances.

### 🔍 Validation

```bash
dsoxlab check write-code-count
```

Huit tests lisant `terraform show -json` et `output -json` : le type d'index des
instances `site`, les actions du plan au retrait, la migration non
destructrice (une preuve `moved` reconstruite depuis `challenge/reference/`), la
réduction de count, l'audit conditionnel, et l'idempotence. Aucun ne lit vos
`.tf`.
