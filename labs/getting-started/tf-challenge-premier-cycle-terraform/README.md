# Take over a first Terraform configuration and apply it

Challenge of the **Discover Terraform** module. It applies the gestures of the
module to a configuration you did not write: format, validate, declare and
lock the providers, read an existing file, apply, then check that a second
plan announces nothing. Seven checks, pass mark 70, no hint.

| | |
|---|---|
| Workstation | Terraform 1.17 on the PATH, access to the Terraform registry for `init` |
| Duration | about 30 minutes |
| Related page | [Challenge: a first Terraform cycle](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/premier-cycle-terraform/#mettre-en-pratique) (French) |

```bash
dsoxlab run    tf-challenge-premier-cycle-terraform
dsoxlab check  tf-challenge-premier-cycle-terraform
dsoxlab submit tf-challenge-premier-cycle-terraform
```

The brief is in `dsoxlab challenge`.
