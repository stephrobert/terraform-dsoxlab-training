# Rattacher un objet existant au state sans le recréer

Le state associe chaque adresse du code, comme `random_integer.quota`, à un
objet réel. Quand l'objet existe déjà, créé à la main ou hérité, un `apply`
simple en fabrique un autre. Ce cours vous fait rattacher une valeur déjà en
service avec un bloc `import`, voir ce qui arrive quand le code ne décrit pas
exactement l'objet, et lire le format d'identifiant que chaque type attend.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec un
nombre `random_integer`. Le challenge porte sur un autre objet, que vous
rattacherez seul, à la fin.

Page associée : [Comprendre le state](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/state/comprendre-state/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run state-understand-state
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours.

Les sorties ont été relevées le 4 décembre 2026 avec Terraform 1.17.2 et le
provider `hashicorp/random` 3.9.1.

## 🔗 Exercice 1 : rattacher un quota déjà en service

Une application tourne avec un quota de `4242`, tiré il y a longtemps entre
1000 et 9999. Décrivez ce nombre, puis demandez un plan :

```bash
mkdir -p ~/essai-import && cd ~/essai-import
cat > main.tf <<'EOF'
resource "random_integer" "quota" {
  min = 1000
  max = 9999
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform plan | grep -E "^  # |^Plan:|result"
```

```text
- Installed hashicorp/random v3.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
  # random_integer.quota will be created
      + result = (known after apply)
Plan: 1 to add, 0 to change, 0 to destroy.
```

Terraform ne connaît pas le quota en service : son state est vide. Il propose
d'en créer un, dont la valeur sera tirée au hasard. N'appliquez pas. Ajoutez
plutôt un bloc `import`, dans un fichier à part :

```bash
cat > import.tf <<'EOF'
import {
  to = random_integer.quota
  id = "4242,1000,9999"
}
EOF
terraform plan | grep -E "^  # |^Plan:|result|import"
```

```text
random_integer.quota: Preparing import... [id=4242,1000,9999]
  # random_integer.quota will be imported
        result = 4242
Plan: 1 to import, 0 to add, 0 to change, 0 to destroy.
```

`to` donne l'adresse dans le code, `id` désigne l'objet existant. Le plan
annonce maintenant un import, et `result` vaut déjà 4242. Appliquez, puis
regardez ce que le state a enregistré :

```bash
terraform apply -auto-approve | tail -1
terraform state show random_integer.quota
```

```text
Apply complete! Resources: 1 imported, 0 added, 0 changed, 0 destroyed.
# random_integer.quota:
resource "random_integer" "quota" {
    id     = "4242"
    max    = 9999
    min    = 1000
    result = 4242
}
```

`1 imported, 0 added` : rien n'a été créé. Le quota en service est maintenant
géré par Terraform, avec sa valeur d'origine.

## 📏 Exercice 2 : un code qui ne décrit pas exactement l'objet

Le code doit décrire l'objet tel qu'il est. Changez la borne haute, comme si
vous l'aviez mal recopiée, puis demandez un plan :

```bash
sed -i 's/max = 9999/max = 5000/' main.tf
terraform plan | grep -E "^  # |^Plan:|forces replacement|result"
```

```text
  # random_integer.quota must be replaced
      ~ max    = 9999 -> 5000 # forces replacement
      ~ result = 4242 -> (known after apply)
Plan: 1 to add, 0 to change, 1 to destroy.
```

L'import a réussi, mais le code ne correspond pas à l'objet rattaché. Pour
`random_integer`, changer une borne force un remplacement : appliquer ce plan
tirerait un nouveau quota, et l'import n'aurait servi à rien. Remettez la
bonne valeur :

```bash
sed -i 's/max = 5000/max = 9999/' main.tf
terraform plan | tail -1
```

```text
and found no differences, so no changes are needed.
```

Après un import, lisez toujours le plan suivant. Un plan vide prouve que le
code décrit l'objet tel qu'il est.

## 🧾 Exercice 3 : le bloc import a fait son travail

L'import est enregistré dans le state. Le bloc peut rester dans le code, ou
partir. Retirez-le, puis demandez un plan :

```bash
rm import.tf
terraform plan | tail -1
terraform state list
```

```text
and found no differences, so no changes are needed.
random_integer.quota
```

Le quota reste dans le state, et le plan reste vide. Le bloc `import` sert une
fois, au moment du rattachement. Beaucoup d'équipes le gardent dans le code de
la revue, puis le retirent une fois l'import appliqué.

## 🪪 Exercice 4 : chaque type a son format d'identifiant

Pour `random_integer`, l'identifiant contient la valeur et les deux bornes.
Essayez un import avec la valeur seule, dans un nouveau répertoire :

```bash
mkdir -p ~/essai-import2 && cd ~/essai-import2
cat > main.tf <<'EOF'
resource "random_integer" "quota" {
  min = 1000
  max = 9999
}

import {
  to = random_integer.quota
  id = "4242"
}
EOF
terraform init -input=false > /dev/null
terraform plan 2>&1 | grep -v '^$' | tail -6
```

```text
random_integer.quota: Preparing import... [id=4242]
Planning failed. Terraform encountered an error while generating this plan.
╷
│ Error: Import Random Integer Error
│ 
│ Invalid import usage: expecting {result},{min},{max} or
│ {result},{min},{max},{seed}
╵
```

Le provider refuse et donne le format qu'il attend. Chaque type de ressource a
le sien : un nom pour l'un, un chemin ou une valeur pour l'autre. Il est écrit
dans la section **Import** de la page de la ressource, dans la documentation du
provider. Lisez-la avant d'écrire un `id`.

## 🧹 Nettoyage

Toutes les ressources de l'essai sont locales : supprimer les répertoires
supprime aussi leur state. La dernière commande compte les répertoires d'essai
qui restent :

```bash
cd ~
rm -rf ~/essai-import ~/essai-import2; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset state-understand-state
dsoxlab check state-understand-state
```

Le résultat attendu est 0 : le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : un mot de passe est déjà en service. Rattachez-le à
son adresse sans le régénérer, puis écrivez la configuration de l'application
avec cette valeur.

```bash
dsoxlab run state-understand-state
dsoxlab challenge state-understand-state
```
