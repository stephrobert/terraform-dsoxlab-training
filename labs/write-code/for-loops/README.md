# Walk a list with its index, reshape a map, key a list of objects

The lesson presents the `for` expression: tuple or object depending on the
delimiters, the `if` filter, grouping with the ellipsis, nested loops, the
splat trap on a map, and `for_each` fed by a `for`. This course makes you
practise three gestures it takes for granted: walking a list with its index,
changing the keys and values of a map, and turning a list of objects into a map
to hand to `for_each`.

You work in a scratch directory in your home directory, with disks, ports and
accounts. The challenge is about a catalogue of servers, which you will filter,
group and flatten on your own, at the end.

Related lesson: [for loops in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/boucles-for-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-for-loops
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2
and the `hashicorp/local` 2.9.1 provider.

## 🔢 Exercise 1: a list, its index and its values

Declare a list of disks in a `local`, then work in `terraform console`, which
evaluates an expression without creating anything:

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

On a list, `for i, d` gives the index (0, 1, 2) then the value. Here the index
picks the letter of the device name. With a single variable, `for d`, you only
get the value. Now compare the two delimiters:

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

Square brackets produce a tuple, braces with `=>` an object, whose keys are the
disk names here. The value can be any expression, including a ternary:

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

Each disk keeps its place in the result, with a computed value (`rapide` means
fast). A ternary picks a value. It does not remove any element.

## 🔁 Exercise 2: change the keys and values of a map

On a map, `for nom, p` gives the key then the value, and both can be
transformed. Declare internal ports:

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

The keys go upper case, the ports are shifted by 30000. Now invert the map, to
find a service from its port:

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

The keys of an object are always strings: port 80 becomes `"80"`. Inverting
only works if each value is unique. The second command produces a list of
strings that `join` merges into one line. The order follows the sorted keys,
`adm`, `api` then `web`, not the declaration order.

## 📦 Exercise 3: hand a list of objects to for_each

The accounts come as a list of objects. Pass them to `for_each` through a `for`
expression in square brackets:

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

Square brackets give a tuple, and `for_each` refuses it: it needs one key per
instance. Build a map whose key is the login:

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

Each account is addressed by its login, and `each.value` is the whole object.
Removing `bruno` from the list will only touch `compte["bruno"]`, whereas a
numeric index would have shifted `chloe`. Pick a unique and stable attribute as
the key: a login, not a display name that may change.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-boucles; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-for-loops
dsoxlab check write-code-for-loops
```

```text
╭── Result: write-code-for-loops ───╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/9 tests  │
╰───────────────────────────────────╯
```

0 out of 9: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: draw four results and a set of files from a
catalogue of servers, by filtering, grouping and flattening.

```bash
dsoxlab run write-code-for-loops
dsoxlab challenge write-code-for-loops
```
