# Challenge : reprendre une première configuration Terraform

## La situation

Une collègue a commencé la configuration du poste d'atelier, puis elle est
partie en congé. Son fichier `main.tf` doit tirer un nom de projet et un port
au hasard, puis écrire une fiche de projet dans `sortie/fiche.txt`. Cette
fiche reprend la liste de l'équipe, tenue à la main dans `equipe.txt`.

Rien n'a encore été lancé. Et en l'état, la configuration ne passe pas : elle
est mal formatée, une référence est cassée, et l'un des deux providers n'est
déclaré nulle part.

## Le cahier des charges

1. Le code est au **format canonique** de Terraform, sous-dossiers compris.
2. La configuration est **valide**. Corrigez la référence cassée sans
   renommer aucun objet ni changer ses arguments.
3. **Chaque provider** utilisé déclare sa source et une contrainte de version,
   et le lock file verrouille une version qui la respecte.
4. La configuration est **découpée en fichiers thématiques**, au moins trois :
   par exemple les versions, les données lues, les ressources et les sorties.
   Ce découpage ne change aucun objet : mêmes ressources, mêmes noms, mêmes
   arguments, même output `nom_projet`.
5. La configuration est **appliquée** : le nom, le port et la fiche existent,
   et la fiche porte bien la liste de l'équipe.
6. `equipe.txt` appartient à l'équipe. Terraform le **lit** sans en prendre la
   gestion : il ne doit ni le réécrire ni pouvoir le supprimer, et son contenu
   reste celui d'origine.
7. Un **second plan n'annonce plus rien**.

## Comment vous serez noté

Le challenge est noté sur l'état final, jamais sur les commandes tapées : codes
de retour de Terraform, plan converti en JSON, state et lock file. Les **sept
contrôles pèsent autant**. Le seuil est de **70 sur 100**.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-premier-cycle-terraform
dsoxlab submit tf-challenge-premier-cycle-terraform
```
