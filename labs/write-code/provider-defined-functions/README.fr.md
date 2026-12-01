# Trouver, appeler et dater une fonction de provider

La leçon explique ce qu'est une fonction définie par un provider, comment
déclarer le provider qui la porte, et comment prouver d'où elle vient. Elle
s'appuie sur le provider intégré `terraform` et sur `hashicorp/local`. Ce cours
applique ces gestes à un autre provider, `hashicorp/time` : lire la signature
d'une fonction dans le schéma, l'appeler dans la console, et constater qu'une
fonction n'existe qu'à partir d'une version donnée du provider.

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

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2, le
provider `hashicorp/time` 0.14.2 (et 0.12.1 à l'exercice 3) et jq 1.7.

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
terraform init -input=false | grep -E "Installed|successfully"
terraform providers schema -json | jq -r '.provider_schemas["registry.terraform.io/hashicorp/time"].functions | keys[]'
```

```text
- Installed hashicorp/time v0.14.2 (signed by HashiCorp)
Terraform has been successfully initialized!
duration_parse
rfc3339_parse
unix_timestamp_parse
```

Le provider apporte trois fonctions. Le schéma dit aussi ce que chacune attend
et ce qu'elle rend :

```bash
terraform providers schema -json | jq -c '.provider_schemas["registry.terraform.io/hashicorp/time"].functions.duration_parse | {summary, parametres: [.parameters[] | {name, type}], retour: .return_type[0]}'
```

```text
{"summary":"Parse a [Go duration string](https://pkg.go.dev/time#ParseDuration) into an object","parametres":[{"name":"duration","type":"string"}],"retour":"object"}
```

`duration_parse` prend une chaîne et rend un objet. C'est la documentation de
la version installée, lue sans quitter le terminal.

## ⏱️ Exercice 2 : appeler les fonctions dans la console

Une fonction de provider s'appelle `provider::<nom local>::<fonction>`.
Découpez une date au format RFC 3339 :

```bash
echo 'provider::time::rfc3339_parse("2026-12-01T08:30:00+01:00")' | terraform console
```

```text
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
L'objet rendu se lit comme n'importe quel objet :

```bash
echo 'provider::time::duration_parse("1h30m").minutes' | terraform console
echo 'provider::time::rfc3339_parse("01/12/2026")' | terraform console
```

```text
90

Error: Invalid function argument

  on <console-input> line 1:
  (source code not available)

Invalid value for "timestamp" parameter: Error parsing RFC3339 timestamp:
"01/12/2026" is not a valid RFC3339 timestamp.

```

Une date au mauvais format est refusée par le provider, avec un message qui
nomme le paramètre fautif.

## 📅 Exercice 3 : une fonction absente d'une version plus ancienne

Resserrez la contrainte sur la série 0.12, et réinstallez :

```bash
sed -i 's/version = "~> 0.14"/version = "~> 0.12.0"/' main.tf
terraform init -input=false -upgrade | grep -E "Installed|successfully"
echo 'provider::time::rfc3339_parse("2026-12-01T08:30:00Z").year' | terraform console
echo 'provider::time::duration_parse("1h30m").minutes' | terraform console
```

```text
- Installed hashicorp/time v0.12.1 (signed by HashiCorp)
Terraform has been successfully initialized!
2026

Error: Unknown provider function

  on <console-input> line 1:
  (source code not available)

The function "duration_parse" is not available from the provider "time".

```

L'`init` réussit, et `rfc3339_parse` fonctionne, car elle existe depuis la
0.11.0. `duration_parse` n'est arrivée qu'en 0.13.0 : en 0.12.1, Terraform ne
la connaît pas. Le message ne parle pas de version, il faut faire le lien
vous-même. La contrainte doit donc couvrir la version qui a introduit chaque
fonction appelée :

```bash
sed -i 's/version = "~> 0.12.0"/version = ">= 0.13.0"/' main.tf
terraform init -input=false -upgrade | grep -E "Installed|successfully"
echo 'provider::time::duration_parse("1h30m").minutes' | terraform console
```

```text
- Installed hashicorp/time v0.14.2 (signed by HashiCorp)
Terraform has been successfully initialized!
90
```

La date d'arrivée d'une fonction se lit dans le CHANGELOG du provider.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-fonctions; ls -d ~/essai-* 2>/dev/null | wc -l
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
