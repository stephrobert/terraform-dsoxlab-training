# Challenge : séparer dev et prod

## La situation

Le répertoire de travail est le dépôt git de l'équipe. Il contient :

- `plateforme/` : une stack appliquée qui publie le domaine des services
  (output `domaine`), et aussi un mot de passe d'administration que personne
  n'utilise ;
- `modules/service/` : le module partagé du service. Il écrit
  `sorties/<environnement>/service.conf`. N'y touchez pas ;
- `app/` : une seule configuration pour tous les environnements. Le
  workspace choisit les valeurs. Elle a été appliquée dans trois workspaces :
  `dev`, `prod` et `recette`. Le domaine y est écrit en dur ;
- `.gitignore` : il ignore le lock file, et laisse passer les states.

`recette` est un environnement abandonné. Dev et prod partagent le même code
et le même backend : une erreur de workspace suffit pour toucher la prod.

## Le cahier des charges

1. Dev et prod deviennent **deux configurations racine**, `envs/dev/` et
   `envs/prod/`, qui appellent `modules/service`.
2. Chacune a **son propre state** : `etats/dev.tfstate` et
   `etats/prod.tfstate`. L'emplacement vient d'un fichier
   `etat.local.tfbackend` dans chaque dossier, passé à `terraform init`. Il
   n'est pas écrit dans le code.
3. Chacune a **ses valeurs** dans un fichier `.tfvars` de son dossier : dev a
   1 instance de 512 Mo, prod 3 instances de 2048 Mo.
4. Chacune lit le domaine **dans le state de la plateforme**, au lieu de
   l'écrire en dur.
5. La plateforme ne garde plus le mot de passe d'administration : il ne doit
   plus figurer dans son state.
6. Le workspace `recette` est supprimé, et ses objets avec lui.
7. git ignore les states, et garde le lock file.

Les configurations sont appliquées, et un second plan n'annonce rien.

## Comment vous serez noté

Le challenge est noté sur les states, les configurations de backend, un
`plan -destroy` sur dev, le disque et `git check-ignore`. Les **sept
contrôles pèsent autant**. Le seuil est de **70 sur 100**.

Pour repartir de zéro, `dsoxlab reset tf-challenge-separer-dev-et-prod`.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-separer-dev-et-prod
dsoxlab submit tf-challenge-separer-dev-et-prod
```
