# Générer les configurations des serveurs depuis un catalogue

Challenge du module **Écrire du code : répéter et contrôler**. Il croise les
gestes du module : `count` et `for_each`, expressions `for`, blocs dynamiques,
`lifecycle`, validation et data sources. La configuration de départ est déjà
appliquée : vous la reprenez sans recréer les serveurs. Le correcteur rejoue
le plan avec d'autres catalogues que le vôtre. Huit contrôles, seuil 70, aucun
indice.

| | |
|---|---|
| Poste | Terraform 1.17 sur le PATH, Ansible pour la préparation |
| Durée | environ 45 minutes |
| Page associée | [Challenge : générer depuis un catalogue](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/generer-depuis-un-catalogue/#mettre-en-pratique) |

```bash
dsoxlab run    tf-challenge-generer-depuis-un-catalogue
dsoxlab check  tf-challenge-generer-depuis-un-catalogue
dsoxlab submit tf-challenge-generer-depuis-un-catalogue
```

L'énoncé est dans `dsoxlab challenge`.
