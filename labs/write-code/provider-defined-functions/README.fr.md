# Trouver, appeler et dater une fonction de provider

La leçon explique ce qu'est une fonction définie par un provider, comment
déclarer le provider qui la porte, et comment prouver d'où elle vient. Elle
s'appuie sur le provider intégré `terraform` et sur `hashicorp/local`. Ce cours
applique ces gestes à un autre provider, `hashicorp/time` : lire la signature
d'une fonction dans le schéma, l'appeler dans la console, l'appeler sous un nom
local choisi, et constater qu'une fonction n'existe qu'à partir d'une version
donnée du provider.

Vous travaillez dans un répertoire d'essai de votre dossier personnel. Le
challenge porte sur d'autres providers et d'autres fonctions, que vous
appellerez seul, à la fin.

Page associée : [Les fonctions définies par les providers](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/provider-defined-functions/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-provider-defined-functions
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

## 🔍 Exercice 1 : lire la signature d'une fonction

Déclarez le provider `time` et initialisez :

```bash
mkdir -p ~/essai-fonctions && cd ~/essai-fonctions
cat > main.tf <<'EOF'
terraform {
  required_providers {
    time = {
      source  = "hashicorp/time"
      version = "~> 0.14"
    }
  }
}
EOF
terraform init -input=false
```

Le schéma d'un provider décrit ses ressources, et aussi ses fonctions. Listez
les fonctions de `time` :

```bash
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/time"].functions | keys[]'
```

```text
duration_parse
rfc3339_parse
unix_timestamp_parse
```

Le provider apporte trois fonctions. Le schéma dit aussi ce que chacune attend.
Lisez les paramètres de `duration_parse` :

```bash
terraform providers schema -json | jq '.provider_schemas["registry.terraform.io/hashicorp/time"].functions.duration_parse.parameters'
```

```text
[
  {
    "name": "duration",
    "description": "Go time package duration string to parse",
    "type": "string"
  }
]
```

Un seul paramètre, une chaîne. Ce que la fonction rend se trouve dans le champ
`return_type`, au même niveau que `parameters`. Adaptez la commande pour le
lire. Quels attributs pourrez-vous lire sur le résultat ?

<details>
<summary>La commande et la sortie</summary>

```bash
terraform providers schema -json | jq '.provider_schemas["registry.terraform.io/hashicorp/time"].functions.duration_parse.return_type'
```

```text
[
  "object",
  {
    "hours": "number",
    "microseconds": "number",
    "milliseconds": "number",
    "minutes": "number",
    "nanoseconds": "number",
    "seconds": "number"
  }
]
```

Un objet, avec une durée exprimée dans six unités. C'est la documentation de la
version installée, lue sans quitter le terminal.

</details>

## ⏱️ Exercice 2 : appeler les fonctions dans la console

Une fonction de provider s'appelle `provider::<nom local>::<fonction>`. Ouvrez
la console, toujours dans `~/essai-fonctions`, et découpez une date au format
RFC 3339 :

```bash
terraform console
```

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00+01:00")
{
  "day" = 1
  "hour" = 8
  "iso_week" = 49
  "iso_year" = 2026
  "minute" = 30
  "month" = 12
  "month_name" = "December"
  "second" = 0
  "unix" = 1796110200
  "weekday" = 2
  "weekday_name" = "Tuesday"
  "year" = 2026
  "year_day" = 335
}
```

Le numéro de semaine, le jour de la semaine ou l'horodatage Unix sortent
directement. Avec les seules fonctions du langage, il faudrait les recalculer.
L'objet rendu se lit comme n'importe quel objet. Écrivez les deux expressions
qui donnent :

- le nom du jour de cette date ;
- le nombre de minutes dans `1h30m`, avec `duration_parse`.

<details>
<summary>Les expressions et les réponses</summary>

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00+01:00").weekday_name
"Tuesday"
> provider::time::duration_parse("1h30m").minutes
90
```

</details>

Passez maintenant une date au format français. Que fera le provider ?

```text
> provider::time::rfc3339_parse("01/12/2026")
```

<details>
<summary>La réponse</summary>

```text
╷
│ Error: Invalid function argument
│
│   on <console-input> line 1:
│   (source code not available)
│
│ Invalid value for "timestamp" parameter: Error parsing RFC3339 timestamp:
│ "01/12/2026" is not a valid RFC3339 timestamp.
╵
```

Le provider refuse, avec un message qui nomme le paramètre fautif.

</details>

Quittez la console avec `exit`.

## 🏷️ Exercice 3 : le préfixe suit le nom local

Le milieu de `provider::<nom local>::<fonction>` est le **nom local** du
provider, pas son type. Ouvrez `main.tf` et renommez la clé `time` de
`required_providers` en `horloge`, sans changer la source. Réinitialisez, puis
rejouez dans la console l'appel qui donnait 90 minutes :

```bash
terraform init -input=false
terraform console
```

```text
> provider::time::duration_parse("1h30m").minutes
╷
│ Error: Unknown provider function
│
│   on <console-input> line 1:
│   (source code not available)
│
│ There is no function named "provider::time::duration_parse". Ensure that
│ provider name "time" is declared in this module's required_providers block,
│ and that this provider offers a function named "duration_parse".
╵
```

Le provider installé est toujours `hashicorp/time`, mais plus aucun nom local ne
s'appelle `time`. Corrigez l'appel pour qu'il rende à nouveau 90.

<details>
<summary>L'appel</summary>

```text
> provider::horloge::duration_parse("1h30m").minutes
90
```

</details>

Quittez la console. La syntaxe `provider::` n'existe que depuis Terraform 1.8.
On fixe donc ce minimum avec `required_version`, dans le bloc `terraform` : un
binaire trop ancien s'arrête alors sur un message clair. Pour voir ce message,
ajoutez en haut du bloc `terraform` une contrainte que votre binaire ne peut
pas satisfaire :

```hcl
  required_version = ">= 99.0"
```

```bash
terraform plan -input=false
```

```text
Error: Unsupported Terraform Core version

  on main.tf line 2, in terraform:
   2:   required_version = ">= 99.0"

This configuration does not support Terraform version 1.17.3. To proceed,
either choose another supported Terraform version or update this version
constraint. Version constraints are normally set for good reason, so updating
the constraint may lead to other errors or unexpected behavior.
```

La version affichée est celle de votre binaire. Remplacez la contrainte par
celle qui admet toute version à partir de la première qui connaît `provider::`,
et relancez le plan.

<details>
<summary>La contrainte et la sortie</summary>

La ligne est `required_version = ">= 1.8"`.

```text
No changes. Your infrastructure matches the configuration.
```

</details>

Remettez enfin la clé `horloge` à `time` dans `main.tf` et relancez
`terraform init -input=false` : la suite du cours appelle à nouveau
`provider::time::`.

## 📅 Exercice 4 : une fonction absente d'une version plus ancienne

Dans `main.tf`, remplacez la contrainte de version de `time` par
`"~> 0.12.0"`, qui n'admet que la série 0.12. Réinstallez avec `-upgrade`, qui
autorise Terraform à changer la version déjà installée, puis relisez la liste
des fonctions :

```bash
terraform init -input=false -upgrade
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/time"].functions | keys[]'
```

```text
- Installed hashicorp/time v0.12.1 (signed by HashiCorp)
rfc3339_parse
```

L'`init` réussit, mais le schéma ne liste plus qu'une fonction. Avant d'ouvrir
la console, prévoyez ce que donneront ces deux appels :

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00Z").year
> provider::time::duration_parse("1h30m").minutes
```

<details>
<summary>Les réponses</summary>

```text
> provider::time::rfc3339_parse("2026-12-01T08:30:00Z").year
2026
> provider::time::duration_parse("1h30m").minutes
╷
│ Error: Unknown provider function
│
│   on <console-input> line 1:
│   (source code not available)
│
│ The function "duration_parse" is not available from the provider "time".
╵
```

`rfc3339_parse` existe depuis la 0.11.0. `duration_parse` n'est arrivée qu'en
0.13.0 : en 0.12.1, Terraform ne la connaît pas. Le message ne parle pas de
version, il faut faire le lien vous-même. La date d'arrivée d'une fonction se
lit dans le CHANGELOG du provider.

</details>

La contrainte doit donc couvrir la version qui a introduit chaque fonction
appelée. Écrivez dans `main.tf` une contrainte qui admet `0.13.0` et toutes
les versions suivantes. Réinstallez avec `-upgrade`, vérifiez la version
retenue, puis rejouez `duration_parse` dans la console :

```bash
terraform init -input=false -upgrade
terraform version -json | jq .provider_selections
```

<details>
<summary>La contrainte et la sortie</summary>

La contrainte est `">= 0.13.0"`.

```text
{
  "registry.terraform.io/hashicorp/time": "0.14.2"
}
```

Dans la console, `provider::time::duration_parse("1h30m").minutes` rend à
nouveau `90`. Votre version peut être plus récente.

</details>

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le, puis comptez les répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-fonctions
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-provider-defined-functions
dsoxlab check write-code-provider-defined-functions
```

```text
╭─ Résultat : write-code-provider-defined-functions ─╮
│  0 / 100 pts                                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/6 tests                   │
╰────────────────────────────────────────────────────╯
```

0 sur 6 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : déclarer le provider intégré sous un autre nom local,
poser les bonnes contraintes de version, et faire circuler une valeur décodée
puis réencodée jusqu'à un fichier.

```bash
dsoxlab run write-code-provider-defined-functions
dsoxlab challenge write-code-provider-defined-functions
```
