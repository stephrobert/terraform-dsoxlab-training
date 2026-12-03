# Challenge : installer la version qu'impose le projet, et la vérifier

## Point de départ

`challenge/work` contient :

- `.terraform-version`, qui fixe la version de Terraform du projet. Ne le
  modifiez pas ;
- `telechargements/`, où une archive Terraform à cette version a déjà été
  déposée. Personne ne l'a vérifiée ;
- `projet/main.tf`, une configuration qui utilise le provider
  `hashicorp/random`. Elle est complète, n'y touchez pas.

Il n'y a ni `bin/`, ni cache de providers.

## Objectif

Installer, dans le répertoire de travail, la version exacte qu'impose
`.terraform-version`, par la méthode binaire et avec ses deux vérifications,
puis faire servir un cache de providers au projet.

## Exigences

1. `bin/terraform` est exécutable, et `bin/terraform version -json` annonce la
   version écrite dans `.terraform-version`.
2. `telechargements/` contient la liste des sommes de cette version
   (`terraform_<version>_SHA256SUMS`), sa signature (`.sig`) et la clé de
   HashiCorp (`hashicorp.asc`). La signature se vérifie avec cette clé, et
   c'est bien celle de HashiCorp.
3. L'archive de votre plateforme dans `telechargements/` est celle que la
   liste des sommes annonce.
4. `bin/terraform` est le fichier `terraform` de cette archive.
5. `cache-providers/`, dans le répertoire de travail, contient le provider
   `random` du projet.
6. Le dernier `terraform init` de `projet/` s'est servi de ce cache.

## Ce qui piège

| Contrôle | Ce qu'il prouve | Ce qu'il ne prouve pas |
|---|---|---|
| `sha256sum -c` | l'archive correspond à la liste | que la liste vient de HashiCorp |
| `gpg --verify` | la liste a été signée par la clé importée | que cette clé est celle de HashiCorp |
| l'empreinte de la clé | la clé est celle que HashiCorp publie | rien sur l'archive elle-même |

Il faut les trois. Une archive qui porte le bon nom et répond la bonne version
à `terraform version` peut très bien ne pas être Terraform.

Le cache se voit dans le projet : quand il sert, `init` y pose un lien vers le
cache au lieu d'une copie du provider.

## Validation

```bash
dsoxlab check getting-started-install-and-verify-terraform
```

Les tests interrogent le binaire par `terraform version -json`, vérifient la
signature dans un trousseau gpg jetable, et lisent sur le disque les sommes, le
contenu de l'archive et les liens de `projet/.terraform/`. Aucun n'a besoin du
réseau.

Bloqué ? `dsoxlab hint getting-started-install-and-verify-terraform`.
