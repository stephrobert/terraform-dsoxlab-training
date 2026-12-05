# Take over a state without recreating anything

Challenge of the **State** module. It combines the module's skills: backends
and partial configuration, backup, moving addresses, adopting an existing
object, leaving management and diagnosing drift. The platform is already
applied: you take it over without recreating any object. Seven checks,
threshold 70, no hints.

| | |
|---|---|
| Machine | Terraform 1.17 on the PATH, Ansible for the preparation |
| Duration | about 45 minutes |
| Related page | [Challenge: take over a state without recreating anything](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/challenges/take-over-a-state-without-recreating-anything/#put-it-into-practice) |

```bash
dsoxlab run    tf-challenge-reprendre-un-state-sans-rien-recreer
dsoxlab check  tf-challenge-reprendre-un-state-sans-rien-recreer
dsoxlab submit tf-challenge-reprendre-un-state-sans-rien-recreer
```

The brief is in `dsoxlab challenge`.
