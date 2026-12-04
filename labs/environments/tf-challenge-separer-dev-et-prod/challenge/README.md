# Challenge: separate dev and prod

## The situation

The working directory is the team's git repository. It holds:

- `plateforme/`: an applied stack that publishes the services' domain (output
  `domaine`), and also an administration password nobody uses;
- `modules/service/`: the shared service module. It writes
  `sorties/<environment>/service.conf`. Do not touch it;
- `app/`: one configuration for every environment. The workspace picks the
  values. It was applied in three workspaces: `dev`, `prod` and `recette`. The
  domain is written by hand in it;
- `.gitignore`: it ignores the lock file, and lets the states through.

`recette` is an abandoned environment. Dev and prod share the same code and
the same backend: one wrong workspace is enough to touch production.

## The requirements

1. Dev and prod become **two root configurations**, `envs/dev/` and
   `envs/prod/`, that call `modules/service`.
2. Each has **its own state**: `etats/dev.tfstate` and `etats/prod.tfstate`.
   The location comes from an `etat.local.tfbackend` file in each folder,
   passed to `terraform init`. It is not written in the code.
3. Each has **its values** in a `.tfvars` file in its folder: dev has 1
   instance of 512 MB, prod 3 instances of 2048 MB.
4. Each reads the domain **from the platform state**, instead of writing it by
   hand.
5. The platform no longer keeps the administration password: it must no
   longer appear in its state.
6. The `recette` workspace is deleted, and its objects with it.
7. git ignores the states, and keeps the lock file.

The configurations are applied, and a second plan announces nothing.

## How you are graded

The challenge is graded on the states, the backend configurations, a
`plan -destroy` on dev, the disk and `git check-ignore`. The **seven checks
weigh the same**. The threshold is **70 out of 100**.

To start over, `dsoxlab reset tf-challenge-separer-dev-et-prod`.

No hints are offered: the module's lessons taught everything.

```bash
dsoxlab check  tf-challenge-separer-dev-et-prod
dsoxlab submit tf-challenge-separer-dev-et-prod
```
