# Livrer un secret sans laisser de trace

Challenge du module **Écrire du code : protéger et soigner le code**. Il
croise les gestes du module : `sensitive`, ressources éphémères, arguments
write-only et secrets lus dans Vault. La configuration de départ est déjà
appliquée, et elle laisse des secrets partout. Le correcteur lit Vault, le
state, un plan qu'il sauvegarde lui-même et vos fichiers. Cinq contrôles,
seuil 70, aucun indice.

| | |
|---|---|
| Poste | Terraform 1.17 sur le PATH, Docker pour le serveur Vault, Ansible pour la préparation |
| Durée | environ 40 minutes |
| Page associée | [Challenge : livrer un secret sans trace](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/livrer-un-secret-sans-trace/#mettre-en-pratique) |

```bash
dsoxlab run    tf-challenge-livrer-un-secret-sans-trace
dsoxlab check  tf-challenge-livrer-un-secret-sans-trace
dsoxlab submit tf-challenge-livrer-un-secret-sans-trace
```

L'énoncé est dans `dsoxlab challenge`.
