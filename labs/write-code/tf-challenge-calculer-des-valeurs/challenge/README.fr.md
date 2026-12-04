# Challenge : calculer les valeurs d'un service depuis ses données

## La situation

Chaque équipe décrit son service dans un fichier de données,
`service.auto.tfvars.json`, lu par la variable `service` : un nom tel que
l'équipe l'a saisi, une plage réseau, un environnement, et parfois un contact.
À partir de là, il faut des noms propres, des sous-réseaux, une taille et un
contact.

Un collègue a tout calculé à la main pour le portail clients, dans
`outputs.tf`. C'est juste pour ce service-là, et faux pour tous les autres. Il
faut que Terraform fasse ce calcul.

## Le cahier des charges

Les outputs gardent leurs noms et leur forme. Leurs valeurs se calculent à
partir de `var.service`, pour n'importe quel service.

1. **`noms`** : `service` est le nom débarrassé de ses espaces au début et à la
   fin, en minuscules, chaque espace remplacé par un tiret. `application` vaut
   `<service>-<environnement>-app` et `base` vaut
   `<service>-<environnement>-db`.
2. **`sous_reseaux`** : trois sous-réseaux découpés dans la plage, chacun avec
   8 bits de préfixe de plus qu'elle. `web` est le numéro 1, `app` le numéro 2,
   `base` le numéro 3.
3. **`taille`** : en `prod`, 3 instances de 4096 Mo. Dans tout autre
   environnement, 1 instance de 1024 Mo. `instances` et `memoire_mo` sont des
   nombres.
4. **`contact`** : le contact du service, ou `equipe-plateforme` quand le
   fichier de données n'en donne pas.
5. **`extrait`** : un nouvel output, le texte au format `.tfvars` qui porte
   `service` (le nom normalisé) et `environnement`, les `=` alignés. Ce
   texte est calculé, pas écrit à la main. Piste : une fonction définie par
   un provider le produit directement.
6. Aucune valeur du portail clients n'est écrite dans les `.tf`. Ne modifiez
   pas `service.auto.tfvars.json`.

La configuration est appliquée avec le fichier de données fourni.

## Comment vous serez noté

Le challenge est noté sur les outputs appliqués, puis sur les outputs prévus
quand le correcteur rejoue le plan avec d'autres services que le vôtre. Les
**six contrôles pèsent autant**. Le seuil est de **70 sur 100**.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-calculer-des-valeurs
dsoxlab submit tf-challenge-calculer-des-valeurs
```
