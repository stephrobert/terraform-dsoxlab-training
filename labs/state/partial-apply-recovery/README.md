# Recover from a partially failed apply

A `terraform apply` does not stop cleanly at the first error: what was created
before the error exists, and the state knows it. What failed does not exist for
Terraform. What depended on it was not attempted. To recover, you first read
these three states, then you finish the change with a new plan, reviewed,
without recreating what succeeded and without touching the state by hand.

The course works on the Vault mounts `catalogue`, `stock`, `promo` and
`soldes`, in a separate directory. The challenge is about another deployment.

Related page: [Recover from a partially failed apply](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/state/reprendre-apply-partiellement-echoue/).

## 🔧 Before you start

The lab relies on a development Vault server, started by `dsoxlab` in a Docker
container, and on Terraform 1.17. Start the lab from your computer, if it is
not already started in the learning workspace (TUI):

```bash
dsoxlab run state-partial-apply-recovery
```

You are in the challenge directory. Do not touch it during the course.

## 📚 1. Prepare the course directory

Copy the two files that describe Terraform and the connection to Vault, then
move to the course directory:

```bash
mkdir ~/cours-reprise
cp versions.tf providers.tf ~/cours-reprise/
cd ~/cours-reprise
```

A colleague has already created a `stock` mount by hand in Vault. Do the same.
First create `montage.json`, a single line:

```text
{"type": "kv-v2"}
```

Then send it to the Vault API. `-X POST` creates the object, `-H` passes the
token, `--data-binary @montage.json` sends the content of the file:

```bash
curl -s -X POST -H "X-Vault-Token: root" --data-binary @montage.json http://127.0.0.1:8200/v1/sys/mounts/stock
```

No output: Vault created the mount. Read it again, without `-X` this time:

```bash
curl -s -H "X-Vault-Token: root" http://127.0.0.1:8200/v1/sys/mounts/stock
```

Excerpt:

```text
..."accessor":"kv_e52ce4e2",...
```

You get another value, and the fields come in an order that changes from one
call to the next. Write down your accessor: you will need it later.

Vault gives each mount a new `accessor` when it is created. Two mounts with
the same path, one deleted and the other recreated, never have the same one:
it is the witness that an object was not recreated.

Now write `main.tf`. It declares two mounts and a policy that depends on both:

```hcl
resource "vault_mount" "catalogue" {
  path = "catalogue"
  type = "kv-v2"
}

resource "vault_mount" "stock" {
  path = "stock"
  type = "kv-v2"
}

resource "vault_policy" "catalogue_ecriture" {
  name   = "catalogue-ecriture"
  policy = <<-EOT
    path "${vault_mount.catalogue.path}/data/*" {
      capabilities = ["create", "update", "read"]
    }
    path "${vault_mount.stock.path}/data/*" {
      capabilities = ["read"]
    }
  EOT
}
```

`type = "kv-v2"` is a shortcut: Vault records the mount with `"type":"kv"`
and `"options":{"version":"2"}`, which the `curl` answer of step 1 shows. Both
forms designate the same secrets engine.

Initialize:

```bash
terraform init
```

## 📚 2. Save a plan

Save the plan before applying it. `-out` stores it in a file:

```bash
terraform plan -out=avant.tfplan
```

Excerpt:

```text
Plan: 3 to add, 0 to change, 0 to destroy.

Saved the plan to: avant.tfplan
```

## 📚 3. Cause the failure

The `stock` mount already exists in Vault, but Terraform does not know it.
Predict: after the next apply, how many objects of the plan will exist?

```bash
terraform apply
```

Answer `yes`. Then read the exit code:

```bash
echo $?
```

**Answer:**

End of the output:

```text
vault_mount.catalogue: Creating...
vault_mount.stock: Creating...
vault_mount.catalogue: Creation complete after 0s [id=catalogue]

Error: error writing to Vault: Error making API request.

URL: POST http://127.0.0.1:8200/v1/sys/mounts/stock
Code: 400. Errors:

* path is already in use at stock/
```

```text
1
```

Only one: `catalogue`. `stock` failed, because the path is taken. The policy,
which depends on `stock`, was not attempted. Exit code 1 says the failure, but
not what succeeded.

## 📚 4. Read what really exists

Predict: what does the state hold?

```bash
terraform state list
```

**Answer:**

```text
vault_mount.catalogue
```

Only the created object is there. Read its accessor in the state:

```bash
terraform state show vault_mount.catalogue
```

Excerpt:

```text
resource "vault_mount" "catalogue" {
    accessor                     = "kv_44beed6d"
    id                           = "catalogue"
    path                         = "catalogue"
    type                         = "kv-v2"
```

Your turn: read the same mount in Vault, with the `curl` command of step 1,
and compare the two accessors.

**Answer:**

```bash
curl -s -H "X-Vault-Token: root" http://127.0.0.1:8200/v1/sys/mounts/catalogue
```

The answer carries the same accessor as the state, here
`"accessor":"kv_44beed6d"`: the state and Vault talk about the same object. What succeeded is in order.

## 📚 5. The plan saved before the failure

Predict: can you apply `avant.tfplan` to finish?

```bash
terraform apply avant.tfplan
```

**Answer:**

```text
Error: Saved plan is stale

The given plan file can no longer be applied because the state was changed by
another operation after the plan was created.
```

No. The plan was computed on an empty state. Since then, the apply wrote
`catalogue` into the state: the plan no longer describes the situation, and
Terraform refuses to run it. After a failure, you always start from a new
plan.

## 📚 6. Repair: attach reality to the state

The colleague's `stock` mount is the right one: Terraform must manage it,
without recreating it. An `import` block adopts it. Add at the end of
`main.tf`, filling the blanks:

```hcl
import {
  to = vault_mount._____
  id = "_____"
}
```

`to` is the address in the configuration, `id` the identifier of the object
in Vault, here its path. Read the new plan before applying:

```bash
terraform plan
```

**Answer:**

`to = vault_mount.stock` and `id = "stock"`. Excerpt of the plan:

```text
vault_mount.stock: Preparing import... [id=stock]

Plan: 1 to import, 1 to add, 0 to change, 0 to destroy.
```

One import for `stock`, one creation for the policy, nothing to recreate.
Apply:

```bash
terraform apply
```

End of the output:

```text
vault_mount.stock: Importing... [id=stock]
vault_mount.stock: Import complete [id=stock]
vault_policy.catalogue_ecriture: Creating...
vault_policy.catalogue_ecriture: Creation complete after 0s [id=catalogue-ecriture]

Apply complete! Resources: 1 imported, 1 added, 0 changed, 0 destroyed.
```

Your turn: check in the state that `stock` carries the accessor noted in
step 1.

**Answer:**

`terraform state show vault_mount.stock` shows `accessor = "kv_e52ce4e2"`: it
is the colleague's mount, adopted and not recreated.

## 📚 7. The wrong backup

At each apply, Terraform keeps the previous state in
`terraform.tfstate.backup`. This one predates the import. Try to put it back:

```bash
ls
terraform state push terraform.tfstate.backup
```

```text
Failed to write state: cannot import state with serial 3 over newer state with serial 5
```

Terraform refuses: each write of the state increases its `serial`, and it does
not let an older state overwrite a more recent one. Look anyway at what this
old state would propose. `-state` reads another state file, without writing
anything:

```bash
terraform plan -state=terraform.tfstate.backup
```

Predict: what will it propose?

**Answer:**

Excerpt:

```text
Warning: Deprecated flag: -state

Plan: 1 to import, 1 to add, 0 to change, 0 to destroy.
```

It would import `stock` again and recreate the policy, while both exist. A
backup describes the world as it was. When reality has moved on, restoring it
puts the state back in disagreement with reality: you keep the current state.
To know when a restore is the right move, see the `state-backup-restore-state`
lab.

## 📚 8. Compensate: undo what was created

A second change adds two mounts, `promo` and `soldes`. First create a `soldes`
mount by hand, as in step 1:

```bash
curl -s -X POST -H "X-Vault-Token: root" --data-binary @montage.json http://127.0.0.1:8200/v1/sys/mounts/soldes
```

Add these two mounts at the end of `main.tf`:

```hcl
resource "vault_mount" "promo" {
  path = "promo"
  type = "kv-v2"
}

resource "vault_mount" "soldes" {
  path = "soldes"
  type = "kv-v2"
}
```

Apply, then read the state:

```bash
terraform apply
terraform state list
```

Excerpt:

```text
vault_mount.promo: Creation complete after 0s [id=promo]

Error: error writing to Vault: Error making API request.

* path is already in use at soldes/
```

```text
vault_mount.catalogue
vault_mount.promo
vault_mount.stock
vault_policy.catalogue_ecriture
```

This time, the existing `soldes` is not yours: the change must be abandoned.
Your turn: undo what was created, through the code and a reviewed plan,
without deleting anything by hand in Vault.

**Answer:**

Remove the two `promo` and `soldes` blocks from `main.tf`, then:

```bash
terraform plan
terraform apply
```

Excerpt:

```text
Plan: 0 to add, 0 to change, 1 to destroy.
vault_mount.promo: Destroying... [id=promo]
vault_mount.promo: Destruction complete after 0s

Apply complete! Resources: 0 added, 0 changed, 1 destroyed.
```

The plan only removes `promo`, the only object this change created. The other
person's `soldes` mount stays in place. In step 6, reality was right, and the
code adopted it. Here, the code is right, and reality follows.

## 📚 9. Check the end

A plan that no longer proposes anything proves that the code and reality are
aligned. `-detailed-exitcode` says it through the exit code: 0 if nothing
changes, 2 if something would change, 1 on error.

```bash
terraform plan -detailed-exitcode
echo $?
```

**Answer:**

```text
No changes. Your infrastructure matches the configuration.
```

```text
0
```

## 📚 10. Clean up

Remove the `soldes` mount, created by hand. `-X DELETE` deletes the object:

```bash
curl -s -X DELETE -H "X-Vault-Token: root" http://127.0.0.1:8200/v1/sys/mounts/soldes
```

Remove the objects managed by the course. `apply -destroy` computes a plan
that removes everything the state manages; answer `yes`:

```bash
terraform apply -destroy
```

End of the output:

```text
Apply complete! Resources: 0 added, 0 changed, 3 destroyed.
```

Then the course directory:

```bash
cd
rm -r ~/cours-reprise
```

## 🎯 The challenge

Go back to the lab directory and follow the statement (`dsoxlab challenge`).
When you are done, run `dsoxlab check state-partial-apply-recovery`.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `path is already in use` | an object with this path already exists, outside the state | decide whether it is yours: `import`, or abandon the change |
| `Saved plan is stale` | the state changed since the plan | make a new plan, review it |
| `cannot import state with serial ... over newer state` | a backup older than the current state | keep the current state |
| the plan wants to create an object that exists | the state does not know it | `import`, after checking it is the right object |
| `Unsupported Terraform Core version` | Terraform of the computer outside 1.17 | install Terraform 1.17 |
