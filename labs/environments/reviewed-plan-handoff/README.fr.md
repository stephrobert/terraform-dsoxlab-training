# Acheminer un plan relu jusqu'à un apply autorisé

Dans une chaîne de déploiement, une étape prépare le plan, une personne le
relit, une autre étape l'applique. Entre les deux, le fichier de plan voyage.
Rien ne garantit, par défaut, que l'étape d'apply reçoit le plan qui a été relu,
produit par le bon commit, pour le bon environnement, depuis une branche
autorisée. Ce lab montre ce que Terraform vérifie seul, ce qu'il laisse passer,
et comment le refuser avec des commandes simples : une empreinte, un commit
noté, une branche lue.

Le lab `environments-terraform-in-automation` a déjà pratiqué les codes de
sortie de `plan -detailed-exitcode`, ce qu'un plan enregistré fige et le
verrou du state. Ce lab s'appuie dessus.

Le cours travaille dans `cours/depot`, un dépôt Git avec deux racines, `alpha`
et `beta`. Le challenge porte sur `depot/`.

Page associée : [Acheminer un plan relu jusqu'à un apply autorisé](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/acheminer-plan-revu-jusqu-a-apply/).

## 🔧 Avant de commencer

Le lab s'appuie sur Terraform 1.17 et Git. Lancez-le depuis votre poste, s'il
ne l'est pas déjà dans l'espace de formation (TUI) :

```bash
dsoxlab run environments-reviewed-plan-handoff
```

Vous êtes dans le dossier du challenge. Ne touchez pas à `depot/` pendant le
cours.

Les racines lisent une variable sensible dans `secrets/` ou `cours/secrets/`,
hors du dépôt, comme une CI injecte un secret. Ce sont de **fausses valeurs
d'exemple**, qui commencent par `EXEMPLE-`. Elles servent de témoin : on doit
pouvoir les chercher partout sans les trouver.

Regardez l'historique du dépôt du cours :

```bash
git -C cours/depot log --oneline --all
```

```text
def91ed Essai d'un autre message
96c7011 Nouveau message d'accueil
c7ea588 Version de départ
```

`main` porte le nouveau message d'accueil, pas encore appliqué. La branche
`essai`, une contribution, porte un autre message. Vos identifiants de commit
sont différents.

## 📚 1. Préparer un plan et son manifeste

Passez dans la racine `alpha` et enregistrez le plan. `-var-file` lit la
variable sensible, `-out` range le plan dans un fichier :

```bash
cd cours/depot/envs/alpha
terraform plan -var-file=../../../secrets/alpha.tfvars -out=alpha.tfplan
```

Le relecteur relira ce fichier. Pour pouvoir prouver plus tard que c'est
toujours le même, notez son empreinte, avec celle du lock file, qui fixe les
versions des providers. `sha256sum` calcule une empreinte par fichier :

```bash
sha256sum alpha.tfplan .terraform.lock.hcl > alpha.manifeste
cat alpha.manifeste
```

```text
405404cf5a4c6be8a68a5bc0a6bcfa291bf07cc920d854eff6b42da1c87cae6a  alpha.tfplan
0863b1e5ac7ded77b81a77daeeb282685433f061f118e4a62e3ce039483ef3b4  .terraform.lock.hcl
```

Le plan vient aussi d'un commit précis. `git rev-parse HEAD` affiche
l'identifiant complet du commit courant ; gardez-le à part :

```bash
git rev-parse HEAD > alpha.commit
```

Vos empreintes et votre commit sont différents. Le plan, son manifeste et son
commit forment ce qui part en revue.

## 📚 2. Faire passer la revue

Le relecteur lit le plan en texte, sans rien recalculer :

```bash
terraform show alpha.tfplan
```

Extrait :

```text
  # local_file.accueil must be replaced
-/+ resource "local_file" "accueil" {
      ~ content              = <<-EOT # forces replacement
          - bonjour
          + bonjour v2
            jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
        EOT

Plan: 1 to add, 0 to change, 1 to destroy.
```

Le changement se lit : le message passe de `bonjour` à `bonjour v2`. Le
fichier déployé ne porte que l'empreinte du jeton, jamais le jeton lui-même.

## 📚 3. Appliquer le plan relu, et lui seul

L'étape d'apply vérifie d'abord le manifeste. `sha256sum -c` recalcule chaque
empreinte et la compare à celle notée.

Prédisez : que répond la vérification si le plan a disparu ? Mettez-le de côté
pour voir :

```bash
mv alpha.tfplan mis-de-cote.tfplan
sha256sum -c alpha.manifeste
echo $?
```

**Réponse :**

```text
sha256sum: alpha.tfplan: No such file or directory
alpha.tfplan: FAILED open or read
.terraform.lock.hcl: OK
sha256sum: WARNING: 1 listed file could not be read
```

```text
1
```

Un code différent de 0 : l'étape s'arrête là. Remettez le plan et vérifiez de
nouveau :

```bash
mv mis-de-cote.tfplan alpha.tfplan
sha256sum -c alpha.manifeste
```

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

Appliquez maintenant **le fichier**, pas un nouveau plan. Un plan enregistré
s'applique sans confirmation, puisqu'il a déjà été relu :

```bash
terraform apply alpha.tfplan
cat ../../../deploiement/alpha/accueil.txt
```

Extrait :

```text
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

```text
bonjour v2
jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
```

Un `terraform apply` sans fichier recalculerait un plan au moment de l'apply :
ce ne serait plus celui qui a été relu.

## 📚 4. Substituer le plan, le commit, l'environnement

Préparez un nouveau changement, relu, avec son manifeste et son commit.
`-var` donne une valeur à une variable sur la ligne de commande :

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=relu -out=alpha.tfplan
sha256sum alpha.tfplan .terraform.lock.hcl > alpha.manifeste
git rev-parse HEAD > alpha.commit
```

**Le plan substitué.** Quelqu'un remplace le fichier par un autre plan, après
la revue :

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=intrus -out=alpha.tfplan
```

Prédisez : la vérification le voit-elle ?

```bash
sha256sum -c alpha.manifeste
```

**Réponse :**

```text
alpha.tfplan: FAILED
.terraform.lock.hcl: OK
sha256sum: WARNING: 1 computed checksum did NOT match
```

Oui. Terraform, lui, l'aurait appliqué sans rien dire : c'est un plan valide,
calculé sur le state courant. Seule l'empreinte prise au moment de la revue le
trahit.

À vous : remettez en place le plan relu et son manifeste, avec les trois
commandes du début de l'étape.

**Le commit changé.** Un commit arrive sur `main` après la revue :

```bash
git commit --allow-empty -m "Commit arrivé après la revue"
sha256sum -c alpha.manifeste
```

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

Le manifeste ne voit rien : le plan n'a pas bougé. Mais le dépôt n'est plus au
commit qui l'a produit. À vous : écrivez la vérification qui compare le commit
courant à `alpha.commit`. `cmp` compare deux fichiers ; avec `-` à la place
d'un nom, il lit ce qu'on lui envoie par le tube.

**Réponse :**

```bash
git rev-parse HEAD | cmp - alpha.commit
echo $?
```

```text
- alpha.commit differ: byte 1, line 1
```

```text
1
```

**L'environnement changé.** Préparez un plan pour `beta`, puis tentez de
l'appliquer dans `alpha`. `-chdir` fait travailler Terraform dans un autre
dossier ; les chemins qui suivent partent de ce dossier :

```bash
terraform -chdir=../beta plan -var-file=../../../secrets/beta.tfvars -out=beta.tfplan
terraform apply ../beta/beta.tfplan
```

Prédisez avant de lancer la seconde commande.

**Réponse :**

```text
Error: Saved plan does not match the given state

The given plan file can not be applied because it was created from a
different state lineage.
```

Terraform refuse de lui-même. Un plan porte l'identité du state sur lequel il a
été calculé, son `lineage`, et `alpha` et `beta` ont chacun le leur. Ce refus-là
est gratuit ; les deux précédents ne l'étaient pas.

## 📚 5. Une contribution non fiable

La branche `essai` est une contribution que personne n'a relue. Son auteur
prépare lui-même son plan, son manifeste et son commit :

```bash
git switch essai
terraform plan -var-file=../../../secrets/alpha.tfvars -out=alpha.tfplan
sha256sum alpha.tfplan .terraform.lock.hcl > alpha.manifeste
git rev-parse HEAD > alpha.commit
```

Prédisez : vos deux vérifications l'arrêtent-elles ?

```bash
sha256sum -c alpha.manifeste
git rev-parse HEAD | cmp - alpha.commit
echo $?
```

**Réponse :** non. Tout concorde, puisque tout vient de la même personne :

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

```text
0
```

Il manque la question « d'où vient ce plan ? ». `git branch --show-current`
affiche la branche courante. À vous : écrivez la vérification qui échoue hors
de `main`. L'option `-x` de `grep` n'accepte que la ligne entière.

**Réponse :**

```bash
git branch --show-current | grep -x main
echo $?
```

```text
1
```

Et le verrou du state ? Regardez la racine :

```bash
ls -a
```

```text
.
..
.terraform
.terraform.lock.hcl
alpha.commit
alpha.manifeste
alpha.tfplan
main.tf
terraform.tfstate
terraform.tfstate.backup
```

Aucun `.terraform.tfstate.lock.info` : le verrou est libre. Il l'aurait été
pendant l'apply de la contribution aussi. Un verrou empêche deux écritures en
même temps ; il ne dit rien de ce qui est écrit, ni de qui l'écrit.

Revenez sur `main` :

```bash
git switch main
```

## 📚 6. Trois protections, trois questions

Chaque protection répond à une question différente. Aucune ne répond aux trois.

**Le verrou du state : deux écritures en même temps ?** Préparez un plan :

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=double -out=alpha.tfplan
```

Ouvrez un second terminal sur votre poste, et placez-vous dans le même dossier,
`challenge/work/cours/depot/envs/alpha`. Dans le **premier** terminal, lancez
un apply sans plan enregistré, qui s'arrête pour demander confirmation.
Ne répondez pas encore :

```bash
terraform apply -var-file=../../../secrets/alpha.tfvars -var message=autre
```

Pendant qu'il attend, il tient le verrou du state. Dans le **second**
terminal, appliquez le plan enregistré :

```bash
terraform apply alpha.tfplan
```

Extrait :

```text
Error: Error acquiring the state lock

Error message: resource temporarily unavailable
```

Refusé : une autre commande tient le state. Dans le premier terminal, répondez
`no` :

```text
Apply cancelled.
```

Relancez `terraform apply alpha.tfplan` dans le second terminal : cette fois,
il s'applique. Le verrou empêche deux écritures en même temps, et rien de plus.

**L'exclusion des jobs : deux étapes sur le même environnement ?** Ce réglage
ne vit pas sur le poste, mais dans la forge qui lance les jobs. GitHub Actions
l'appelle `concurrency`, GitLab CI `resource_group` : les jobs d'un même
environnement passent l'un après l'autre, et le second ne démarre qu'à la fin
du premier. Question : en quoi est-ce différent du verrou du state ?

**Réponse :** le verrou ne joue qu'une fois Terraform lancé, et seulement pour
écrire : deux jobs peuvent préparer chacun un plan sur le même state, et le
second apply échouera sur `Saved plan is stale`. L'exclusion empêche le second
job de démarrer avant la fin du premier.

**L'approbation : quelqu'un a-t-il dit oui à ce plan-là ?** Le relecteur note
l'empreinte du plan qu'il approuve, et l'étape d'apply exige cette note.
Préparez un plan, puis vérifiez l'approbation avant que le relecteur ne l'ait
donnée :

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=approuve -out=alpha.tfplan
sha256sum -c alpha.approbation
```

```text
sha256sum: alpha.approbation: No such file or directory
```

À vous : écrivez l'approbation du relecteur dans `alpha.approbation`, avec une
seule empreinte, celle du plan, puis vérifiez-la de nouveau.

**Réponse :**

```bash
sha256sum alpha.tfplan > alpha.approbation
sha256sum -c alpha.approbation
```

```text
alpha.tfplan: OK
```

| Protection | Elle bloque | Elle laisse passer |
|---|---|---|
| Verrou du state | deux écritures du même state en même temps | un plan substitué, une branche non autorisée, un apply seul |
| Exclusion des jobs | une seconde étape sur le même environnement | une étape unique, quel que soit son plan |
| Approbation | un plan que personne n'a approuvé | un plan approuvé, appliqué depuis une mauvaise branche ou un autre commit |

## 📚 7. Vérifier qu'aucune valeur témoin ne sort

La valeur témoin de `alpha` est `EXEMPLE-cours-alpha-51d0`. `grep -r` la
cherche dans tout le dossier :

```bash
grep -r EXEMPLE-cours-alpha-51d0 .
echo $?
```

```text
1
```

Introuvable. Produisez maintenant une revue en JSON, comme le ferait un outil
de revue automatique, puis cherchez de nouveau. `-l` n'affiche que le nom des
fichiers trouvés :

```bash
terraform show -json alpha.tfplan > revue.json
grep -r -l EXEMPLE-cours-alpha-51d0 .
```

```text
./revue.json
```

`terraform show -json` écrit les valeurs des variables **en clair**, y compris
celles marquées `sensitive`. `terraform show` en texte les masque. Retirez ce
fichier :

```bash
rm revue.json
```

Le fichier de plan, lui, contient aussi la valeur : c'est une archive
compressée, donc `grep` ne l'y voit pas, mais elle y est. Un plan enregistré se
protège comme un secret : on le transmet, on ne le publie pas.

## 📚 8. Nettoyer

Retirez les objets du cours dans chaque racine. `apply -destroy` calcule un
plan qui retire tout ce que le state gère ; répondez `yes` :

```bash
terraform apply -destroy -var-file=../../../secrets/alpha.tfvars
cd ../beta
terraform apply -destroy -var-file=../../../secrets/beta.tfvars
```

Fin de chaque sortie :

```text
Apply complete! Resources: 0 added, 0 changed, 1 destroyed.
```

Puis retirez le dossier du cours :

```bash
cd ../../../..
rm -r cours
```

## 🎯 Le challenge

Suivez l'énoncé (`dsoxlab challenge`). Quand vous avez fini, lancez
`dsoxlab check environments-reviewed-plan-handoff`.

## Dépannage

| Symptôme | Cause | Que faire |
|---|---|---|
| `FAILED` dans `sha256sum -c` | le fichier a changé depuis l'empreinte | refaites la revue sur le nouveau plan |
| `FAILED open or read` | le fichier nommé dans le manifeste manque | vérifiez le chemin, depuis le dossier où vous lancez la commande |
| `Saved plan does not match the given state` | le plan vient d'un autre state | appliquez-le dans la racine qui l'a produit |
| `Saved plan is stale` | le state a changé depuis le plan | préparez et relisez un nouveau plan |
| `Error acquiring the state lock` | une autre commande écrit le même state | attendez qu'elle finisse |
