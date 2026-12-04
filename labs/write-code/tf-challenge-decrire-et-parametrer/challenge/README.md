# Challenge: describe and parameterize a demo stand

## The situation

The Nantes team is preparing a demo stand for trade shows. Its Terraform
configuration, in `main.tf`, draws a theme and an access token at random,
writes the poster and the programme of the stand to `stand/`, archives the
programme in `archives/`, then checks that the programme was written.

Everything is hard-coded for the Nantes show: the `stand-nantes-2027` name
comes back everywhere, and so does the number of screens. The team already
put its values in `terraform.tfvars`, but no variable reads them yet. The next
show takes place in Lyon, and that is the one to deploy.

## The specification

1. The configuration reads three variables: `evenement` (text), `annee` and
   `nb_ecrans` (numbers). A number of screens outside 1 to 6 is **refused at
   plan time**, before any creation, and so is a value that is not a number.
2. The stand name is `<evenement>-<annee>`. It is **computed only once**, and
   everything the configuration names derives from it: the theme and the
   three files. No event name is written in the `.tf` files any more.
3. A **`prod.tfvars`** file holds the Lyon values: `evenement` is
   `stand-lyon` and `nb_ecrans` is `5`. The year stays the one from
   `terraform.tfvars`, which you do not modify.
4. The configuration is **applied with the prod values**.
5. The programme archive goes through the `local` provider configuration
   aliased `archives`. The other two files stay on the default configuration.
6. The folder requires **Terraform 1.15 or newer**, and the `random` provider is
   pinned to **exactly** version **3.9.1**.
7. Two outputs: **`jeton`**, the token value, which must never be printed in
   clear by a `plan` or an `apply`; **`stand`**, an object holding `prefixe`
   (the stand name) and `ecrans` (the number of screens).
8. A single **`depends_on`** remains: the one no reference can replace. Do not
   modify the command of the check.

## How you are graded

The challenge is graded on the final state: plan converted to JSON, state,
outputs and lock file. The grader also replays the plan with its own values,
valid and invalid. The **seven checks weigh the same**. The pass mark is
**70 out of 100**.

No hint is offered: the lessons of the module taught everything.

```bash
dsoxlab check  tf-challenge-decrire-et-parametrer
dsoxlab submit tf-challenge-decrire-et-parametrer
```
