# Reprendre une première configuration Terraform et l'appliquer

Challenge du module **Découvrir Terraform**. Il reprend les gestes du module
sur une configuration que vous n'avez pas écrite : formater, valider,
déclarer et verrouiller les providers, lire un fichier existant, appliquer,
puis vérifier qu'un second plan n'annonce plus rien. Sept contrôles, seuil 70,
aucun indice.

| | |
|---|---|
| Poste | Terraform 1.17 sur le PATH, accès au registre Terraform pour `init` |
| Durée | environ 30 minutes |
| Page associée | [Challenge : premier cycle Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/premier-cycle-terraform/#mettre-en-pratique) |

```bash
dsoxlab run    tf-challenge-premier-cycle-terraform
dsoxlab check  tf-challenge-premier-cycle-terraform
dsoxlab submit tf-challenge-premier-cycle-terraform
```

L'énoncé est dans `dsoxlab challenge`.
