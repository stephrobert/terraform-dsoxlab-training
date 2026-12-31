# Challenge : faire jouer un playbook sur la VM que Terraform crée

**Sous-objectif d'examen visé : 1e (lire le state pour savoir ce qui est réellement géré), avec appui sur 2e (consommer des valeurs de configuration).**

## Le point de départ

`challenge/work` contient une machine virtuelle déjà décrite, mais qu'Ansible ne connaît pas encore.

Fichiers complets, à ne pas modifier : `versions.tf`, `variables.tf`, `cloud-init.cfg` et `network-config.cfg`.

Dans `main.tf`, le disque, le cloud-init et la VM sont fournis. La fin du fichier porte un `???` : c'est là que vous déclarez l'inventaire. `inventory.yml` et `playbook.yml` n'existent pas, à vous de les écrire.

La paire de clés SSH du lab n'existe pas non plus. Générez-la dans `challenge/work`, sous le nom `cle_lab` (le fichier public s'appellera `cle_lab.pub`).

## L'objectif

Faire créer par Terraform une VM, la rendre connue d'Ansible par le state, puis jouer sur elle un playbook qui y publie une page web.

## Les exigences

1. Une VM nommée `vitrine` tourne, créée par `terraform apply`, et répond en SSH avec la clé du lab.
2. Le state contient un groupe d'inventaire `pages` et un hôte `vitrine` qui appartient à ce groupe.
3. L'hôte déclare l'adresse de la VM (celle que cloud-init lui pose, jamais recopiée), l'utilisateur `operateur`, le chemin **absolu** de la clé privée et les options SSH qui évitent la vérification de l'empreinte.
4. Le plugin d'inventaire `cloud.terraform.terraform_provider`, configuré dans `inventory.yml`, liste la VM dans le groupe `pages`.
5. Un playbook `playbook.yml`, qui cible le groupe `pages`, se joue sans échec sur la VM.
6. Après le playbook, un service systemd nommé `vitrine-page` tourne sur la VM et démarre au boot.
7. Ce service sert, sur le port 8080, une page qui contient le nom de l'hôte tel que l'inventaire le nomme.
8. Un second passage du playbook ne change rien.
9. Après `terraform destroy`, le state est vide, libvirt ne connaît plus la VM et l'inventaire ne liste plus l'hôte.

## Le cœur du sujet

Terraform et Ansible ne se parlent que par le state. Ce qui compte, c'est ce que chaque outil sait de l'autre.

| | Terraform | Ansible |
| --- | --- | --- |
| Il connaît | la VM, son adresse, son disque | les hôtes de l'inventaire et leurs variables |
| Il ignore | ce que fait le playbook | comment la VM a été créée |
| Le lien | `ansible_host` dans le state | le plugin qui lit ce state |

Deux pièges décident du résultat. Une adresse recopiée à la main dans l'hôte est juste aujourd'hui et fausse le jour où la variable change. Un chemin de clé relatif fonctionne depuis le répertoire de Terraform et échoue dès qu'Ansible est lancé d'ailleurs.

## La validation

```bash
dsoxlab check first-infra-ansible
```

Le test crée la VM, attend qu'elle réponde, puis lit l'état structuré (`terraform show -json`), l'inventaire (`ansible-inventory --list`) et la VM elle-même (service, page). Il rejoue le playbook pour vérifier qu'il ne change plus rien, puis détruit la VM. Comptez environ une minute.

Prérequis : libvirt joignable en `qemu:///system`, le pool et le réseau `default`, l'image cloud `/var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img`, ansible-core 2.21.7 et la collection `cloud.terraform` 5.0.0. Le cours du lab donne les commandes.
