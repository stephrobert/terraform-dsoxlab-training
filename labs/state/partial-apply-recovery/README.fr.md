# Reprendre un apply partiellement échoué

Un `terraform apply` ne s'arrête pas proprement à la première erreur : ce qui a
été créé avant l'erreur existe, et le state le sait. Ce qui a échoué n'existe
pas pour Terraform. Ce qui en dépendait n'a pas été tenté. Pour reprendre, on
lit d'abord ces trois états, puis on termine le changement par un nouveau plan,
relu, sans recréer ce qui a réussi et sans toucher au state à la main.

Le cours travaille sur des montages Vault `catalogue`, `stock`, `promo` et
`soldes`, dans un dossier à part. Le challenge porte sur un autre déploiement.

Page associée : [Reprendre un apply partiellement échoué](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/reprendre-apply-partiellement-echoue/).

## 🔧 Avant de commencer

Le lab s'appuie sur un serveur Vault de développement, démarré par `dsoxlab`
dans un conteneur Docker, et sur Terraform 1.17. Lancez le lab depuis votre
poste, s'il ne l'est pas déjà dans l'espace de formation (TUI) :

```bash
dsoxlab run state-partial-apply-recovery
```

Vous êtes dans le dossier du challenge. N'y touchez pas pendant le cours.

## 📚 1. Préparer le dossier du cours

Copiez les deux fichiers qui décrivent Terraform et la connexion à Vault, puis
passez dans le dossier du cours :

```bash
mkdir ~/cours-reprise
cp versions.tf providers.tf ~/cours-reprise/
cd ~/cours-reprise
```

Un collègue a déjà créé à la main, dans Vault, un montage `stock`. Faites de
même. Créez d'abord `montage.json`, d'une seule ligne :

```text
{"type": "kv-v2"}
```

Puis envoyez-le à l'API de Vault. `-X POST` crée l'objet, `-H` passe le jeton,
`--data-binary @montage.json` envoie le contenu du fichier :

```bash
curl -s -X POST -H "X-Vault-Token: root" --data-binary @montage.json http://127.0.0.1:8200/v1/sys/mounts/stock
```

Aucune sortie : Vault a créé le montage. Relisez-le, sans `-X` cette fois :

```bash
curl -s -H "X-Vault-Token: root" http://127.0.0.1:8200/v1/sys/mounts/stock
```

Extrait :

```text
..."accessor":"kv_e52ce4e2",...
```

Vous obtenez une autre valeur, et les champs arrivent dans un ordre qui change
d'un appel à l'autre. Notez votre accessor : vous en aurez besoin plus loin.

Vault donne à chaque montage un `accessor` neuf à sa création. Deux montages
de même chemin, l'un supprimé puis l'autre recréé, n'ont jamais le même : c'est
le témoin qu'un objet n'a pas été recréé.

Écrivez maintenant `main.tf`. Il déclare deux montages et une politique qui
dépend des deux :

```hcl
resource "vault_mount" "catalogue" {
  path = "catalogue"
  type = "kv-v2"
}

resource "vault_mount" "stock" {
  path = "stock"
  type = "kv-v2"
}

resource "vault_policy" "catalogue_ecriture" {
  name   = "catalogue-ecriture"
  policy = <<-EOT
    path "${vault_mount.catalogue.path}/data/*" {
      capabilities = ["create", "update", "read"]
    }
    path "${vault_mount.stock.path}/data/*" {
      capabilities = ["read"]
    }
  EOT
}
```

`type = "kv-v2"` est un raccourci : Vault enregistre le montage avec
`"type":"kv"` et `"options":{"version":"2"}`, ce que montre la réponse de
`curl` à l'étape 1. Les deux écritures désignent le même moteur de secrets.

Initialisez :

```bash
terraform init
```

## 📚 2. Enregistrer un plan

Enregistrez le plan avant de l'appliquer. `-out` le range dans un fichier :

```bash
terraform plan -out=avant.tfplan
```

Extrait :

```text
Plan: 3 to add, 0 to change, 0 to destroy.

Saved the plan to: avant.tfplan
```

## 📚 3. Provoquer l'échec

Le montage `stock` existe déjà dans Vault, mais Terraform ne le sait pas.
Prédisez : après l'apply suivant, combien d'objets du plan existeront ?

```bash
terraform apply
```

Répondez `yes`. Puis lisez le code de sortie :

```bash
echo $?
```

**Réponse :**

Fin de la sortie :

```text
vault_mount.catalogue: Creating...
vault_mount.stock: Creating...
vault_mount.catalogue: Creation complete after 0s [id=catalogue]

Error: error writing to Vault: Error making API request.

URL: POST http://127.0.0.1:8200/v1/sys/mounts/stock
Code: 400. Errors:

* path is already in use at stock/
```

```text
1
```

Un seul : `catalogue`. `stock` a échoué, parce que le chemin est pris. La
politique, qui dépend de `stock`, n'a pas été tentée. Le code 1 dit l'échec,
mais pas ce qui a réussi.

## 📚 4. Lire ce qui existe vraiment

Prédisez : que contient le state ?

```bash
terraform state list
```

**Réponse :**

```text
vault_mount.catalogue
```

Seul l'objet créé y est. Lisez son accessor dans le state :

```bash
terraform state show vault_mount.catalogue
```

Extrait :

```text
resource "vault_mount" "catalogue" {
    accessor                     = "kv_44beed6d"
    id                           = "catalogue"
    path                         = "catalogue"
    type                         = "kv-v2"
```

À vous : lisez le même montage dans Vault, avec la commande `curl` de l'étape 1,
et comparez les deux accessors.

**Réponse :**

```bash
curl -s -H "X-Vault-Token: root" http://127.0.0.1:8200/v1/sys/mounts/catalogue
```

La réponse porte le même accessor que le state, ici `"accessor":"kv_44beed6d"` :
le state et Vault parlent du même objet. Ce qui a réussi est en ordre.

## 📚 5. Le plan enregistré avant l'échec

Prédisez : peut-on appliquer `avant.tfplan` pour terminer ?

```bash
terraform apply avant.tfplan
```

**Réponse :**

```text
Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

Non. Le plan a été calculé sur un state vide. Depuis, l'apply a écrit
`catalogue` dans le state : le plan ne décrit plus la situation, et Terraform
refuse de le jouer. Après un échec, on repart toujours d'un nouveau plan.

## 📚 6. Réparer : rattacher le réel au state

Le montage `stock` du collègue est le bon : il faut le faire gérer par
Terraform, sans le recréer. Un bloc `import` l'adopte. Ajoutez à la fin de
`main.tf`, en complétant :

```hcl
import {
  to = vault_mount._____
  id = "_____"
}
```

`to` est l'adresse dans la configuration, `id` l'identifiant de l'objet dans
Vault, ici son chemin. Relisez le nouveau plan avant d'appliquer :

```bash
terraform plan
```

**Réponse :**

`to = vault_mount.stock` et `id = "stock"`. Extrait du plan :

```text
vault_mount.stock: Preparing import... [id=stock]

Plan: 1 to import, 1 to add, 0 to change, 0 to destroy.
```

Un import pour `stock`, une création pour la politique, rien à recréer.
Appliquez :

```bash
terraform apply
```

Fin de la sortie :

```text
vault_mount.stock: Importing... [id=stock]
vault_mount.stock: Import complete [id=stock]
vault_policy.catalogue_ecriture: Creating...
vault_policy.catalogue_ecriture: Creation complete after 0s [id=catalogue-ecriture]

Apply complete! Resources: 1 imported, 1 added, 0 changed, 0 destroyed.
```

À vous : vérifiez dans le state que `stock` porte l'accessor relevé à l'étape 1.

**Réponse :**

`terraform state show vault_mount.stock` affiche `accessor = "kv_e52ce4e2"` :
c'est le montage du collègue, adopté et non recréé.

## 📚 7. La mauvaise sauvegarde

À chaque apply, Terraform garde le state précédent dans
`terraform.tfstate.backup`. Celui-ci date d'avant l'import. Essayez de le
remettre en place :

```bash
ls
terraform state push terraform.tfstate.backup
```

```text
Failed to write state: cannot import state with serial 3 over newer state with serial 5
```

Terraform refuse : chaque écriture du state augmente son `serial`, et il ne
laisse pas un state plus ancien écraser un plus récent. Regardez quand même ce
que ce vieux state proposerait. `-state` fait lire un autre fichier de state,
sans rien écrire :

```bash
terraform plan -state=terraform.tfstate.backup
```

Prédisez : que va-t-il proposer ?

**Réponse :**

Extrait :

```text
Warning: Deprecated flag: -state

Plan: 1 to import, 1 to add, 0 to change, 0 to destroy.
```

Il réimporterait `stock` et recréerait la politique, alors que les deux
existent. Une sauvegarde décrit le monde d'avant. Quand le réel a avancé, la
restaurer remet le state en désaccord avec le réel : on garde le state courant.
Pour savoir quand une restauration convient, voir le lab
`state-backup-restore-state`.

## 📚 8. Compenser : défaire ce qui a été créé

Un second changement ajoute deux montages, `promo` et `soldes`. Créez d'abord,
à la main, un montage `soldes`, comme à l'étape 1 :

```bash
curl -s -X POST -H "X-Vault-Token: root" --data-binary @montage.json http://127.0.0.1:8200/v1/sys/mounts/soldes
```

Ajoutez ces deux montages à la fin de `main.tf` :

```hcl
resource "vault_mount" "promo" {
  path = "promo"
  type = "kv-v2"
}

resource "vault_mount" "soldes" {
  path = "soldes"
  type = "kv-v2"
}
```

Appliquez, puis lisez le state :

```bash
terraform apply
terraform state list
```

Extrait :

```text
vault_mount.promo: Creation complete after 0s [id=promo]

Error: error writing to Vault: Error making API request.

* path is already in use at soldes/
```

```text
vault_mount.catalogue
vault_mount.promo
vault_mount.stock
vault_policy.catalogue_ecriture
```

Cette fois, le `soldes` existant n'est pas le vôtre : le changement doit être
abandonné. À vous : défaites ce qui a été créé, par le code et un plan relu,
sans rien supprimer à la main dans Vault.

**Réponse :**

Retirez de `main.tf` les deux blocs `promo` et `soldes`, puis :

```bash
terraform plan
terraform apply
```

Extrait :

```text
Plan: 0 to add, 0 to change, 1 to destroy.
vault_mount.promo: Destroying... [id=promo]
vault_mount.promo: Destruction complete after 0s

Apply complete! Resources: 0 added, 0 changed, 1 destroyed.
```

Le plan ne retire que `promo`, le seul objet que ce changement a créé. Le
montage `soldes` de l'autre personne reste en place. À l'étape 6, le réel avait
raison, et le code l'a adopté. Ici, c'est le code qui a raison, et le réel suit.

## 📚 9. Vérifier la fin

Un plan qui ne propose plus rien prouve que le code et le réel sont alignés.
`-detailed-exitcode` le dit par le code de sortie : 0 si rien ne change, 2 si
quelque chose changerait, 1 en cas d'erreur.

```bash
terraform plan -detailed-exitcode
echo $?
```

**Réponse :**

```text
No changes. Your infrastructure matches the configuration.
```

```text
0
```

## 📚 10. Nettoyer

Retirez le montage `soldes`, créé à la main. `-X DELETE` supprime l'objet :

```bash
curl -s -X DELETE -H "X-Vault-Token: root" http://127.0.0.1:8200/v1/sys/mounts/soldes
```

Retirez les objets gérés par le cours. `apply -destroy` calcule un plan qui
retire tout ce que le state gère ; répondez `yes` :

```bash
terraform apply -destroy
```

Fin de la sortie :

```text
Apply complete! Resources: 0 added, 0 changed, 3 destroyed.
```

Puis le dossier du cours :

```bash
cd
rm -r ~/cours-reprise
```

## 🎯 Le challenge

Retournez dans le dossier du lab et suivez l'énoncé (`dsoxlab challenge`).
Quand vous avez fini, lancez `dsoxlab check state-partial-apply-recovery`.

## Dépannage

| Symptôme | Cause | Que faire |
|---|---|---|
| `path is already in use` | un objet de ce chemin existe déjà, hors du state | décidez s'il est le vôtre : `import`, ou abandon du changement |
| `Saved plan is stale` | le state a changé depuis le plan | refaites un plan, relisez-le |
| `cannot import state with serial ... over newer state` | une sauvegarde plus ancienne que le state courant | gardez le state courant |
| le plan veut créer un objet qui existe | le state ne le connaît pas | `import`, après avoir vérifié que c'est le bon objet |
| `Unsupported Terraform Core version` | Terraform du poste hors de 1.17 | installez Terraform 1.17 |
