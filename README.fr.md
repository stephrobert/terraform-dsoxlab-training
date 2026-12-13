# Formation Terraform : Associate & Professional 2026

**Langue :** [English](./README.md) · [Français](./README.fr.md)

[![CI](https://github.com/stephrobert/terraform-dsoxlab-training/actions/workflows/ci.yml/badge.svg)](https://github.com/stephrobert/terraform-dsoxlab-training/actions/workflows/ci.yml)
[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/stephrobert/terraform-dsoxlab-training?label=OpenSSF%20Scorecard)](https://securityscorecards.dev/viewer/?uri=github.com/stephrobert/terraform-dsoxlab-training)
[![Plumber compliance](https://score.getplumber.io/github.com/stephrobert/terraform-dsoxlab-training.svg)](https://score.getplumber.io/github.com/stephrobert/terraform-dsoxlab-training)
[![SLSA 3](https://slsa.dev/images/gh-badge-level3.svg)](https://slsa.dev)
[![Licence : CC BY 4.0](https://img.shields.io/badge/Licence-CC%20BY%204.0-lightgrey.svg)](./LICENSE)

Formation **Terraform** pratique, pilotée par la CLI
[`dsoxlab`](https://github.com/stephrobert/dsoxlab). Ce dépôt est le **catalogue
de labs** du parcours Terraform de
[www.stephane-robert.info](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/parcours/),
orienté vers les certifications **Terraform Associate (004)** et **Terraform
Authoring and Operations Professional**.

## Ce que c'est

`terraform-dsoxlab-training` est un **dépôt de contenu**, pas une application. Il
fournit :

- des **labs guidés** dont l'énoncé décrit une situation, jamais un mode
  d'emploi ;
- des **challenges** sans pas-à-pas, pour éprouver l'autonomie ;
- des **capstones** alignés sur les six objectifs de l'examen Professional ;
- une **validation automatique** qui prouve l'état que la configuration calcule,
  pas qu'une commande a été tapée ;
- un **score** avec des indices à coût croissant.

La CLI `dsoxlab` est le point d'entrée unique : elle pose un lab, affiche
l'énoncé, valide, note et rapporte. Elle vit dans **son propre dépôt** et
s'installe **séparément**.

## Prérequis

- Python 3.11+ et [`uv`](https://docs.astral.sh/uv/)
- `git`
- **`terraform` (ou `tofu`) sur le PATH** : tous les labs.
- **`libvirtd` et le provider `dmacvicar/libvirt`** : section `first-infra`
  uniquement, qui provisionne de vraies ressources locales.
- **Docker et [Floci](https://www.stephane-robert.info/docs/cloud/aws/floci/)**,
  émulateur AWS local sous licence MIT (`floci/floci:1.6.0`) : section `aws` et
  quelques labs qui visent AWS. Le provider `hashicorp/aws` pointe vers Floci par
  un bloc `endpoints` : zéro compte AWS, zéro facture. Les labs concernés
  déclarent Floci dans `runtime.services`, et dsoxlab le démarre tout seul.
- **Docker**, pour le lab `vault-secrets` : il démarre un serveur
  `hashicorp/vault:1.21` en mode développement, déclaré de la même façon.
- **Un jeton HCP Terraform** : **un seul lab en exige un**, et il est
  optionnel. Sans jeton, ses tests se skippent au lieu d'échouer. Voir
  [`docs/hcp-token.fr.md`](./docs/hcp-token.fr.md).

Pas de VM, pas de `dsoxlab provision` : contrairement aux catalogues Ansible et
Linux, Terraform tourne sur la machine de l'apprenant. Tous les labs sont en
`runtime: shell`.

## Installation

`dsoxlab` est publiée sur [PyPI](https://pypi.org/project/dsoxlab/) et s'installe
comme un outil autonome :

```bash
# 1. Installer la CLI dsoxlab (outil externe, hors de ce dépôt)
uv tool install dsoxlab        # ou : pipx install dsoxlab

# 2. Cloner ce catalogue de labs
git clone https://github.com/stephrobert/terraform-dsoxlab-training.git
cd terraform-dsoxlab-training

# 3. Vérifier que le contrat est valide
dsoxlab validate-structure
```

### Votre premier lab, en cinq minutes

```bash
dsoxlab list-labs                                     # parcourir le catalogue
dsoxlab run       getting-started-terraform-workflow  # poser l'état de départ
dsoxlab challenge getting-started-terraform-workflow  # lire la mission
# ... vous travaillez dans challenge/work ...
dsoxlab check     getting-started-terraform-workflow  # valider et noter
```

`run` crée le répertoire de travail du lab et y copie les fixtures déclarées.
Tout se passe ensuite dans `challenge/work` : c'est le seul endroit que vous
modifiez, et `dsoxlab clean` le retire.

Bloqué ? `dsoxlab hint <id>` révèle un indice, dont le coût est déduit du score.

### Garder à jour

```bash
git pull                       # le catalogue
uv tool upgrade dsoxlab        # le moteur
```

Les deux évoluent séparément. Un lab qui échoue après une montée de version de
Terraform est un défaut du catalogue : ouvrez une issue, le formulaire arrive
prérempli par `dsoxlab support --issue`.

## Comment ça marche

### Le moteur, documenté là où il vit

Ce catalogue se joue avec `dsoxlab`, qui documente lui-même son contrat et ses
commandes. Ce README ne les répète pas, pour ne pas dériver quand le moteur
change (issue dsoxlab #201) :

- le contrat : `meta.yml`, `lab.yaml`, `lab.<langue>.yaml`, les runtimes et
  leurs champs : [contrat](https://github.com/stephrobert/dsoxlab/blob/main/docs/contract-v1.fr.md) ;
- les commandes et la vie d'un lab, de `run` à `check` :
  [commandes](https://github.com/stephrobert/dsoxlab/blob/main/docs/commands.fr.md) et [jouer un lab](https://github.com/stephrobert/dsoxlab/blob/main/docs/learner.fr.md) ;
- écrire un lab, et ce que contrôle `validate-structure` :
  [guide de l'auteur](https://github.com/stephrobert/dsoxlab/blob/main/docs/catalog-author.fr.md).

### Les runtimes

| Runtime | Ce que le lab demande |
|---|---|
| `shell` | un terminal et `terraform`. Les tests lisent l'état que votre configuration calcule, sur votre machine. |
| `shell` + `floci` | en plus, Docker : dsoxlab démarre l'émulateur AWS déclaré dans `runtime.services`, et l'arrête avec la session. |
| `shell` + compte HCP | un seul lab, optionnel, qui fait tourner un vrai run distant chez HCP Terraform. |

### Le modèle de validation

La validation **prouve l'état, elle ne fait pas confiance à l'apprenant**. Chaque
lab livre des tests `pytest` sous `challenge/tests/` qui interrogent
`terraform show -json` et `terraform output -json` : ce que la configuration
CALCULE, jamais ce qu'un fichier contient.

Et un lab s'éprouve **dans les deux sens** : les tests doivent échouer avant le
travail, et passer après. Un test vert avant le travail n'est pas un test, c'est
une hypothèse du setup. Le `conftest.py` racine rejoue la solution de référence
avant les tests en mode formateur, pour prouver que la solution elle-même est
juste ; `dsoxlab check` passe, lui, par le chemin de l'apprenant.

Les solutions de référence vivent sous `solution/`, **chiffrées par
ansible-vault** : une solution livrée en clair gâche le lab, et git la garde pour
toujours.

### Score, indices, avancement

`check` enregistre un score (tests réussis sur total, moins le coût des indices
révélés). Les indices sont **en base64** dans `challenge/hints.yaml`, pour qu'on
n'y accède pas en ouvrant le fichier, et leur coût croît avec leur précision.
L'historique vit dans une base SQLite **locale à ce dépôt**.

## Catalogue

Les labs vivent sous `labs/` et sont ordonnés par `meta.yml`. La table ci-dessous
est générée à partir des vrais `lab.yaml` : lancez
`python3 scripts/gen_catalog.py` pour la rafraîchir.

<!-- LABS:START -->
### Discover Terraform

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `getting-started-terraform-overview` | Prouver que Terraform a une mémoire | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/) |
| `getting-started-declarative-vs-imperative` | Prouver l'idempotence là où le script impératif diverge | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/declaratif-vs-imperatif/) |
| `getting-started-terraform-vs-opentofu` | Prouver la compatibilité Terraform / OpenTofu, et où elle s'arrête | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/terraform-vs-opentofu/) |
| `getting-started-install-and-verify-terraform` | Installer la version qu'impose un projet, et la vérifier | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/installer-terraform/) |
| `getting-started-install-terraform` | Contraindre la version de la CLI et verrouiller les providers | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/version-constraints-terraform/) |
| `getting-started-cli-terraform` | Mettre d'accord fmt, validate et les outputs | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/cli-terraform/) |
| `getting-started-terraform-workflow` | Lire un plan avant de l'appliquer | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/workflow-terraform/) |
| `getting-started-providers-resources-data-sources` | Ce que Terraform gère, ce qu'il se contente de lire | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/providers-resources-data-sources/) |
| `getting-started-terraform-project-structure` | Découper un monolithe sans bouger le plan | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/decouvrir/structure-projet-terraform/) |
| `tf-challenge-premier-cycle-terraform` | Reprendre une première configuration Terraform et l'appliquer | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/premier-cycle-terraform/) |

### First infrastructures

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `first-infra-first-infrastructure` | Première infrastructure : le cycle complet, prouvé | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/premiere-infrastructure/) |
| `first-infra-variables-outputs` | Variables, locals et l'ordre de précédence réel | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/variables-outputs/) |
| `first-infra-virtual-network` | La dépendance que Terraform ne peut pas deviner | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/reseau-virtuel/) |
| `first-infra-vm-libvirt` | Mise à jour en place ou remplacement : le lire dans le plan | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/vm-libvirt/) |
| `first-infra-ansible` | Terraform appelle Ansible pour de vrai | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/ansible/) |
| `first-infra-debug-apply` | Reprendre après un apply qui a échoué, sans refaire le travail | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/debug-apply/) |
| `first-infra-clean-destroy` | Détruire proprement, et les quatre choses que cela recouvre | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/destroy-propre/) |
| `tf-challenge-reparer-et-livrer-une-premiere-infra` | Réparer un apply échoué et livrer une première infra | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/reparer-et-livrer-une-premiere-infra/) |

### Writing Terraform code

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `write-code-providers` | Source explicite et alias de provider | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/providers-terraform/) |
| `write-code-declare-resources` | Lire le cycle de vie d'une ressource dans le plan | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/declarer-ressources/) |
| `write-code-variables` | Variables, typage, validation et précédence | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/variables-terraform/) |
| `write-code-outputs` | Le secret que l'output ne cache pas | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/outputs-terraform/) |
| `write-code-locals` | Le local qui ne se calcule pas au plan | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/locals-terraform/) |
| `write-code-data-sources` | À quel moment Terraform lit-il une data source ? | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/data-sources/) |
| `write-code-expressions` | Ce que les expressions calculent vraiment | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/expressions-terraform/) |
| `write-code-functions` | Composer des valeurs avec les fonctions HCL | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fonctions-terraform/) |
| `write-code-provider-defined-functions` | Fonctions définies par les providers | l2 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/provider-defined-functions/) |
| `write-code-conditionals` | La configuration qui refuse les valeurs absurdes | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/conditions-terraform/) |
| `tf-challenge-calculer-des-valeurs` | Calculer les valeurs d'un service depuis ses données | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/calculer-des-valeurs/) |
| `write-code-validation-check-preconditions` | Conditions personnalisées : precondition, postcondition et blocs check | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/custom-conditions/) |
| `write-code-count` | count indexé par position, et la position ment | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/count-terraform/) |
| `write-code-for-each` | Ajouter une instance sans détruire les autres | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/for-each-terraform/) |
| `write-code-for-loops` | Transformer un catalogue avec les expressions for | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/boucles-for-terraform/) |
| `write-code-dynamic-blocks` | Générer des blocs, et savoir ne pas le faire | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/blocs-dynamiques/) |
| `write-code-depends-on` | depends_on ne se pose que là où une référence ne peut aller | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/depends-on/) |
| `write-code-lifecycle` | Le bloc lifecycle décide de l'ordre, pas vous | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/lifecycle-terraform/) |
| `tf-challenge-generer-depuis-un-catalogue` | Générer les configurations des serveurs depuis un catalogue | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/generer-depuis-un-catalogue/) |
| `write-code-tfvars-files` | La faute de frappe qui ne casse rien | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fichiers-tfvars/) |
| `write-code-version-constraints` | Contraintes de version et lock file | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/version-constraints-terraform/) |
| `tf-challenge-decrire-et-parametrer` | Décrire et paramétrer un stand de démonstration | l1 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/decrire-et-parametrer/) |
| `write-code-style-guide` | La configuration qui marche mais qu'aucune CI n'accepte | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/style-guide-terraform/) |
| `write-code-sensitive-data-sensitive-values` | Quand la sensibilité casse for_each | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/gestion-donnees-sensibles/sensitive-terraform/) |
| `write-code-sensitive-data-ephemeral-values` | La valeur qui ne touche jamais le state | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/gestion-donnees-sensibles/ephemeral-values/) |
| `write-code-sensitive-data-write-only-arguments` | Arguments write-only : un secret qui n'atterrit jamais dans le state | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/gestion-donnees-sensibles/write-only-arguments/) |
| `write-code-sensitive-data-vault-secrets` | Lire des secrets depuis Vault | l2 | TF-PROFESSIONAL | shell + vault | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/gestion-donnees-sensibles/vault-secrets/) |
| `tf-challenge-livrer-un-secret-sans-trace` | Livrer un secret sans laisser de trace | l1 | TF-ASSOCIATE | shell + vault | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/livrer-un-secret-sans-trace/) |

### Terraform State

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `state-understand-state` | Reprendre un secret déjà en service, sans le régénérer | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/comprendre-state/) |
| `state-backends` | Migrer le state sans casser sa lignée | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/backends-terraform/) |
| `state-state-locking` | Verrouillage du state, ce qu'il bloque vraiment | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/verrouillage-state/) |
| `state-terraform-state-list` | terraform state list, l'adresse est l'identité | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/terraform-state-list/) |
| `state-terraform-state-show` | terraform state show, ce que la fiche cache | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/terraform-state-show/) |
| `state-terraform-state-mv` | terraform state mv et le bloc moved, refactorer sans détruire | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/terraform-state-mv/) |
| `state-terraform-state-rm` | terraform state rm et le bloc removed, cesser de gérer sans détruire | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/terraform-state-rm/) |
| `state-removed-block` | Le bloc removed : léguer une infrastructure sans la détruire | l2 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/bloc-removed/) |
| `state-backup-restore-state` | Restaurer un state amputé : choisir la bonne sauvegarde, prouver que rien n'a été recréé | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/sauvegarder-restaurer-state/) |
| `state-diagnose-state` | Diagnostiquer une dérive et adopter une orpheline, sans perdre sa valeur | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/diagnostiquer-state/) |
| `state-import-moved-drift` | Adopter une infrastructure et la refactorer sans la recréer | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell + vault | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/importer-et-refactorer-sans-recreer/) |
| `state-partial-apply-recovery` | Reprendre un apply partiellement échoué | l2 | TF-PROFESSIONAL | shell + vault | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/reprendre-apply-partiellement-echoue/#mettre-en-pratique) |
| `tf-challenge-reprendre-un-state-sans-rien-recreer` | Reprendre un state sans rien recréer | l2 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/reprendre-un-state-sans-rien-recreer/) |

### Terraform Modules

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `modules-create-modules` | Un module réutilisable ne configure aucun provider | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/creation-modules/) |
| `modules-module-structure` | Refactorer un monolithe vers la structure standard | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/structure-module/) |
| `modules-module-variables-outputs` | L'interface d'un module est un contrat, pas seulement des types | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/variables-outputs-module/) |
| `modules-module-local` | Un module local se lit sur place, il ne s'installe pas | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/module-local/) |
| `modules-module-registry` | Un module de registre est téléchargé, versionné, et jamais verrouillé | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/module-registry/) |
| `modules-version-modules` | Publier et consommer des versions de module avec des tags Git | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/versionner-modules/) |
| `modules-test-module` | Prouver un module avec terraform test, mutations comprises | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/tester-module/) |
| `modules-module-best-practices` | Rendre un module composable, et le prouver depuis le JSON du plan | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/bonnes-pratiques-modules/) |
| `modules-module-anti-patterns` | Refactorer un projet copié-collé sans rien détruire | l2 | TF-ASSOCIATE · TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/modules/anti-patterns-modules/) |
| `tf-challenge-modulariser-et-publier-un-module` | Modulariser et publier un module versionné | l3 | - | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/modulariser-et-publier-un-module/) |

### Environments

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `environments-organize-terraform-repo` | Découper une configuration monolithique, et prouver que le plan n'a pas bougé | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/organiser-repo-terraform/) |
| `environments-separate-environments` | Deux racines, deux états, un seul module partagé | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/separer-environnements/) |
| `environments-per-environment-variables` | Quelle valeur gagne, et comment le prouver | l3 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/variables-par-environnement/) |
| `environments-workspace` | Un seul répertoire, trois états qui ne se voient pas | l3 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/workspace/) |
| `environments-when-to-use-workspaces` | Workspaces ou configurations separees, et ce que coute la decoupe | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/quand-utiliser-workspaces/) |
| `environments-monorepo-vs-repo-per-stack` | Decouper un monorepo en deux stacks qui se parlent | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/monorepo-vs-repo-par-stack/) |
| `environments-upgrade-compatibility` | Monter Terraform, un provider et un module par étapes | l2 | TF-PROFESSIONAL | shell + vault | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/monter-versions-par-etapes/#mettre-en-pratique) |
| `tf-challenge-separer-dev-et-prod` | Séparer dev et prod | l2 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/separer-dev-et-prod/) |
| `environments-terraform-in-automation` | Exécuter Terraform en automation (CI/CD) | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/terraform-en-automation/) |
| `environments-reviewed-plan-handoff` | Acheminer un plan relu jusqu'à un apply autorisé | l2 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/environnements/acheminer-plan-revu-jusqu-a-apply/#mettre-en-pratique) |

### Terragrunt

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `terragrunt-live-repo-root-env` | Structurer un live repo Terragrunt sans rien recopier | l2 | - | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terragrunt/structurer-live-repo/#mettre-en-pratique) |

### Terraform on AWS (via Floci)

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `aws-provider-aws-first-ec2` | Provider AWS : authentification, endpoints et tags par defaut | l3 | TF-ASSOCIATE | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/aws/provider-aws-premiere-ec2/) |
| `aws-sg-subnet-instance` | Security group : règles dédiées, for_each et subnet déterministe | l3 | TF-ASSOCIATE | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/aws/sg-subnet-instance/) |
| `aws-iam-role-policy-instance-profile` | Composer la chaîne IAM, et nommer ses deux policies correctement | l3 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/aws/iam-role-policy-instance-profile/) |
| `aws-backend-s3-remote-state` | Un state distant, verrouillé, et lu par une autre stack | l3 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/aws/backend-s3-remote-state/) |
| `aws-launch-template-autoscaling` | Lire un remplacement dans le plan, avant qu'il n'arrive | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/aws/launch-template-autoscaling/) |
| `aws-import-moved-drift` | Import, moved et dérive : les trois pièges qu'un tutoriel ne montre jamais | l3 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/aws/import-moved-drift/) |

### HCP Terraform

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `hcp-terraform-hcp-terraform-overview` | Le workflow d'un run : joué en deux temps, puis qualifié | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/presentation-hcp-terraform/) |
| `hcp-terraform-hcp-workspaces` | Workspaces : un mot, deux sens, deux stratégies de rattachement | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/workspaces-hcp/) |
| `hcp-terraform-remote-runs` | Le flux qu'un run renvoie, et les trois façons de le lancer | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/remote-runs/) |
| `hcp-terraform-variable-sets` | Quinze niveaux de précédence, et une inversion | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/variable-sets/) |
| `hcp-terraform-shared-credentials` | Les identifiants ne vivent ni dans le code, ni dans le state | l3 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/credentials-partage/) |
| `hcp-terraform-projects-teams` | Les permissions s'additionnent, elles ne s'écrasent pas | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/projects-equipes/) |
| `hcp-terraform-policy-as-code` | Policy as code : qui bloque un run, et qui peut passer outre | l3 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/policy-as-code/) |
| `hcp-terraform-premier-run-distant` | Le premier run distant, pour de vrai (optionnel, demande un compte) | l3 | TF-PROFESSIONAL | shell + compte HCP | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/hcp-terraform/remote-runs/) |

### Associate Certification (004)

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `certifications-associate-essential-commands` | Les commandes que l'examen attend, faites plutôt que récitées | l4 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/associate/exercices/) |
| `certifications-associate-mock-004` | Associate 004 : examen blanc | l4 | TF-ASSOCIATE | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/associate/exercices/) |

### Professional Certification (capstones by objective)

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `certifications-professional-capstone1-resource-lifecycle` | Pro · Objectif 1 : cycle de vie, import et réconciliation de drift | l4 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |
| `certifications-professional-capstone2-dynamic-config` | Pro · Objectif 2 : configuration dynamique et troubleshooting | l4 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |
| `certifications-professional-capstone3-collaborative-workflows` | Pro · Objectif 3 : workflows collaboratifs | l4 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |
| `certifications-professional-capstone4-modules` | Pro · Objectif 4 : créer, maintenir et utiliser des modules | l4 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |
| `certifications-professional-capstone5-providers` | Pro · Objectif 5 : configurer et utiliser les providers | l4 | TF-PROFESSIONAL | shell + floci | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |
| `certifications-professional-capstone6-hcp` | Pro · Objectif 6 : HCP Terraform, là où les sous-objectifs se croisent | l4 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |
| `certifications-professional-mock-pro` | Pro · Examen blanc intégratif : les six objectifs d'une traite | l4 | TF-PROFESSIONAL | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/certifications/professional/exercices/) |

### Level exams

| Lab (id) | Titre | Niveau | Certif | Runtime | Guide compagnon |
|---|---|---|---|---|---|
| `level-exams-write-provision` | Épreuve de niveau A : écrire et provisionner un environnement de démonstration | l2 | - | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/epreuves/ecrire-et-provisionner-un-environnement/) |
| `level-exams-operate-state` | Épreuve de niveau B : reprendre l'exploitation d'une plateforme | l3 | - | shell | [guide](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/epreuves/reprendre-l-exploitation-d-une-plateforme/) |

_105 labs, table générée par `scripts/gen_catalog.py`._
<!-- LABS:END -->

## Contribuer et licence

Les contributions sont bienvenues : lisez
[CONTRIBUTING.fr.md](./CONTRIBUTING.fr.md), qui décrit l'anatomie réelle d'un lab
de ce dépôt et la règle d'or, un lab s'éprouve dans les deux sens. Le
[code de conduite](./CODE_OF_CONDUCT.fr.md) s'applique à tous les échanges, et
les vulnérabilités se signalent en privé : [SECURITY.fr.md](./SECURITY.fr.md).

### Licence

Ce contenu est publié sous [Creative Commons Attribution 4.0
International](./LICENSE) (CC BY 4.0). Vous pouvez le partager et l'adapter, y
compris commercialement, à condition de citer la source.
