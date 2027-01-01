# Source explicite et alias de provider

## 🎯 Challenge : source explicite et alias

### Point de départ

`challenge/work` contient un projet incomplet, `versions.tf` et `main.tf`, tous
deux troués (`???`). Seul le provider `random` de HashiCorp est utilisé, et le
lab tourne sans réseau. `terraform apply` échoue en l'état.

### ✅ Objectif

1. **`versions.tf`** : la source du provider `random` est écrite
   explicitement, même si Terraform sait compléter ce préfixe pour un provider
   HashiCorp.
2. **`main.tf`, second bloc `provider`** : il devient une seconde
   configuration du même provider, nommée `secondaire`.
3. **`main.tf`, `random_pet.autre`** : cette ressource est servie par la
   configuration `secondaire`. `random_pet.defaut` reste sur la configuration
   par défaut : n'y touchez pas.

Après `apply`, un second `terraform plan` ne doit plus rien proposer.

### 🧭 Ce que le lab vous fait constater

- **La source explicite se résout** en une adresse complète, registre compris.
- **Une seconde configuration** du même provider ne sert une ressource que si
  cette ressource la désigne.
- **Le câblage se lit dans le plan JSON** (`provider_config`,
  `provider_config_key`), jamais dans vos `.tf`.

### 🔍 Validation

```bash
dsoxlab check write-code-providers
```

Cinq tests lisant `terraform version -json`, le plan JSON et `show -json` : la
source résolue, la configuration `secondaire` déclarée, le câblage des deux
ressources, leur présence, et l'idempotence. Aucun ne lit vos `.tf`.
