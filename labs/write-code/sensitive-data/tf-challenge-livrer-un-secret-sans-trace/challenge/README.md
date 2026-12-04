# Challenge: deliver a secret without leaving a trace

## The situation

The billing application reads its configuration from Vault, at
`secret/facturation/config`: its database password (`mot_de_passe`) and its
payment API token (`jeton`). Terraform writes this secret.

The configuration has been applied as is, and it causes three problems:

- the password is kept in the state, and an output copies it;
- the token is written in clear text in `jeton.auto.tfvars`, and it is
  **outdated**: the payment partner has handed over a new one, stored in Vault
  at `secret/partenaires/facturation`, key `jeton`;
- the application secret also ends up in the state, and in any saved plan.

The development Vault server runs on `http://127.0.0.1:8200`, token `root`.
The provider is already configured in `providers.tf`.

## The requirements

1. `secret/facturation/config` holds a password of at least 24 characters and
   the partner's **current** token.
2. Neither the password nor the token reaches the state. No output holds them,
   even masked.
3. Neither appears in a saved plan (`terraform plan -out`, read back with
   `terraform show -json`).
4. Once the rework is applied, **rotate the password once**: the secret gets a
   new password through a new version of the write. The secret
   `secret/facturation/config` is never recreated: it is updated, and its
   history is kept.
5. No file in the folder holds one of the secrets, nor the old token. The
   state backup counts.

Do not touch the partner's secret. The configuration is applied, and a second
plan announces nothing.

## How you are graded

The challenge is graded in Vault, in the state, in a plan the grader saves
itself and on the disk. The **five checks weigh the same**. The threshold is
**70 out of 100**.

A recreated secret cannot be undone: its history is lost. To start over,
`dsoxlab reset tf-challenge-livrer-un-secret-sans-trace`.

No hints are offered: the module's lessons taught everything.

```bash
dsoxlab check  tf-challenge-livrer-un-secret-sans-trace
dsoxlab submit tf-challenge-livrer-un-secret-sans-trace
```
