# Reprendre un state sans rien recréer

Challenge du module **State**. Il croise les gestes du module : backends et
configuration partielle, sauvegarde, déplacement d'adresses, adoption d'un
objet existant, sortie de gestion et diagnostic d'une dérive. La plateforme
est déjà appliquée : vous la reprenez sans recréer aucun objet. Sept
contrôles, seuil 70, aucun indice.

| | |
|---|---|
| Poste | Terraform 1.17 sur le PATH, Ansible pour la préparation |
| Durée | environ 45 minutes |
| Page associée | [Challenge : reprendre un state sans rien recréer](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/reprendre-un-state-sans-rien-recreer/#mettre-en-pratique) |

```bash
dsoxlab run    tf-challenge-reprendre-un-state-sans-rien-recreer
dsoxlab check  tf-challenge-reprendre-un-state-sans-rien-recreer
dsoxlab submit tf-challenge-reprendre-un-state-sans-rien-recreer
```

L'énoncé est dans `dsoxlab challenge`.
