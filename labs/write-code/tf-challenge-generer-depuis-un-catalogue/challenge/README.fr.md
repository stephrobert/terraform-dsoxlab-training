# Challenge : générer les configurations des serveurs depuis un catalogue

## La situation

Une équipe décrit ses rôles de serveur dans `roles.auto.tfvars.json` : pour
chaque rôle, s'il est actif et quels paquets installer. Terraform en tire, pour
chaque rôle, un identifiant de serveur (`random_id.serveur`) et un fichier
user-data cloud-init (`user-data/<rôle>.cfg`). Un identifiant de flotte
(`random_id.flotte`) est commun à tous.

La configuration a été appliquée telle quelle. Elle range les serveurs par
position, et cela pose trois problèmes :

- retirer un rôle du catalogue décale tous ceux qui le suivent, qui changent
  alors d'identifiant ;
- le rôle `batch` est désactivé, mais il a quand même son serveur et son
  fichier ;
- les paquets d'un rôle tiennent dans une seule partie cloud-init, et le
  fuseau horaire est écrit en dur.

## Le cahier des charges

1. Chaque serveur est identifié par le **nom de son rôle** :
   `random_id.serveur`, `local_file.user_data` et `data.cloudinit_config.role`
   gardent ces noms, et leurs instances se désignent par le nom du rôle.
2. Les serveurs des rôles actifs **gardent leur identifiant** actuel. Aucun
   n'est recréé. Les fichiers user-data, eux, peuvent être réécrits.
3. Un rôle **désactivé** n'a ni serveur ni fichier user-data.
4. Retirer un rôle du catalogue ne doit détruire que l'identifiant de ce rôle.
5. Chaque user-data contient la partie commune `00-commun`, puis **une partie
   cloud-init par paquet** du rôle, qui installe ce seul paquet. Le nombre de
   parties suit la liste des paquets.
6. L'identifiant de la flotte ne doit jamais pouvoir être détruit : Terraform
   refuse de le faire, même sur un `terraform destroy`.
7. Un catalogue qui contient un nom de paquet avec une majuscule ou une espace
   est refusé avant toute création, avec un message qui le dit.
8. Le fuseau horaire de la partie commune est lu dans `commun/fuseau.txt`. Il
   n'est plus écrit dans le code.

Ne modifiez ni `roles.auto.tfvars.json` ni `commun/fuseau.txt`. La
configuration est appliquée, et un second plan n'annonce rien.

## Comment vous serez noté

Le challenge est noté sur le state, sur le disque, puis sur des plans que le
correcteur rejoue sans rien appliquer : avec un rôle en moins, avec des paquets
en plus, avec un paquet mal écrit, et avec un autre fuseau. Les **huit
contrôles pèsent autant**. Le seuil est de **70 sur 100**.

Un serveur recréé ne se rattrape pas : son identifiant d'origine est perdu.
Pour repartir de zéro, `dsoxlab reset tf-challenge-generer-depuis-un-catalogue`.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-generer-depuis-un-catalogue
dsoxlab submit tf-challenge-generer-depuis-un-catalogue
```
