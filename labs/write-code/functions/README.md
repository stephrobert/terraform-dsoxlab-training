# Split a network, avoid a perpetual diff, watch a function fail too late

The lesson goes through the families of functions and how to test them in
`terraform console`. This course makes you practise three points it mentions
without making you practise them: derive an addressing plan from a single
prefix, neutralise a function that changes on every plan, and see that a
function applied to a value unknown at plan time only fails at apply, after
resources have been created.

You work in scratch directories in your home directory, with an addressing
plan and `terraform_data` resources, without any provider to download. The
challenge is about other functions, which you will combine on your own at the
end.

Related lesson: [Terraform functions](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/ecrire-code/fonctions-terraform/) (in French)

## 🔧 Before you start

Start the lab:

```bash
dsoxlab run write-code-functions
```

You are now in `challenge/work`, the challenge directory. Leave it alone during
the course. This course uses `jq` to read JSON:

```bash
jq --version
```

```text
jq-1.7
```

The outputs were captured on 1 December 2026 with Terraform 1.17.2 and jq 1.7.

## 🌐 Exercise 1: derive an addressing plan from a single prefix

Declare a `/16` network and three zones. `cidrsubnet` carves one subnet per
zone, `cidrhost` gives the gateway address, `cidrnetmask` the mask:

```bash
mkdir -p ~/essai-reseau && cd ~/essai-reseau
cat > main.tf <<'EOF'
variable "reseau" {
  type    = string
  default = "10.40.0.0/16"
}

locals {
  zones = ["front", "back", "admin"]

  sous_reseaux = {
    for i, z in local.zones : z => cidrsubnet(var.reseau, 8, i)
  }
}

output "plan_adressage" {
  value = {
    for z, plage in local.sous_reseaux : z => {
      plage      = plage
      passerelle = cidrhost(plage, 1)
      masque     = cidrnetmask(plage)
    }
  }
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | sed -n '/^Outputs:/,$p'
```

```text
Terraform has been successfully initialized!
Outputs:

plan_adressage = {
  "admin" = {
    "masque" = "255.255.255.0"
    "passerelle" = "10.40.2.1"
    "plage" = "10.40.2.0/24"
  }
  "back" = {
    "masque" = "255.255.255.0"
    "passerelle" = "10.40.1.1"
    "plage" = "10.40.1.0/24"
  }
  "front" = {
    "masque" = "255.255.255.0"
    "passerelle" = "10.40.0.1"
    "plage" = "10.40.0.0/24"
  }
}
```

The `8` adds 8 bits to the prefix: a `/16` gives `/24` subnets. The position of
the zone in the list picks the subnet. Change the starting network:

```bash
terraform apply -auto-approve -var reseau=172.18.0.0/20 > /dev/null; terraform output -json plan_adressage | jq -c 'map_values(.plage)'
```

```text
{"admin":"172.18.0.32/28","back":"172.18.0.16/28","front":"172.18.0.0/28"}
```

Everything follows: a `/20` plus 8 bits gives `/28` subnets. One value to
change, instead of three ranges and three gateways written by hand. Be careful:
the number comes from the position in the list, so inserting a zone in the
middle shifts the ranges of the zones after it.

## ⏰ Exercise 2: a function that changes on every plan

`timestamp()` returns the current time. Put it in a resource:

```bash
mkdir -p ~/essai-horodatage && cd ~/essai-horodatage
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "deploye le ${timestamp()}"
}
EOF
terraform init -input=false | grep successfully
terraform apply -auto-approve | tail -1
terraform plan -detailed-exitcode | grep -E "^  # |input|^Plan:"; echo "code : ${PIPESTATUS[0]}"
```

```text
Terraform has been successfully initialized!
Apply complete! Resources: 1 added, 0 changed, 0 destroyed.
  # terraform_data.livraison will be updated in-place
      ~ input  = "deploye le 2026-12-01T16:38:05Z" -> (known after apply)
Plan: 0 to add, 1 to change, 0 to destroy.
code : 2
```

Right after the apply, the plan already proposes a change. `timestamp()` has a
new value on every run, so the plan is never empty. In a CI, the permanent code
2 hides the real changes. `${PIPESTATUS[0]}` reads the exit code of
`terraform`, not the one of `grep`. If the value must only be set at creation,
tell Terraform to ignore its changes:

```bash
cat > main.tf <<'EOF'
resource "terraform_data" "livraison" {
  input = "deploye le ${timestamp()}"

  lifecycle {
    ignore_changes = [input]
  }
}
EOF
terraform plan -detailed-exitcode > /dev/null; echo "code : $?"
```

```text
code : 0
```

The date of the first creation stays in the state, and the plan is empty
again. Your date will differ.

## 💥 Exercise 3: a function that fails at apply

Convert the output of a resource to a number. This output only exists after
creation:

```bash
mkdir -p ~/essai-tardif && cd ~/essai-tardif
cat > main.tf <<'EOF'
resource "terraform_data" "ticket" {
  input = "TCK-42"
}

output "numero" {
  value = tonumber(terraform_data.ticket.output)
}
EOF
terraform init -input=false | grep successfully
terraform plan -detailed-exitcode | grep -E "^  # |numero|^Plan:"; echo "code : ${PIPESTATUS[0]}"
```

```text
Terraform has been successfully initialized!
  # terraform_data.ticket will be created
Plan: 1 to add, 0 to change, 0 to destroy.
  + numero = (known after apply)
code : 2
```

The plan succeeds: it proposes a creation, without any error. Yet `TCK-42`
cannot become a number. At plan time, `terraform_data.ticket.output` is
unknown, so `tonumber` is not evaluated yet. Apply:

```bash
terraform apply -auto-approve 2>&1 | grep -E "Creating|Creation complete|Error|Invalid value"
terraform state list
```

```text
terraform_data.ticket: Creating...
terraform_data.ticket: Creation complete after 0s [id=ba7dc857-d19e-3ccf-f943-e76170eaa618]
Error: Invalid function argument
Invalid value for "v" parameter: cannot convert "TCK-42" to number; given
terraform_data.ticket
```

The resource is created, then the output fails. The apply stops with an error,
but the state keeps the resource: on real infrastructure, you would have a
half-done deployment. A `precondition` or a `validation` on a value known at
plan time stops this kind of error before anything is created. Your ID will
differ.

## 🧹 Clean up

Everything these exercises created lives in the three scratch directories.
Remove them. The last command counts the scratch directories left:

```bash
cd ~
rm -rf ~/essai-reseau ~/essai-horodatage ~/essai-tardif; ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Then leave the lab session and reset the lab. `dsoxlab reset` copies the
challenge starting files back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset write-code-functions
dsoxlab check write-code-functions
```

```text
╭─── Result: write-code-functions ───╮
│  0 / 100 pts                       │
│  ░░░░░░░░░░░░░░░░░░░░  0/12 tests  │
╰────────────────────────────────────╯
```

0 out of 12: this is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: turn a CSV into files addressed by
environment, read a table with a fallback value, merge tags, round a size up,
and produce a file where some sequences stay literal.

```bash
dsoxlab run write-code-functions
dsoxlab challenge write-code-functions
```
