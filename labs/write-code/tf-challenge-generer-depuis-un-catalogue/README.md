# Generate server configurations from a catalogue

Challenge of the **Write code: repeat and control** module. It combines the
module's skills: `count` and `for_each`, `for` expressions, dynamic blocks,
`lifecycle`, validation and data sources. The starting configuration is
already applied: you rework it without recreating the servers. The grader
replays the plan with other catalogues than yours. Eight checks, threshold 70,
no hints.

| | |
|---|---|
| Machine | Terraform 1.17 on the PATH, Ansible for the preparation |
| Duration | about 45 minutes |
| Related page | [Challenge: generate from a catalogue](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/challenges/generer-depuis-un-catalogue/#mettre-en-pratique) (in French) |

```bash
dsoxlab run    tf-challenge-generer-depuis-un-catalogue
dsoxlab check  tf-challenge-generer-depuis-un-catalogue
dsoxlab submit tf-challenge-generer-depuis-un-catalogue
```

The brief is in `dsoxlab challenge`.
