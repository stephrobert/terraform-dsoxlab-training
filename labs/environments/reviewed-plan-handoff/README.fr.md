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

Question : le fichier déployé sera-t-il modifié sur place ou remplacé, et quelle
ligne du plan le dit ?

**Réponse :** remplacé. La première ligne le dit (`must be replaced`), et
`# forces replacement` désigne l'attribut qui l'impose, `content`. Le résumé le
confirme : `1 to add, 0 to change, 1 to destroy`.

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

`echo $?` affiche le code de sortie de la commande précédente : 0 si elle a
réussi, autre chose si elle a échoué. Un code différent de 0 : l'étape s'arrête
là. Remettez le plan et vérifiez de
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

Prédisez : que fait un second `terraform apply` du même fichier ?

```bash
terraform apply alpha.tfplan
```

**Réponse :**

```text
Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

Le premier apply a fait avancer le state. Le plan avait été calculé sur l'ancien
state : Terraform refuse de l'appliquer une seconde fois.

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

**Le commit changé.** Un commit arrive sur `main` après la revue. Prédisez : le
manifeste le voit-il ?

```bash
git commit --allow-empty -m "Commit arrivé après la revue"
sha256sum -c alpha.manifeste
```

**Réponse :** non.

```text
alpha.tfplan: OK
.terraform.lock.hcl: OK
```

Le plan n'a pas bougé, mais le dépôt n'est plus au commit qui l'a produit. C'est
`alpha.commit` qui le dit. `cmp` compare deux fichiers ; avec `-` à la place
d'un nom, il lit ce qu'on lui envoie par le tube :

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

Ce refus tient aux states. L'étape d'apply peut aussi vérifier elle-même pour
quel environnement les artefacts ont été préparés. À vous : notez `beta` dans
le fichier `../beta/beta.environnement`, comme le ferait la préparation de
`beta`. Puis écrivez, depuis `alpha`, la vérification qui refuse ce fichier.
`echo` écrit un texte, `>` le range dans un fichier, et l'option `-x` de `grep`
n'accepte que la ligne entière.

**Réponse :**

```bash
echo beta > ../beta/beta.environnement
grep -x alpha ../beta/beta.environnement
echo $?
```

```text
1
```

Le fichier dit `beta`, pas `alpha` : `grep` ne trouve rien et la vérification
échoue.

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
affiche la branche courante. Le même `grep -x` que pour l'environnement refuse
tout ce qui n'est pas `main` :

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

## 📚 6. Un script qui s'arrête au premier refus

Jusqu'ici, chaque vérification était tapée à la main, suivie de `echo $?`. Dans
une chaîne, elles vivent dans un script, et le plan voyage dans un autre dossier
que la racine. Rangez le plan et son manifeste dans `revue/`, à côté de
`envs/` :

```bash
mkdir -p ../../revue
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=script -out=../../revue/alpha.tfplan
sha256sum ../../revue/alpha.tfplan .terraform.lock.hcl > ../../revue/alpha.manifeste
cat ../../revue/alpha.manifeste
```

```text
f6dfeb2defd319afe8e11ae11c0a25029fb7920e95b0f0c7c4904a3c92a71cf0  ../../revue/alpha.tfplan
0863b1e5ac7ded77b81a77daeeb282685433f061f118e4a62e3ce039483ef3b4  .terraform.lock.hcl
```

Le manifeste garde les chemins tels que vous les avez tapés. Prédisez : la
vérification passe-t-elle depuis `cours/depot`, deux dossiers plus haut ?

```bash
cd ../..
sha256sum -c revue/alpha.manifeste
```

**Réponse :** non, aucun des deux fichiers n'est trouvé.

```text
sha256sum: ../../revue/alpha.tfplan: No such file or directory
../../revue/alpha.tfplan: FAILED open or read
sha256sum: .terraform.lock.hcl: No such file or directory
.terraform.lock.hcl: FAILED open or read
sha256sum: WARNING: 2 listed files could not be read
```

Les chemins du manifeste partent du dossier où il a été écrit. La vérification
se lance depuis ce même dossier. Revenez-y :

```bash
cd envs/alpha
```

Écrivez maintenant le script `verifier` dans ce dossier, avec votre éditeur
(`nano verifier`). `set -eu` arrête le script à la première commande qui échoue.
Complétez les deux lignes marquées `...` :

```bash
set -eu
# le plan et le lock file sont ceux du manifeste
...
# on est sur main
...
terraform apply ../../revue/alpha.tfplan
```

**Réponse :**

```bash
set -eu
# le plan et le lock file sont ceux du manifeste
sha256sum -c ../../revue/alpha.manifeste
# on est sur main
git branch --show-current | grep -x main
terraform apply ../../revue/alpha.tfplan
```

Lancez-le sur le plan relu :

```bash
bash verifier
cat ../../../deploiement/alpha/accueil.txt
```

Extrait :

```text
../../revue/alpha.tfplan: OK
.terraform.lock.hcl: OK
main
...
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

```text
script
jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
```

Quelqu'un remplace maintenant le plan rangé dans `revue/`, après la revue :

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=intrus -out=../../revue/alpha.tfplan
```

Prédisez : sur quelle ligne `verifier` s'arrête-t-il, et le fichier déployé
change-t-il ?

```bash
bash verifier
echo $?
cat ../../../deploiement/alpha/accueil.txt
```

**Réponse :** il s'arrête sur `sha256sum -c`, et rien ne change.

```text
../../revue/alpha.tfplan: FAILED
.terraform.lock.hcl: OK
sha256sum: WARNING: 1 computed checksum did NOT match
```

```text
1
```

```text
script
jeton_sha256=e8e49f434bc556138203e471d0235b829cbc5ce220970995b205ad2f63e07042
```

`set -e` a arrêté le script sur la première vérification en échec. Ni le
contrôle de la branche ni `terraform apply` n'ont été lancés.

Le script ne passe pas `-var-file` à l'apply : un plan enregistré porte déjà la
valeur de chaque variable, la sensible comprise. Prédisez : que fait Terraform
si on lui donne quand même une autre valeur ?

```bash
terraform apply -var message=autre ../../revue/alpha.tfplan
```

**Réponse :** il refuse.

```text
Error: Can't change variable when applying a saved plan

The variable message cannot be set using the -var and -var-file options when
applying a saved plan file, because a saved plan includes the variable values
that were set when it was created. The saved plan specifies "intrus" as the
value whereas during apply the value "autre" was set by a CLI argument. To
declare an ephemeral variable which is not saved in the plan file, use
ephemeral = true.
```

Avec exactement la valeur du plan, Terraform 1.17 accepte l'option sans rien
dire. Elle ne peut donc rien changer à ce qui est appliqué : à l'apply d'un plan
enregistré, on la retire.

## 📚 7. Trois protections, trois questions

Chaque protection répond à une question différente. Aucune ne répond aux trois.

**Le verrou du state : deux écritures en même temps ?** Préparez un plan :

```bash
terraform plan -var-file=../../../secrets/alpha.tfvars -var message=double -out=alpha.tfplan
```

Ouvrez un second terminal. Dans l'espace de formation, le bouton « s Scinder le
terminal », au-dessus du terminal du lab, en ouvre un sous le premier. Ailleurs,
ouvrez-en un sur votre poste. Il ne s'ouvre pas forcément dans le dossier où
vous êtes.
Dans le **premier** terminal, affichez le chemin complet du dossier courant :

```bash
pwd
```

Dans le **second**, placez-vous dans ce dossier : tapez `cd`, une espace, puis
le chemin affiché.

Dans le **premier** terminal, lancez un apply sans plan enregistré, qui
s'arrête pour demander confirmation. Ne répondez pas encore :

```bash
terraform apply -var-file=../../../secrets/alpha.tfvars -var message=autre
```

Pendant qu'il attend, il tient le verrou du state. Prédisez : dans le
**second** terminal, l'apply du plan enregistré attend-il, échoue-t-il ou
passe-t-il ?

```bash
terraform apply alpha.tfplan
```

**Réponse :** il échoue tout de suite. Extrait :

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

## 📚 8. Vérifier qu'aucune valeur témoin ne sort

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
de revue automatique. La variable est marquée `sensitive`. Prédisez : `grep`
trouve-t-il la valeur dans `revue.json` ? `-l` n'affiche que le nom des
fichiers trouvés :

```bash
terraform show -json alpha.tfplan > revue.json
grep -r -l EXEMPLE-cours-alpha-51d0 .
```

**Réponse :** oui.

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

## 📚 9. Nettoyer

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

Puis retirez le dossier du cours. Git a créé dans `cours/depot/.git` des
fichiers en lecture seule : `-f` les retire aussi, sans demander une
confirmation pour chacun.

```bash
cd ../../../..
rm -rf cours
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
