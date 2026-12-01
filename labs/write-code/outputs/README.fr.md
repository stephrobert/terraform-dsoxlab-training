# Lire un output depuis un script, et ce que sensitive cache vraiment

La leçon présente les arguments d'un bloc `output`, la propagation de la
sensibilité, `nonsensitive()` et `precondition`. Ce cours se place de l'autre
côté : celui qui lit les outputs. Vous verrez comment un script récupère une
valeur sans guillemets, ce que `sensitive` masque et ce qu'il laisse lisible,
et pourquoi l'output d'un module n'apparaît pas tout seul à la racine.

Vous travaillez dans des répertoires d'essai de votre dossier personnel, avec
des outputs `nom_projet`, `adresses`, `jeton` et `contact`, sans aucun provider.
Le challenge porte sur d'autres outputs, que vous écrirez seul, à la fin.

Page associée : [Les outputs en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/outputs-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-outputs
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Ce cours utilise `jq` pour lire du JSON :

```bash
jq --version
```

```text
jq-1.7
```

Les sorties ont été relevées le 1er décembre 2026 avec Terraform 1.17.2 et
jq 1.7.

## 📤 Exercice 1 : récupérer un output dans un script

Déclarez une chaîne et une map en outputs :

```bash
mkdir -p ~/essai-outputs && cd ~/essai-outputs
cat > main.tf <<'EOF'
locals {
  serveurs = {
    web = "10.0.0.11"
    api = "10.0.0.12"
  }
}

output "nom_projet" {
  value = "vitrine"
}

output "adresses" {
  value = local.serveurs
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

adresses = {
  "api" = "10.0.0.12"
  "web" = "10.0.0.11"
}
nom_projet = "vitrine"
```

Lisez un seul output, d'abord tel quel, puis avec `-raw` dans une commande
shell :

```bash
terraform output nom_projet
echo "projet=$(terraform output -raw nom_projet)"
```

```text
"vitrine"
projet=vitrine
```

Sans option, Terraform affiche la valeur en syntaxe HCL, guillemets compris. Un
script qui la recopie dans un nom de fichier ou une URL garderait ces
guillemets. `-raw` rend la chaîne nue. Essayez-le sur la map :

```bash
terraform output -raw adresses
```

```text

Error: Unsupported value for raw output

The -raw option only supports strings, numbers, and boolean values, but
output value "adresses" is object.

Use the -json option for machine-readable representations of output values
that have complex types.
```

`-raw` ne sait rendre qu'une valeur simple. Pour une map, une liste ou un
objet, passez par `-json` et `jq` :

```bash
terraform output -json adresses | jq -r .api
```

```text
10.0.0.12
```

## 🔐 Exercice 2 : ce que sensitive masque, et ce qu'il laisse lisible

Ajoutez une variable sensible et l'output qui l'expose :

```bash
cat >> main.tf <<'EOF'

variable "jeton" {
  type      = string
  sensitive = true
  default   = "tk-4f9a2c"
}

output "jeton" {
  value     = var.jeton
  sensitive = true
}
EOF
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

adresses = {
  "api" = "10.0.0.12"
  "web" = "10.0.0.11"
}
jeton = <sensitive>
nom_projet = "vitrine"
```

Dans la liste des outputs, le jeton est masqué. Demandez-le maintenant par son
nom, puis en JSON, puis dans le state :

```bash
terraform output jeton
terraform output -json | jq -c .jeton
jq .outputs.jeton.value terraform.tfstate
```

```text
"tk-4f9a2c"
{"sensitive":true,"type":"string","value":"tk-4f9a2c"}
"tk-4f9a2c"
```

Les trois commandes rendent le jeton en clair. `sensitive` évite qu'un secret
s'affiche par accident dans un plan, un apply ou un journal de CI. Il ne
protège pas contre quelqu'un qui demande la valeur, ni contre la lecture du
state. Le state se protège à part : stockage chiffré et accès restreint.

## 🔗 Exercice 3 : l'output d'un module

Écrivez un module `annuaire` qui déclare un output, et appelez-le depuis la
racine :

```bash
mkdir -p ~/essai-module/modules/annuaire && cd ~/essai-module
cat > modules/annuaire/main.tf <<'EOF'
output "contact" {
  value = "ops@exemple.test"
}
EOF
cat > main.tf <<'EOF'
module "annuaire" {
  source = "./modules/annuaire"
}
EOF
terraform init -input=false | grep -E "annuaire in|successfully"
terraform apply -auto-approve | tail -1
terraform output
```

```text
- annuaire in modules/annuaire
Terraform has been successfully initialized!
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Warning: No outputs found

The state file either has no outputs defined, or all the defined outputs are
empty. Please define an output in your configuration with the `output`
keyword and run `terraform refresh` for it to become available. If you are
using interpolation, please verify the interpolated value is not empty. You
can use the `terraform console` command to assist.
```

`terraform output` ne liste que les outputs de la racine. L'output du module
existe pourtant : la racine peut le lire sous le nom `module.annuaire.contact`.
`terraform console` évalue une expression sans rien appliquer :

```bash
echo "module.annuaire.contact" | terraform console
```

```text
"ops@exemple.test"
```

Pour le rendre visible à la sortie du projet, la racine doit le réexposer dans
son propre output :

```bash
cat >> main.tf <<'EOF'

output "contact" {
  value = module.annuaire.contact
}
EOF
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Outputs:

contact = "ops@exemple.test"
```

Les outputs d'un module sont son interface vers l'appelant. Seuls ceux de la
racine sortent du projet, vers vous, un script ou un autre projet.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans les deux répertoires d'essai.
Supprimez-les. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-outputs ~/essai-module; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-outputs
dsoxlab check write-code-outputs
```

```text
╭── Résultat : write-code-outputs ──╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/8 tests  │
╰───────────────────────────────────╯
```

0 sur 8 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : exposer un secret sans l'afficher, contraindre le
type d'un output, publier une empreinte sans jamais publier le secret, et
bloquer un output tant qu'une condition n'est pas remplie.

```bash
dsoxlab run write-code-outputs
dsoxlab challenge write-code-outputs
```
