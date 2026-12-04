# Deliver a secret without leaving a trace

Challenge of the **Write code: protect and polish the code** module. It
combines the module's skills: `sensitive`, ephemeral resources, write-only
arguments and secrets read from Vault. The starting configuration is already
applied, and it leaves secrets everywhere. The grader reads Vault, the state, a
plan it saves itself and your files. Five checks, threshold 70, no hints.

| | |
|---|---|
| Machine | Terraform 1.17 on the PATH, Docker for the Vault server, Ansible for the preparation |
| Duration | about 40 minutes |
| Related page | [Challenge: deliver a secret without a trace](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/livrer-un-secret-sans-trace/#mettre-en-pratique) (in French) |

```bash
dsoxlab run    tf-challenge-livrer-un-secret-sans-trace
dsoxlab check  tf-challenge-livrer-un-secret-sans-trace
dsoxlab submit tf-challenge-livrer-un-secret-sans-trace
```

The brief is in `dsoxlab challenge`.
