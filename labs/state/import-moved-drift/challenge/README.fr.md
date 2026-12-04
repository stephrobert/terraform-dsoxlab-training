# Adopter la paie et ranger les archives, sans rien recréer

## La situation

**Sous-objectifs d'examen visés : 7a (importer, Associate) et 3d (importer,
Professional).**

L'équipe paie a monté son coin de Vault à la main, avant Terraform : un montage
KV `paie`, un secret de connexion `paie/config` et une politique
`paie-lecture`. Un collègue a écrit le contrat de gestion qui doit les reprendre
(`paie.tf`), d'après la documentation de l'équipe. Il ne l'a pas appliqué.

Dans le même dépôt, le montage `archives` est géré par Terraform depuis le
début, à la racine. Il doit passer par le module commun `./modules/coffre`,
comme le montage de la paie. Une autre équipe y range des rapports : le
recréer les effacerait.

## Capacité visée

Adopter des objets qui existent déjà sans les recréer ni les modifier à
l'aveugle, puis changer leur adresse dans le code sans toucher aux objets
eux-mêmes.

## 🎯 Challenge : adopter la paie, ranger les archives

### 📦 Le point de départ

`challenge/work` contient :

| Fichier | Ce qu'il porte |
| --- | --- |
| `versions.tf`, `providers.tf` | le provider Vault, déjà réglé sur le serveur du lab |
| `archives.tf` | le montage `archives`, géré à la racine, déjà appliqué |
| `paie.tf` | le contrat de la paie : le montage par le module, la politique lue dans un fichier |
| `politiques/paie-lecture.hcl` | le texte de la politique, **selon la documentation** |
| `modules/coffre/main.tf` | le module commun : un montage KV version 2 |

Le serveur Vault répond sur `http://127.0.0.1:8200`, jeton `root`.

**N'appliquez rien avant d'avoir lu le plan.** Le contrat de la paie décrit des
objets qui existent déjà, et la documentation n'est plus à jour.

### ✅ Objectif

Faire gérer par Terraform les trois objets de la paie, tels qu'ils sont dans
Vault, et le montage des archives par le module commun, sans recréer aucun
objet.

### 📋 Ce qu'il faut obtenir

1. Le montage `paie` est géré à l'adresse `module.paie.vault_mount.this`, et
   c'est le montage d'origine.
2. Le secret `paie/config` est géré par Terraform, et son contenu n'a pas
   changé.
3. La politique `paie-lecture` est gérée par Terraform, et garde le texte
   qu'elle avait dans Vault.
4. Le montage des archives est géré à l'adresse
   `module.archives.vault_mount.this`, plus à `vault_mount.archives`. C'est le
   montage d'origine, et le rapport `rapport-2025` qu'il porte est toujours là.
5. `terraform plan` n'annonce plus aucun changement.

### ⚠️ Le cœur du sujet

| Ce que vous voulez | Ce qu'il faut |
| --- | --- |
| Reprendre un objet qui existe | l'adopter, jamais le créer |
| Changer l'adresse d'un objet géré | le dire à Terraform, sinon il détruit puis recrée |
| Code et Vault qui divergent | décider qui a raison avant d'appliquer |

Un montage KV recréé est un montage vide.

### 🔍 Validation

`dsoxlab check state-import-moved-drift` vérifie, par exécution :

- l'accessor de chaque montage : Vault en tire un nouveau à chaque création ;
- le contenu du secret de la paie et le texte de la politique, lus dans Vault ;
- les adresses du state ;
- un plan enregistré par le correcteur, qui ne doit rien annoncer ;
- un contrôle de comportement : votre configuration, planifiée dans une copie
  sans state, crée le montage des archives. Votre travail n'est pas touché.

Aucun test n'ouvre vos fichiers `.tf`.

Une erreur irréparable, comme un montage recréé ou une politique écrasée, se
rattrape par `dsoxlab reset state-import-moved-drift`, qui remet le terrain à
neuf.

Bloqué ? `dsoxlab hint state-import-moved-drift`.
