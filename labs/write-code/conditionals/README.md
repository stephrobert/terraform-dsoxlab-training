# Test an empty list, place the parentheses, check a whole list

The lesson presents the conditional expression, branch conversion, operator
precedence, the equality trap on collections and the four levels of
conditions. This course makes you write three conditions that trip people up
in practice: telling whether a list is empty, combining `||` and `&&` without
allowing more than intended, and checking a rule on every element of a list.

You work in a scratch directory in your home directory, with the variables
`alias_dns`, `env`, `urgence`, `approuve` and `ports`, and no provider at all.
The challenge is about other variables and about the control blocks, which you
will write on your own, at the end.

Related lesson: [Conditions in Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/conditions-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-conditionals
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. The outputs were captured on 1 December 2026 with Terraform 1.17.2.

## ⚖️ Exercise 1: tell whether a list is empty

Declare a list of DNS aliases, empty by default, and test it in two ways:

```bash
mkdir -p ~/essai-conditions && cd ~/essai-conditions
cat > main.tf <<'EOF'
variable "alias_dns" {
  type    = list(string)
  default = []
}

output "sans_alias_egalite" {
  value = var.alias_dns == []
}

output "sans_alias_longueur" {
  value = length(var.alias_dns) == 0
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

sans_alias_egalite = false
sans_alias_longueur = true
```

The list is empty, and yet `== []` returns `false`. Look at both types:

```bash
echo 'type([])' | terraform console
echo 'type(var.alias_dns)' | terraform console
```

```text
tuple([])
list(string)
```

`[]` written in the code is an empty tuple. The variable is a `list(string)`.
`==` also compares the types, so the two are never equal. A condition
`var.alias_dns == [] ? ... : ...` would always take the same branch, with no
error and no warning. To test that a collection is empty, compare its length
to 0.

## 🔀 Exercise 2: `&&` comes before `||`

The intended rule: a deployment must be approved, and take place in `dev` or in
an emergency (`urgence`). Write it without parentheses:

```bash
cat > garde.tf <<'EOF'
variable "env" {
  type    = string
  default = "dev"
}

variable "urgence" {
  type    = bool
  default = true
}

variable "approuve" {
  type    = bool
  default = false
}

output "deploiement_autorise" {
  value = var.env == "dev" || var.urgence && var.approuve
}
EOF
terraform apply -auto-approve -var env=dev -var urgence=false | grep "^deploiement"
```

```text
deploiement_autorise = true
```

The deployment is not approved, and it is allowed anyway. `&&` is evaluated
before `||`, so Terraform reads `dev || (urgence && approuve)`: in `dev`, the
approval no longer counts. Place the parentheses that express the rule:

```bash
sed -i 's/value = var.env == "dev" || var.urgence \&\& var.approuve/value = (var.env == "dev" || var.urgence) \&\& var.approuve/' garde.tf
grep "value =" garde.tf
terraform apply -auto-approve -var env=dev -var urgence=false | grep "^deploiement"
terraform apply -auto-approve -var env=dev -var urgence=false -var approuve=true | grep "^deploiement"
```

```text
  value = (var.env == "dev" || var.urgence) && var.approuve
deploiement_autorise = false
deploiement_autorise = true
```

Without approval, the deployment is now refused. With it, it goes through. As
soon as a condition mixes `||` and `&&`, write the parentheses, even when the
default order suits you: whoever reads the code should not have to know the
precedence table.

## ✅ Exercise 3: check every element of a list

`alltrue` returns `true` if all the elements of a list are true, `anytrue` if
at least one is. Combined with a `for` expression, they check a rule on every
element. Remove the file from exercise 2 and declare a list of ports:

```bash
rm garde.tf
cat > ports.tf <<'EOF'
variable "ports" {
  type    = list(number)
  default = [8080, 8443, 9100]
}

output "tous_non_privilegies" {
  value = alltrue([for p in var.ports : p >= 1024])
}

output "expose_le_web" {
  value = anytrue([for p in var.ports : contains([80, 443, 8080, 8443], p)])
}
EOF
terraform apply -auto-approve | grep -E "^(tous|expose)"
terraform apply -auto-approve -var 'ports=[22, 9100]' | grep -E '^(tous|expose)'
```

```text
expose_le_web = true
tous_non_privilegies = true
expose_le_web = false
tous_non_privilegies = false
```

With port 22, a privileged port, `alltrue` turns `false`, and no web port is
exposed any more. Try an empty list:

```bash
terraform apply -auto-approve -var 'ports=[]' | grep -E '^(tous|expose)'
```

```text
expose_le_web = false
tous_non_privilegies = true
```

On an empty list, `alltrue` returns `true`: no element contradicts the rule. If
an empty list must be refused, add the condition `length(var.ports) > 0`. This
is the kind of expression you then put in a `validation` or a `precondition`.

## 🧹 Clean up

Everything these exercises created lives in the scratch directory. Remove it.
The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-conditions; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-conditionals
dsoxlab check write-code-conditionals
```

```text
╭─ Result: write-code-conditionals ──╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/15 tests  │
╰────────────────────────────────────╯
```

0 out of 15: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: pick values according to the environment,
refuse a variable based on the value of another, make an output disappear, and
place each guard at the right level.

```bash
dsoxlab run write-code-conditionals
dsoxlab challenge write-code-conditionals
```
