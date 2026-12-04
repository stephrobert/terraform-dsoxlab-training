# Challenge : reprendre un state sans rien recréer

## La situation

La plateforme a été appliquée avec son ancien code. Son state local,
`terraform.tfstate`, connaît le nom du service, deux nœuds, la consigne
d'astreinte et le rapport d'exploitation 2025.

Depuis, l'équipe a changé plusieurs choses sans passer par Terraform :

- le code a été **réorganisé** (`main.tf`) : le nom du service s'appelle
  désormais `random_pet.nom`, et les nœuds sont `random_id.noeud["alpha"]`
  (l'ancien premier nœud) et `random_id.noeud["beta"]` (l'ancien second) ;
- un jeton a été **créé à la main**. Sa valeur est dans `adoption/jeton.txt`,
  et le code le déclare déjà en `random_string.jeton` ;
- le rapport `archive/rapport-2025.txt` ne doit plus être géré par Terraform,
  mais il doit **rester sur le disque** ;
- la consigne `consigne/astreinte.txt` a été **corrigée à la main**. La
  correction est la bonne ;
- `backend.tf` déclare un backend `local` dont l'emplacement n'est pas écrit
  dans le code.

## Le cahier des charges

1. Avant toute opération, une **sauvegarde** du state est prise dans
   `sauvegardes/avant-reprise.tfstate`.
2. Le state vit désormais dans `etats/plateforme.tfstate`. Cet emplacement
   vient d'un fichier `etat.local.tfbackend` passé à `terraform init`, jamais
   du code. C'est le même state qu'avant : il n'est pas recommencé.
3. Le nom du service et les deux nœuds gardent leurs valeurs, à leurs
   nouvelles adresses. Aucun objet n'est recréé.
4. Le jeton est dans le state avec sa valeur d'origine.
5. Le rapport 2025 sort du state et reste sur le disque, inchangé.
6. La correction de la consigne est acceptée : le fichier la garde, et le
   state la porte.
7. Un `terraform plan` n'annonce plus rien.

Ne modifiez ni `adoption/jeton.txt`, ni `consigne/astreinte.txt`, ni
`archive/rapport-2025.txt`.

## Comment vous serez noté

Le challenge est noté sur le state, la configuration du backend, le disque et
deux plans (`plan` et `plan -refresh-only`). Les **sept contrôles pèsent
autant**. Le seuil est de **70 sur 100**.

Un objet recréé ne se rattrape pas : sa valeur d'origine est perdue. Pour
repartir de zéro,
`dsoxlab reset tf-challenge-reprendre-un-state-sans-rien-recreer`.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-reprendre-un-state-sans-rien-recreer
dsoxlab submit tf-challenge-reprendre-un-state-sans-rien-recreer
```
