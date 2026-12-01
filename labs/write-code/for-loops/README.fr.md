# Parcourir une liste avec son index, remodeler une map, indexer une liste d'objets

La leçon présente l'expression `for` : tuple ou object selon les délimiteurs,
filtre `if`, groupement par ellipsis, boucles imbriquées, piège du splat sur
une map, et `for_each` alimenté par un `for`. Ce cours vous fait pratiquer
trois gestes qu'elle suppose acquis : parcourir une liste avec son index,
changer les clés et les valeurs d'une map, et transformer une liste d'objets en
map pour la donner à `for_each`.

Vous travaillez dans un répertoire d'essai de votre dossier personnel, avec des
disques, des ports et des comptes. Le challenge porte sur un catalogue de
serveurs, que vous filtrerez, regrouperez et aplatirez seul, à la fin.

Page associée : [Les boucles for en Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/boucles-for-terraform/)

## 🔧 Avant de commencer

Lancez le lab :

```bash
dsoxlab run write-code-for-loops
```

Vous êtes maintenant dans `challenge/work`, le répertoire du challenge. N'y
touchez pas pendant le cours. Les sorties ont été relevées le 1er décembre 2026
avec Terraform 1.17.2 et le provider `hashicorp/local` 2.9.1.

## 🔢 Exercice 1 : une liste, son index et ses valeurs

Déclarez une liste de disques dans un `local`, puis travaillez dans
`terraform console`, qui évalue une expression sans rien créer :

```bash
mkdir -p ~/essai-boucles && cd ~/essai-boucles
cat > main.tf <<'EOF'
locals {
  disques = ["ssd-systeme", "hdd-archives", "ssd-base"]
}
EOF
echo '[for i, d in local.disques : "vd${substr("abc", i, 1)}=${d}"]' | terraform console
```

```text
[
  "vda=ssd-systeme",
  "vdb=hdd-archives",
  "vdc=ssd-base",
]
```

Sur une liste, `for i, d` donne l'index (0, 1, 2) puis la valeur. Ici l'index
choisit la lettre du nom de périphérique. Avec une seule variable, `for d`,
vous n'obtenez que la valeur. Comparez maintenant les deux délimiteurs :

```bash
echo 'type([for d in local.disques : d])' | terraform console
echo 'type({for d in local.disques : d => length(d)})' | terraform console
```

```text
tuple([
    string,
    string,
    string,
])
object({
    hdd-archives: number,
    ssd-base: number,
    ssd-systeme: number,
})
```

Les crochets produisent un tuple, les accolades avec `=>` un object, dont les
clés sont ici les noms des disques. La valeur peut être n'importe quelle
expression, y compris un ternaire :

```bash
echo '{for d in local.disques : d => startswith(d, "ssd") ? "rapide" : "standard"}' | terraform console
```

```text
{
  "hdd-archives" = "standard"
  "ssd-base" = "rapide"
  "ssd-systeme" = "rapide"
}
```

Chaque disque garde sa place dans le résultat, avec une valeur calculée. Un
ternaire choisit une valeur. Il ne retire aucun élément.

## 🔁 Exercice 2 : changer les clés et les valeurs d'une map

Sur une map, `for nom, p` donne la clé puis la valeur, et l'une comme l'autre
se transforment. Déclarez des ports internes :

```bash
cat > ports.tf <<'EOF'
locals {
  ports_internes = {
    web = 80
    api = 8080
    adm = 9000
  }
}
EOF
echo '{for nom, p in local.ports_internes : upper(nom) => p + 30000}' | terraform console
```

```text
{
  "ADM" = 39000
  "API" = 38080
  "WEB" = 30080
}
```

Les clés passent en majuscules, les ports sont décalés de 30000. Inversez
maintenant la map, pour retrouver un service à partir de son port :

```bash
echo '{for nom, p in local.ports_internes : p => nom}' | terraform console
echo 'join(",", [for nom, p in local.ports_internes : "${nom}:${p}"])' | terraform console
```

```text
{
  "80" = "web"
  "8080" = "api"
  "9000" = "adm"
}
"adm:9000,api:8080,web:80"
```

Les clés d'un object sont toujours des chaînes : le port 80 devient `"80"`.
L'inversion ne marche que si chaque valeur est unique. La deuxième commande
produit une liste de chaînes que `join` réunit en une seule ligne. L'ordre suit
les clés triées, `adm`, `api` puis `web`, et non l'ordre de déclaration.

## 📦 Exercice 3 : donner une liste d'objets à for_each

Les comptes arrivent sous forme de liste d'objets. Passez-les à `for_each`
par une expression `for` entre crochets :

```bash
cat > comptes.tf <<'EOF'
variable "comptes" {
  type = list(object({
    login  = string
    groupe = string
  }))
  default = [
    { login = "alice", groupe = "ops" },
    { login = "bruno", groupe = "dev" },
    { login = "chloe", groupe = "ops" },
  ]
}

resource "local_file" "compte" {
  for_each = [for c in var.comptes : c]
  filename = "${path.module}/comptes/${each.key}.txt"
  content  = "groupe=${each.value.groupe}\n"
}
EOF
terraform init -input=false | grep -E "Installed|successfully"
terraform plan -input=false 2>&1 | sed -n '/^Error/,$p'
```

```text
- Installed hashicorp/local v2.9.1 (signed by HashiCorp)
Terraform has been successfully initialized!
Error: Invalid for_each argument

  on comptes.tf line 14, in resource "local_file" "compte":
  14:   for_each = [for c in var.comptes : c]
    ├────────────────
    │ var.comptes is list of object with 3 elements

The given "for_each" argument value is unsuitable: the "for_each" argument
must be a map, or set of strings, and you have provided a value of type
tuple.
```

Des crochets donnent un tuple, et `for_each` n'en veut pas : il lui faut une
clé par instance. Construisez une map dont la clé est le login :

```bash
sed -i 's/for_each = \[for c in var.comptes : c\]/for_each = { for c in var.comptes : c.login => c }/' comptes.tf
grep for_each comptes.tf
terraform apply -auto-approve -input=false | grep -E "^Apply"
terraform state list
cat comptes/chloe.txt
```

```text
  for_each = { for c in var.comptes : c.login => c }
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
local_file.compte["alice"]
local_file.compte["bruno"]
local_file.compte["chloe"]
groupe=ops
```

Chaque compte est adressé par son login, et `each.value` est l'objet complet.
Retirer `bruno` de la liste ne touchera que `compte["bruno"]`, alors qu'un
index numérique aurait décalé `chloe`. Choisissez pour clé un attribut unique
et stable : un login, pas un nom d'affichage qui peut changer.

## 🧹 Nettoyage

Tout ce que ces exercices ont créé se trouve dans le répertoire d'essai.
Supprimez-le. La dernière commande compte les répertoires d'essai qui
restent :

```bash
cd ~
rm -rf ~/essai-boucles; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez ensuite la session du lab et remettez le lab à zéro. `dsoxlab reset`
recopie les fichiers de départ du challenge dans `challenge/work`. Il vous
demande de confirmer : répondez `y`.

```bash
exit
dsoxlab reset write-code-for-loops
dsoxlab check write-code-for-loops
```

```text
╭─ Résultat : write-code-for-loops ─╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests  │
╰───────────────────────────────────╯
```

0 sur 9 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : tirer d'un catalogue de serveurs quatre résultats et
un ensemble de fiches, en filtrant, en regroupant et en aplatissant.

```bash
dsoxlab run write-code-for-loops
dsoxlab challenge write-code-for-loops
```
