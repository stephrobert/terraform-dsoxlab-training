# Challenge: take over a state without recreating anything

## The situation

The platform was applied with its old code. Its local state,
`terraform.tfstate`, knows the service name, two nodes, the on-call
instruction and the 2025 operations report.

Since then, the team changed several things without going through Terraform:

- the code was **reorganized** (`main.tf`): the service name is now
  `random_pet.nom`, and the nodes are `random_id.noeud["alpha"]` (the former
  first node) and `random_id.noeud["beta"]` (the former second one);
- a token was **created by hand**. Its value is in `adoption/jeton.txt`, and
  the code already declares it as `random_string.jeton`;
- the report `archive/rapport-2025.txt` must no longer be managed by
  Terraform, but it must **stay on the disk**;
- the instruction `consigne/astreinte.txt` was **corrected by hand**. The
  correction is the right one;
- `backend.tf` declares a `local` backend whose location is not written in the
  code.

## The requirements

1. Before any operation, a **backup** of the state is taken in
   `sauvegardes/avant-reprise.tfstate`.
2. The state now lives in `etats/plateforme.tfstate`. This location comes from
   a file `etat.local.tfbackend` passed to `terraform init`, never from the
   code. It is the same state as before: it is not started over.
3. The service name and both nodes keep their values, at their new addresses.
   No object is recreated.
4. The token is in the state with its original value.
5. The 2025 report leaves the state and stays on the disk, unchanged.
6. The correction of the instruction is accepted: the file keeps it, and the
   state holds it.
7. A `terraform plan` no longer announces anything.

Change neither `adoption/jeton.txt`, nor `consigne/astreinte.txt`, nor
`archive/rapport-2025.txt`.

## How you are graded

The challenge is graded on the state, the backend configuration, the disk and
two plans (`plan` and `plan -refresh-only`). The **seven checks weigh the
same**. The threshold is **70 out of 100**.

A recreated object cannot be undone: its original value is lost. To start
over, `dsoxlab reset tf-challenge-reprendre-un-state-sans-rien-recreer`.

No hints are offered: the module's lessons taught everything.

```bash
dsoxlab check  tf-challenge-reprendre-un-state-sans-rien-recreer
dsoxlab submit tf-challenge-reprendre-un-state-sans-rien-recreer
```
