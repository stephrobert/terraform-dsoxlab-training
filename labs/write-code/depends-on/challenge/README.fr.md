# Depends_on ne se pose pas là où une référence suffit

## 🎯 Challenge : nettoyer les dépendances d'une livraison

### Point de départ

`challenge/work` orchestre une petite livraison : un manifeste JSON, un socle
qui prépare un répertoire, une publication qui copie le manifeste, et une
lecture du fichier publié. `terraform.tf` et `variables.tf` sont **complets, à
ne pas modifier**. Le reste mélange les deux erreurs opposées : un `depends_on`
**de trop**, et des dépendances **cachées** qui manquent.

Trois fichiers sont à corriger : `main.tf`, `data.tf` et `outputs.tf`. Les
`???` marquent les valeurs à écrire.

Lancez `terraform init` puis `terraform apply`. Vous verrez d'abord des erreurs
de syntaxe sur les `???`. Une fois ceux-ci remplis, lisez les erreurs qui
restent : elles disent quel bloc s'exécute trop tôt.

### ✅ Objectif

1. Aucun bloc ne garde un `depends_on` qui double une référence qu'il porte
   déjà.
2. Chaque fois qu'une commande a besoin d'une donnée d'une autre ressource, elle
   la lit par une référence, pas par un nom écrit en dur.
3. Chaque ordre qu'aucune référence ne peut exprimer est déclaré, et seulement
   celui-là.
4. L'output `nom_livraison` vaut le nom tiré au sort pour la livraison, et
   `taille_publie` la longueur du contenu publié, tel que la data source le lit.

Après votre `apply`, `terraform plan` ne doit plus rien proposer.

### 🧭 La règle qui gouverne tout

> Un bloc ne déclare **jamais** en `depends_on` une ressource qu'il **référence
> déjà** par ailleurs.

Le critère : la ressource utilise-t-elle une **donnée** de l'amont dans ses
arguments ? Si oui, une référence suffit. Si non, et seulement alors,
`depends_on`.

### 🔍 Validation

```bash
dsoxlab check write-code-depends-on
```

Huit tests. Ils décodent la section `configuration` du plan JSON, qui expose pour
chaque bloc ses `depends_on` et les `references` de ses expressions. Le test
central refuse tout `depends_on` qui double une référence, où qu'il soit posé.
Aucun test ne lit vos `.tf`.
