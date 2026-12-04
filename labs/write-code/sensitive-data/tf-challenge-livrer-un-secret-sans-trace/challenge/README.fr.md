# Challenge : livrer un secret sans laisser de trace

## La situation

L'application de facturation lit sa configuration dans Vault, à l'emplacement
`secret/facturation/config` : le mot de passe de sa base (`mot_de_passe`) et
son jeton d'API de paiement (`jeton`). C'est Terraform qui écrit ce secret.

La configuration a été appliquée telle quelle, et elle pose trois problèmes :

- le mot de passe est conservé dans le state, et un output le recopie ;
- le jeton est écrit en clair dans `jeton.auto.tfvars`, et il est **périmé** :
  le partenaire de paiement en a remis un nouveau, rangé dans Vault à
  l'emplacement `secret/partenaires/facturation`, clé `jeton` ;
- le secret de l'application finit lui aussi dans le state, et dans tout plan
  sauvegardé.

Le serveur Vault de développement tourne sur `http://127.0.0.1:8200`, jeton
`root`. Le provider est déjà configuré dans `providers.tf`.

## Le cahier des charges

1. `secret/facturation/config` porte un mot de passe d'au moins 24 caractères
   et le jeton **actuel** du partenaire.
2. Ni le mot de passe ni le jeton n'atteignent le state. Aucun output ne les
   porte, même masqué.
3. Ni l'un ni l'autre n'apparaissent dans un plan sauvegardé
   (`terraform plan -out`, relu par `terraform show -json`).
4. Une fois la reprise appliquée, faites **tourner le mot de passe une fois** :
   le secret reçoit un nouveau mot de passe par une nouvelle version de
   l'envoi. Le secret `secret/facturation/config` n'est jamais recréé : il est
   mis à jour, et son historique est conservé.
5. Aucun fichier du dossier ne porte un des secrets, ni l'ancien jeton. La
   sauvegarde du state compte.

Ne touchez pas au secret du partenaire. La configuration est appliquée, et un
second plan n'annonce rien.

## Comment vous serez noté

Le challenge est noté dans Vault, dans le state, dans un plan que le
correcteur sauvegarde lui-même et sur le disque. Les **cinq contrôles pèsent
autant**. Le seuil est de **70 sur 100**.

Un secret recréé ne se rattrape pas : son historique est perdu. Pour repartir
de zéro, `dsoxlab reset tf-challenge-livrer-un-secret-sans-trace`.

Aucun indice n'est proposé : les leçons du module ont tout enseigné.

```bash
dsoxlab check  tf-challenge-livrer-un-secret-sans-trace
dsoxlab submit tf-challenge-livrer-un-secret-sans-trace
```
