# Challenge: take over a first Terraform configuration

## The situation

A colleague started the configuration of the workshop machine, then went on
leave. Her `main.tf` file must draw a project name and a port at random, then
write a project sheet to `sortie/fiche.txt`. That sheet repeats the team list,
kept by hand in `equipe.txt`.

Nothing has been run yet. And as it stands, the configuration does not pass:
it is badly formatted, one reference is broken, and one of the two providers
is declared nowhere.

## The specification

1. The code is in Terraform **canonical format**, subfolders included.
2. The configuration is **valid**. Fix the broken reference without renaming
   any object or changing its arguments.
3. **Each provider** in use declares its source and a version constraint, and
   the lock file locks a version that meets it.
4. The configuration is **split into themed files**, at least three: for
   example versions, data read, resources and outputs. The split changes no
   object: same resources, same names, same arguments, same `nom_projet`
   output.
5. The configuration is **applied**: the name, the port and the sheet exist,
   and the sheet holds the team list.
6. `equipe.txt` belongs to the team. Terraform **reads** it without taking
   over its management: it must neither rewrite it nor be able to delete it,
   and its content stays the original one.
7. A **second plan announces nothing**.

## How you are graded

The challenge is graded on the final state, never on the commands typed:
Terraform return codes, plan converted to JSON, state and lock file. The
**seven checks weigh the same**. The pass mark is **70 out of 100**.

No hint is offered: the lessons of the module taught everything.

```bash
dsoxlab check  tf-challenge-premier-cycle-terraform
dsoxlab submit tf-challenge-premier-cycle-terraform
```
