# Challenge : décrire et paramétrer un stand de démonstration

## La situation

L'équipe de Nantes prépare un stand de démonstration pour les salons. Sa
configuration Terraform, dans `main.tf`, tire un thème et un jeton d'accès au
hasard, écrit l'affiche et le programme du stand dans `stand/`, archive le
programme dans `archives/`, puis contrôle que le programme est bien écrit.

Tout y est écrit en dur pour le salon de Nantes : le nom `stand-nantes-2027`
revient partout, le nombre d'écrans aussi. L'équipe a déjà posé ses valeurs
dans `terraform.tfvars`, mais aucune variable ne les lit encore. Le prochain
salon a lieu à Lyon, et c'est lui qu'il faut déployer.

## Le cahier des charges

1. La configuration lit trois variables : `evenement` (texte), `annee` et
   `nb_ecrans` (nombres). Un nombre d'écrans hors de 1 à 6 est **refusé au
   plan**, avant toute création, tout comme une valeur qui n'est pas un nombre.
2. Le nom du stand vaut `<evenement>-<annee>`. Il est **calculé une seule
   fois**, et tout ce que la configuration nomme en part : le thème et les
   trois fichiers. Aucun nom d'événement n'est plus écrit dans les `.tf`.
3. Un fichier **`prod.tfvars`** porte les valeurs de Lyon : `evenement` vaut
   `stand-lyon` et `nb_ecrans` vaut `5`. L'année reste celle de
   `terraform.tfvars`, que vous ne modifiez pas.
4. La configuration est **appliquée avec les valeurs de prod**.
5. L'archive du programme passe par la configuration du provider `local`
   d'alias `archives`. Les deux autres fichiers restent sur la configuration
   par défaut.
6. Le dossier exige **Terraform 1.15 ou plus récent**, et le provider `random`
   est épinglé **exactement** sur la version **3.9.1**.
7. Deux outputs : **`jeton`**, la valeur du jeton, qui ne doit jamais
   s'afficher en clair dans un `plan` ou un `apply` ; **`stand`**, un objet qui
   porte `prefixe` (le nom du stand) et `ecrans` (le nombre d'écrans).
8. Un seul **`depends_on`** reste : celui qu'aucune référence ne peut
   remplacer. Ne modifiez pas la commande du contrôle.

## Comment vous serez noté

Le challenge est noté sur l'état final : plan converti en JSON, state,
outputs et lock file. Le correcteur rejoue aussi le plan avec ses propres
valeurs, valides et invalides. Les **sept contrôles pèsent autant**. Le seuil
est de **70 sur 100**.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-decrire-et-parametrer
dsoxlab submit tf-challenge-decrire-et-parametrer
```
