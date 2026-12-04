# Challenge: compute a service's values from its data

## The situation

Each team describes its service in a data file, `service.auto.tfvars.json`,
read by the `service` variable: a name as the team typed it, a network range,
an environment, and sometimes a contact. From there, clean names, subnets, a
size and a contact are needed.

A colleague computed everything by hand for the customer portal, in
`outputs.tf`. It is right for that service only, and wrong for all the others.
Terraform must do that computation.

## The specification

The outputs keep their names and their shape. Their values are computed from
`var.service`, for any service.

1. **`noms`**: `service` is the name stripped of its leading and trailing
   spaces, in lowercase, each space replaced by a hyphen. `application` is
   `<service>-<environment>-app` and `base` is `<service>-<environment>-db`.
2. **`sous_reseaux`**: three subnets cut from the range, each with 8 more
   prefix bits than the range. `web` is number 1, `app` number 2, `base`
   number 3.
3. **`taille`**: in `prod`, 3 instances of 4096 MB. In any other environment,
   1 instance of 1024 MB. `instances` and `memoire_mo` are numbers.
4. **`contact`**: the contact of the service, or `equipe-plateforme` when the
   data file gives none.
5. **`extrait`**: a new output, the `.tfvars` formatted text holding `service`
   (the normalized name) and `environnement`, with the `=` signs aligned.
   That text is computed, not written by hand. Hint: a provider-defined
   function produces it directly.
6. No value of the customer portal is written in the `.tf` files. Do not
   modify `service.auto.tfvars.json`.

The configuration is applied with the data file provided.

## How you are graded

The challenge is graded on the applied outputs, then on the outputs planned
when the grader replays the plan with other services than yours. The **six
checks weigh the same**. The pass mark is **70 out of 100**.

No hint is offered: the lessons of the module taught everything.

```bash
dsoxlab check  tf-challenge-calculer-des-valeurs
dsoxlab submit tf-challenge-calculer-des-valeurs
```
