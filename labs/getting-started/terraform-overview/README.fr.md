# Terraform garde une mémoire : le state

La leçon présente les trois briques d'une configuration : le provider, la
resource que Terraform crée et la data source qu'il se contente de lire. Ce
cours vous fait voir ce que la leçon ne montre pas : la mémoire de Terraform,
le state. Vous allez la retirer pour voir ce que Terraform décide sans elle,
relier deux ressources, abîmer un fichier à la main, lire un fichier sans le
gérer et chercher une valeur sensible dans le state.

Vous travaillez dans un répertoire d'essai de votre dossier personnel. Le
challenge porte sur une autre configuration, que vous complèterez seul, à la
fin.

Page associée : [Providers, resources et data sources](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run getting-started-terraform-overview
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Vérifiez votre version de Terraform :

```bash
terraform version
```

```text
Terraform v1.17.3
on linux_amd64
```

Le lab demande Terraform 1.15 ou plus récent. Créez le répertoire d'essai et
placez-vous dedans :

```bash
mkdir -p ~/essai-memoire
cd ~/essai-memoire
```

## 📚 Exercice 1 : relancer une commande, puis relancer Terraform

Une commande refait ce qu'on lui demande à chaque lancement, sans savoir ce
qu'elle a déjà fait. Ajoutez deux fois le même serveur à une liste :

```bash
echo "serveur web" >> serveurs.txt
echo "serveur web" >> serveurs.txt
wc -l serveurs.txt
```

```text
2 serveurs.txt
```

Deux lancements, deux lignes : le serveur est déclaré deux fois. Écrivez
maintenant la même intention en Terraform. Créez un fichier `main.tf` avec
votre éditeur (`nano main.tf`, par exemple) et ce contenu :

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "serveurs" {
  filename = "${path.module}/serveurs-tf.txt"
  content  = "serveur web\n"
}
```

`${path.module}` désigne le répertoire qui contient `main.tf`, ici
`~/essai-memoire`. Le fichier sera donc créé à côté de votre configuration.

Installez le provider. `terraform init` affiche beaucoup de lignes. Le
`grep -E` ne garde que celles qui contiennent l'un des mots séparés par `|` :
`Installing`, `Installed` ou `successfully`. Vous retrouverez ce filtre tout au
long du cours, avec d'autres mots.

```bash
terraform init -input=false | grep -E "Installing|Installed|successfully"
```

```text
- Installing hashicorp/local v2.9.1...
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Vous allez lancer `terraform apply -auto-approve` deux fois de suite.
L'option `-auto-approve` évite la question de confirmation. `| tail -1` ne
garde que la dernière ligne de la sortie, celle du bilan. **Avant de lancer,
prédisez** le nombre de ressources ajoutées au premier, puis au second
lancement, et le nombre de lignes du fichier à la fin.

```bash
terraform apply -auto-approve | tail -1
terraform apply -auto-approve | tail -1
wc -l serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
1 serveurs-tf.txt
```

Le premier `apply` crée le fichier (`1 added`). Le second ne fait rien
(`0 added`) : Terraform sait que le fichier existe déjà, et qu'il est
conforme. Relancer ne change rien quand rien n'a changé : c'est
l'idempotence.

## 📚 Exercice 2 : retirer la mémoire

Comment Terraform sait-il que le fichier existe déjà ? Il ne parcourt pas
votre disque : il lit `terraform.tfstate`, créé par le premier `apply`. Mettez
ce fichier de côté :

```bash
mv terraform.tfstate ~/memoire-de-cote.tfstate
```

Le fichier `serveurs-tf.txt` est toujours là. **Prédisez** ce que
`terraform plan` va proposer, puis lancez-le :

```bash
terraform plan | grep -E "will be created|Plan:"
```

```text
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

Terraform propose de créer un fichier qui existe. Sans state, il ne sait plus
qu'il l'a déjà fait, et un `apply` à ce moment écraserait le fichier. Remettez
la mémoire en place avec la commande inverse du `mv` précédent, puis relancez
`terraform plan`. Vous devez lire :

```text
Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

Retenez ce geste : on ne supprime jamais un state, et on le sauvegarde comme
une donnée précieuse.

## 📚 Exercice 3 : relier deux ressources

La leçon montre qu'une ressource peut lire l'attribut d'une autre. Vous allez
ajouter une étiquette aléatoire et l'écrire dans le fichier. Le provider
`random` fournit la ressource `random_id`, qui tire une valeur au hasard.

Modifiez `main.tf` en deux endroits :

1. dans `required_providers`, ajoutez `random`, sur le modèle de `local` :
   source `hashicorp/random`, version `~> 3.6` ;
2. ajoutez cette ressource :

   ```hcl
   resource "random_id" "etiquette" {
     byte_length = 4
   }
   ```

Lancez un plan sans rien faire d'autre :

```bash
terraform plan
```

```text
╷
│ Error: Inconsistent dependency lock file
│
│ The following dependency selections recorded in the lock file are
│ inconsistent with the current configuration:
│   - provider registry.terraform.io/hashicorp/random: required by this configuration but no version is selected
│
│ To update the locked dependency selections to match a changed
│ configuration, run:
│   terraform init -upgrade
╵
```

Lisez le message : quel provider manque, et quelle commande installe un
provider ? Le message propose `terraform init -upgrade`, qui remettrait aussi
`local` à jour. Pour ajouter un provider, un simple `terraform init` suffit :
relancez la commande d'installation de l'exercice 1.

```text
- Installing hashicorp/random v3.9.1...
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
```

Appliquez pour créer l'étiquette :

```bash
terraform apply -auto-approve | tail -1
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
```

Quels attributs cette ressource expose-t-elle ? Le state le sait.
`terraform state show` affiche tout ce que Terraform a retenu d'une ressource :

```bash
terraform state show random_id.etiquette
```

```text
# random_id.etiquette:
resource "random_id" "etiquette" {
    b64_std     = "xpbrVg=="
    b64_url     = "xpbrVg"
    byte_length = 4
    dec         = "3331779414"
    hex         = "c696eb56"
    id          = "xpbrVg"
}
```

Chez vous, les valeurs sont autres, puisqu'elles sont tirées au hasard. La
même valeur est écrite sous plusieurs formes. Repérez l'attribut qui la donne
en hexadécimal : c'est lui que vous allez écrire dans le fichier.

Remplacez le `content` du `local_file` par une ligne à compléter :

```hcl
  content  = "serveur web ${???}\n"
```

Le `???` désigne cet attribut de la ressource `random_id` nommée `etiquette`.
Une référence s'écrit `TYPE.NOM.ATTRIBUT`. Si le plan échoue avec
`Reference to undeclared resource`, la référence est mal écrite : comparez-la
au nom de la ressource. **Prédisez** ce que le plan annonce pour le fichier :

```bash
terraform plan | grep -E "will be|must be|Plan:"
```

```text
  # local_file.serveurs must be replaced
Plan: 1 to add, 0 to change, 1 to destroy.
```

Le `local_file` est **remplacé**, pas modifié : chez ce provider, changer le
contenu d'un fichier le détruit puis le recrée. Appliquez, en gardant les
lignes qui contiennent `complete` :

```bash
terraform apply -auto-approve | grep complete
cat serveurs-tf.txt
```

```text
local_file.serveurs: Destruction complete after 0s
local_file.serveurs: Creation complete after 0s [id=c122ed86537b1ca944893405497f82b08fc96e44]
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
serveur web c696eb56
```

Le fichier porte maintenant l'étiquette. La référence a aussi créé un lien :
le fichier dépend de l'étiquette. Vous allez voir ce lien à l'œuvre dans
l'exercice suivant.

## 📚 Exercice 4 : une dérive ne fait pas perdre l'identité

Un collègue pressé modifie le fichier sans passer par Terraform :

```bash
echo "serveur base" >> serveurs-tf.txt
```

Notez l'étiquette actuelle du fichier. **Prédisez** : au prochain plan, quelle
ressource sera recréée ? L'étiquette va-t-elle changer ?

```bash
terraform plan | grep -E "Refreshing|will be|must be|Plan:"
```

```text
random_id.etiquette: Refreshing state... [id=xpbrVg]
local_file.serveurs: Refreshing state... [id=c122ed86537b1ca944893405497f82b08fc96e44]
  # local_file.serveurs will be created
Plan: 1 to add, 0 to change, 0 to destroy.
```

Les lignes `Refreshing state` montrent que Terraform relit chaque objet réel
avant de planifier. Le provider `local` compare le fichier avec l'empreinte
gardée dans le state (l'`id` affiché) : elles ne correspondent plus, il
propose de recréer le fichier. `random_id` n'apparaît pas dans le plan : rien
ne l'a touché, il garde sa valeur. Appliquez, puis relisez le fichier :

```bash
terraform apply -auto-approve | tail -1
cat serveurs-tf.txt
```

```text
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
serveur web c696eb56
```

La ligne ajoutée à la main a disparu, et l'étiquette est la même qu'avant la
dérive. Le state a gardé la valeur tirée la première fois : Terraform ne la
retire pas au hasard à chaque `apply`.

Faites maintenant l'inverse : demandez à Terraform de remplacer l'étiquette,
sans appliquer. L'option `-replace=` prend l'adresse d'une ressource, ici
`random_id.etiquette`. Composez la commande `terraform plan` avec cette
option, et le même `grep` que plus haut. **Prédisez** d'abord : combien de
ressources seront remplacées ?

```text
random_id.etiquette: Refreshing state... [id=xpbrVg]
local_file.serveurs: Refreshing state... [id=c122ed86537b1ca944893405497f82b08fc96e44]
  # local_file.serveurs must be replaced
  # random_id.etiquette will be replaced, as requested
Plan: 2 to add, 0 to change, 2 to destroy.
```

La commande était `terraform plan -replace=random_id.etiquette`, suivie du
même `grep`. Deux remplacements pour une seule demande : c'est le lien créé à
l'exercice 3. Le fichier dépend de l'étiquette, donc une nouvelle étiquette
entraîne un nouveau fichier. Vous n'avez rien appliqué, l'étiquette reste
celle du state.

## 📚 Exercice 5 : lire un fichier sans le gérer

Une data source lit une donnée qui existe déjà, sans la créer ni la gérer.
Écrivez le nom de votre équipe dans un fichier :

```bash
echo "plateforme" > equipe.txt
```

Ajoutez à la fin de `main.tf` une data source qui lit ce fichier, et une
sortie qui affiche son contenu. Complétez le `???` avec le chemin du fichier,
écrit comme le `filename` du `local_file` :

```hcl
data "local_file" "equipe" {
  filename = ???
}

output "equipe" {
  value = chomp(data.local_file.equipe.content)
}
```

La fonction `chomp` retire le saut de ligne final que `echo` a ajouté.
Appliquez et lisez la sortie :

```bash
terraform apply -auto-approve | grep -E "Reading|Read complete|Apply complete"
terraform output equipe
```

```text
data.local_file.equipe: Reading...
data.local_file.equipe: Read complete after 0s [id=3ba270f891d5d198184111729e547e13df376d97]
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
"plateforme"
```

`0 added` : lire une data source ne compte pas comme une création. Terraform
relit le fichier à chaque plan et à chaque `apply`, et garde son contenu dans
le state. Listez maintenant ce que le state contient :

```bash
terraform state list
```

```text
data.local_file.equipe
local_file.serveurs
random_id.etiquette
```

Trois entrées. Laquelle Terraform ne créera ni ne détruira jamais ? Le préfixe
`data.` répond : c'est une donnée lue, pas une ressource gérée. `equipe.txt`
est lu, jamais géré : aucune ressource gérée ne le revendique.

Comparez avec les fichiers texte du répertoire :

```bash
ls *.txt
```

```text
equipe.txt  serveurs-tf.txt  serveurs.txt
```

**Question** : quel fichier, créé par vous, n'apparaît nulle part dans le
state ? C'est `serveurs.txt`, celui de l'exercice 1. Aucun bloc ne le déclare,
ni `resource` ni `data` : Terraform ignore qu'il existe.

## 📚 Exercice 6 : une sortie sensible reste en clair dans le state

Créez un fichier `sorties.tf` avec une sortie qui fabrique un jeton à partir
de l'étiquette. Le `???` reçoit la valeur qui masque une sortie à l'écran :

```hcl
output "jeton" {
  value     = "jeton-${random_id.etiquette.hex}"
  sensitive = ???
}
```

Appliquez. Après un `apply`, Terraform affiche les sorties, et `tail -1`
garde la dernière :

```bash
terraform apply -auto-approve | tail -1
```

```text
jeton = <sensitive>
```

Listez maintenant toutes les sorties :

```bash
terraform output
```

```text
equipe = "plateforme"
jeton = <sensitive>
```

L'écran masque le jeton, après `apply` comme dans la liste des sorties.
**Prédisez** : que donne `terraform output jeton`, quand on nomme la sortie ?
Puis cherchez le jeton dans le state. L'option `-c` de `grep` compte les
lignes trouvées :

```bash
terraform output jeton
grep -c "jeton-" terraform.tfstate
```

```text
"jeton-c696eb56"
1
```

Nommer la sortie affiche la valeur en clair, et `grep` la trouve dans
`terraform.tfstate`. `sensitive` règle l'affichage, pas le stockage : le state
contient les secrets en clair. C'est une raison de plus pour le protéger, et
pour ne jamais le committer.

## 🧹 Nettoyage

Tout ce que vous avez créé vit dans le répertoire d'essai : des fichiers
locaux et leur state. Supprimer le répertoire suffit donc. Avec un vrai
provider (un cloud, un hyperviseur), on lance d'abord `terraform destroy` :
supprimer le state laisserait les machines tourner, sans plus rien pour les
retrouver.

```bash
cd ~
rm -rf ~/essai-memoire
ls essai-memoire
```

```text
ls: cannot access 'essai-memoire': No such file or directory
```

Le répertoire n'existe plus. Quittez ensuite la session du lab et remettez le
lab à zéro. `dsoxlab reset` recopie les fichiers de départ du challenge dans
`challenge/work`. Il vous demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset getting-started-terraform-overview
dsoxlab check getting-started-terraform-overview
```

```text
╭─ Résultat : getting-started-terraform-overview ─╮
│  0 / 100 pts                                    │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests                │
╰─────────────────────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : compléter une configuration qui génère un nom,
l'écrit dans un rapport, lit un fichier sans le gérer, et prouver par le state
que Terraform garde la mémoire de ce qu'il a créé.

```bash
dsoxlab run getting-started-terraform-overview
dsoxlab challenge getting-started-terraform-overview
```
