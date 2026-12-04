# Challenge: generate server configurations from a catalogue

## The situation

A team describes its server roles in `roles.auto.tfvars.json`: for each role,
whether it is active and which packages to install. From it, Terraform derives,
for each role, a server identifier (`random_id.serveur`) and a cloud-init
user-data file (`user-data/<role>.cfg`). A fleet identifier
(`random_id.flotte`) is shared by all.

The configuration has been applied as is. It sorts the servers by position,
and that causes three problems:

- removing a role from the catalogue shifts every role after it, which then
  changes identifier;
- the `batch` role is disabled, yet it still has its server and its file;
- the packages of a role sit in a single cloud-init part, and the time zone is
  written by hand.

## The requirements

1. Each server is identified by the **name of its role**: `random_id.serveur`,
   `local_file.user_data` and `data.cloudinit_config.role` keep these names,
   and their instances are addressed by the role name.
2. The servers of the active roles **keep their current identifier**. None is
   recreated. The user-data files may be rewritten.
3. A **disabled** role has neither server nor user-data file.
4. Removing a role from the catalogue must destroy only that role's
   identifier.
5. Each user-data holds the common part `00-commun`, then **one cloud-init
   part per package** of the role, which installs that package alone. The
   number of parts follows the list of packages.
6. The fleet identifier must never be destroyable: Terraform refuses to do it,
   even on a `terraform destroy`.
7. A catalogue holding a package name with a capital letter or a space is
   refused before anything is created, with a message that says so.
8. The time zone of the common part is read from `commun/fuseau.txt`. It is no
   longer written in the code.

Change neither `roles.auto.tfvars.json` nor `commun/fuseau.txt`. The
configuration is applied, and a second plan announces nothing.

## How you are graded

The challenge is graded on the state, on the disk, then on plans the grader
replays without applying anything: with one role less, with more packages,
with a misspelled package, and with another time zone. The **eight checks
weigh the same**. The threshold is **70 out of 100**.

A recreated server cannot be undone: its original identifier is lost. To start
over, `dsoxlab reset tf-challenge-generer-depuis-un-catalogue`.

No hints are offered: the module's lessons taught everything.

```bash
dsoxlab check  tf-challenge-generer-depuis-un-catalogue
dsoxlab submit tf-challenge-generer-depuis-un-catalogue
```
