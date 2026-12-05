# Separate dev and prod

Challenge of the **Environments** module. It combines the module's skills:
repository layout, separating environments, per-environment values,
workspaces and reading one stack from another. The ground is already applied.
Seven checks, threshold 70, no hints.

| | |
|---|---|
| Machine | Terraform 1.17 and git on the PATH, Ansible for the preparation |
| Duration | about 45 minutes |
| Related page | [Challenge: separate dev and prod](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/challenges/separate-dev-and-prod/#put-it-into-practice) |

```bash
dsoxlab run    tf-challenge-separer-dev-et-prod
dsoxlab check  tf-challenge-separer-dev-et-prod
dsoxlab submit tf-challenge-separer-dev-et-prod
```

The brief is in `dsoxlab challenge`.
