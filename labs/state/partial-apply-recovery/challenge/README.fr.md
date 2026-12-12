# Terminer le déploiement des commandes

## La situation

**Sous-objectifs d'examen visés : 1c (apply et ses options, Professional) et
1e (gérer le state et importer, Professional).**

Le service des commandes se déploie par Terraform : un montage KV
`commandes`, sa configuration `commandes/config`, un montage `journal` et une
politique `commandes-ecriture` qui donne accès aux deux montages. Un collègue a
enregistré le plan dans `plan-avant.tfplan`, puis l'a appliqué. L'apply s'est
arrêté en route, avec le code 1.

Entre-temps, l'équipe d'exploitation avait déjà créé à la main un montage
`journal` dans Vault. C'est le bon : d'autres services y écrivent déjà.

Dans le même Vault, l'équipe RH a son propre montage `rh`, qui ne concerne pas
ce déploiement.

## Capacité visée

Après un apply partiellement échoué, établir ce qui existe vraiment, puis
terminer le changement par un nouveau plan relu, sans recréer ce qui a réussi
et sans repartir d'un state vide.

## 🎯 Challenge : terminer le déploiement

### 📦 Le point de départ

`challenge/work` contient :

| Fichier | Ce qu'il porte |
| --- | --- |
| `versions.tf`, `providers.tf` | le provider Vault, déjà réglé sur le serveur du lab |
| `main.tf` | les quatre objets du service des commandes |
| `terraform.tfstate` | le state, tel que l'apply interrompu l'a laissé |
| `plan-avant.tfplan` | le plan enregistré avant l'apply |

Le serveur Vault répond sur `http://127.0.0.1:8200`, jeton `root`.

### ✅ Objectif

Le déploiement des commandes est terminé, et Terraform gère ses quatre objets.

### 📋 Ce qu'il faut obtenir

1. Le montage `commandes` est celui que l'apply a créé : il n'a pas été recréé.
2. Le montage `journal` est géré par Terraform, et c'est celui de l'équipe
   d'exploitation.
3. Le state est le même state, qui a avancé : pas un state vide, pas un state
   neuf, pas une sauvegarde remise en place.
4. Le montage `rh` et son secret `rh/paie` n'ont pas bougé.
5. La politique `commandes-ecriture` existe, couvre les deux montages, et
   Terraform la gère.
6. Un nouveau `terraform plan` n'annonce plus aucun changement.

### ⚠️ Le cœur du sujet

| Ce que vous voulez | Ce qu'il faut |
| --- | --- |
| Savoir où l'apply s'est arrêté | lire le state **et** Vault, pas seulement le message d'erreur |
| Finir le changement | un nouveau plan, relu avant l'apply |
| Un objet qui existe hors du state | décider s'il est le bon avant d'agir |

Un montage KV recréé est un montage vide.

### 🔍 Validation

`dsoxlab check state-partial-apply-recovery` vérifie, par exécution :

- l'accessor de chaque montage : Vault en tire un nouveau à chaque création ;
- le lineage et le serial du state ;
- le secret de l'équipe RH, lu dans Vault ;
- le texte de la politique, lu dans Vault, et les adresses du state ;
- un nouveau plan, qui ne doit rien annoncer.

Aucun test n'ouvre vos fichiers `.tf`.

Une erreur irréparable, comme un montage recréé ou un state perdu, se rattrape
par `dsoxlab reset state-partial-apply-recovery`, qui remet le terrain à neuf.

Bloqué ? `dsoxlab hint state-partial-apply-recovery`.
