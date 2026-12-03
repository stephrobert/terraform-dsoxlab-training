# Challenge: repair a failed apply and deliver a first infrastructure

## The situation

A colleague was preparing the workshop machine on the libvirt host of the
workstation. Her `terraform apply` failed halfway, then she was called
elsewhere. The working directory stayed as it was: her configuration, the
state she left, her inputs in `entrees.auto.tfvars.json`, the key of the
`deploiement` account in `acces/`, and the workshop playbook, `temoin.yml`.

Run `terraform plan` and read the state before touching anything: part of the
infrastructure already exists, part does not.

## The specification

1. The `<prefixe>-reseau` network is **isolated**: it lets no traffic out of
   the host. It is active and hands out the DHCP range of the inputs.
2. The `<prefixe>-vm` machine is **running**, attached to that network and to
   it only, with **768 MiB** of memory. That value comes from a variable, set
   in an automatically loaded values file.
3. The `dmacvicar/libvirt` provider stays at **0.9.9**, and its version
   constraint refuses any series other than 0.9: a 0.8 as well as a 0.10.
4. The colleague's draft volume **disappears**, from the host and from the
   state.
5. Terraform **writes the Ansible inventory** `inventaire.ini`, through a
   resource of its configuration. It holds the address the DHCP actually gave
   the machine, with the `deploiement` account and the `acces/id_ed25519` key,
   in the `atelier` group.
6. The `temoin.yml` playbook, which you do not modify, has been **run** on the
   machine with that inventory.
7. Once everything is delivered, a **second plan announces nothing**, and
   nothing that carries the prefix exists on the host outside the state.

Do not modify `entrees.auto.tfvars.json`: the grader relies on its values.

## How you are graded

The challenge is graded on the final state, never on the commands typed: what
`virsh` sees on the host, the state, the plan, the lock file, and the content
of the machine. The **six checks weigh the same**. The pass mark is **70 out
of 100**.

No hint is offered: the lessons of the module taught everything.

```bash
dsoxlab check  tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab submit tf-challenge-reparer-et-livrer-une-premiere-infra
```
