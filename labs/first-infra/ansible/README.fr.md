# Terraform appelle Ansible pour de vrai

Terraform crée la machine, Ansible la configure. Entre les deux, un seul point
de contact : le state. Le provider `ansible/ansible` y inscrit l'hôte et son
groupe, sans rien créer sur la machine. Côté Ansible, le plugin d'inventaire
`cloud.terraform.terraform_provider` lit ce state et en tire l'inventaire. Le
playbook part ensuite de cet inventaire.

Le cours crée une VM `relais` à l'adresse `192.168.122.236`, la range dans un
groupe `ateliers` et y pose un fichier témoin. Le challenge vous demandera une
autre VM, un autre groupe et un service.

Page associée : [Provisionner avec Ansible depuis Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/ansible/).

## 🔧 Avant de commencer

Ce lab crée une vraie machine virtuelle sur votre poste. Il lui faut :

- libvirt joignable en `qemu:///system`, avec le pool `default` et le réseau
  `default` ;
- l'image cloud Ubuntu 24.04 dans `/var/tmp/dsoxlab-images/` ;
- ansible-core 2.21.7 et la collection `cloud.terraform` 5.0.0.

Vérifiez chaque point :

```bash
virsh -c qemu:///system net-list
ls /var/tmp/dsoxlab-images/
ansible --version
ansible-galaxy collection list cloud.terraform
```

Si l'image manque, téléchargez-la :

```bash
mkdir -p /var/tmp/dsoxlab-images
curl -fsSL -o /var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img
```

Si ansible-core ou la collection manquent, installez-les :

```bash
pipx install ansible-core==2.21.7
ansible-galaxy collection install \
  git+https://github.com/ansible-collections/cloud.terraform.git,25254bfcad8916f88fe7204d122d133f7dc21d19 \
  --no-deps
```

Si pipx répond `already seems to be installed`, il n'a rien changé : relancez
avec `pipx install --force ansible-core==2.21.7`.

La collection s'installe depuis son dépôt Git, au commit exact de sa version
5.0.0 : vous savez ainsi précisément quel code tourne sur votre poste.
`--no-deps` n'y change rien ici, `cloud.terraform` 5.0.0 ne déclare aucune
dépendance.

Ne gardez pas la 4.0.0 de la collection : avec ansible-core 2.21, son plugin
d'inventaire échoue sur `get_bin_path() got an unexpected keyword argument 'required'`.

Lancez ensuite le lab depuis votre poste, s'il ne l'est pas déjà dans l'espace
de formation (TUI) :

```bash
dsoxlab run first-infra-ansible
```

## 📚 1. Préparer un dossier de travail pour le cours

Le cours travaille à part, pour ne pas toucher au challenge. `dsoxlab run` vous
a placé dans `challenge/work`, le répertoire de travail du lab : il contient les
fichiers de départ, où la VM est déjà décrite. Vérifiez que vous y êtes :

```bash
pwd
ls
```

`pwd` doit se terminer par `labs/first-infra/ansible/challenge/work`, et `ls`
lister `main.tf`, `versions.tf`, `variables.tf`, `cloud-init.cfg` et
`network-config.cfg`. Copiez-les, depuis ce dossier, dans un dossier à vous :

```bash
mkdir ~/cours-relais
cp versions.tf variables.tf cloud-init.cfg network-config.cfg main.tf ~/cours-relais/
cd ~/cours-relais
```

Ouvrez `main.tf` : il se termine par une ligne `???`, la place du challenge.
Supprimez cette ligne et le commentaire qui la précède. Créez ensuite
`terraform.tfvars`, qui donne à ce dossier ses propres valeurs :

```text
nom_de_la_vm = "relais"
adresse_ip   = "192.168.122.236"
cle_publique = "cle_relais.pub"
cle_privee   = "cle_relais"
```

Générez enfin la paire de clés SSH du cours. `-t ed25519` choisit le type de
clé, `-f` le nom du fichier, `-N ""` une phrase de passe vide, `-q` le silence :

```bash
ssh-keygen -t ed25519 -f cle_relais -N "" -q
ls
```

```text
cle_relais
cle_relais.pub
cloud-init.cfg
main.tf
network-config.cfg
terraform.tfvars
variables.tf
versions.tf
```

## 📚 2. Les deux providers

Lisez `versions.tf`. Il déclare deux providers : `dmacvicar/libvirt`, qui crée
la VM, et `ansible/ansible`, qui écrit l'inventaire dans le state. Installez-les :

```bash
terraform init
terraform providers
```

```text
Providers required by configuration:
.
├── provider[registry.terraform.io/ansible/ansible] 1.5.2
└── provider[registry.terraform.io/dmacvicar/libvirt] 0.9.9
```

Question : `versions.tf` épingle `version = "0.9.9"`, pas `~> 0.9`. Pourquoi ?

**Réponse :**

`~> 0.9` accepterait n'importe quelle 0.9.x, et une série dont le schéma change
casserait `main.tf` sans prévenir. Une version exacte rend le lab rejouable à
l'identique.

## 📚 3. Créer la VM

Prédisez : combien de ressources `terraform apply` va-t-il créer ?

```bash
terraform apply
```

Répondez `yes` à la question.

**Réponse :**

```text
Plan: 3 to add, 0 to change, 0 to destroy.
libvirt_cloudinit_disk.init: Creation complete after 0s [id=22c1f30a99ac50ed]
libvirt_volume.disque: Creation complete after 0s [id=/srv/vm-labs/images/relais.qcow2]
libvirt_domain.vm: Creation complete after 1s [name=relais]
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
```

Trois : le disque de cloud-init, le disque de la VM, et la VM. Le chemin du
disque dépend de la configuration de votre pool `default`.

L'état `running` ne prouve pas que la machine a démarré. La preuve, c'est une
connexion SSH avec la clé du cours : elle ne réussit que si le système a
démarré et que cloud-init a posé la clé et l'adresse. Comptez une quinzaine de
secondes après l'apply, puis :

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 hostname
```

```text
Warning: Permanently added '192.168.122.236' (ED25519) to the list of known hosts.
relais
```

`-o StrictHostKeyChecking=no` accepte l'empreinte d'une VM qu'on recrée à chaque
essai. Si la connexion est refusée, attendez quelques secondes et relancez.

## 📚 4. Déclarer l'hôte et son groupe dans le state

À la fin de `main.tf`, ajoutez ces deux ressources, en complétant les trous :

```hcl
resource "ansible_group" "ateliers" {
  name = "________"
}

resource "ansible_host" "relais" {
  name   = var.nom_de_la_vm
  groups = [ansible_group.ateliers.____]
  variables = {
    ansible_host                 = var.__________
    ansible_user                 = "operateur"
    ansible_ssh_private_key_file = var.cle_privee
    ansible_ssh_common_args      = "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
  }
}
```

`ansible_host` est l'adresse où Ansible se connecte. Elle vient de la même
variable que celle que cloud-init pose sur la VM : jamais recopiée à la main.

**Réponse :**

`ateliers`, `name` et `adresse_ip`. Appliquez :

```bash
terraform apply
terraform state show ansible_host.relais
```

```text
Plan: 2 to add, 0 to change, 0 to destroy.
Apply complete! Resources: 2 added, 0 changed, 0 destroyed.
```

```text
resource "ansible_host" "relais" {
    groups    = [
        "ateliers",
    ]
    id        = "relais"
    name      = "relais"
    variables = {
        ansible_host                 = "192.168.122.236"
        ansible_ssh_common_args      = "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
        ansible_ssh_private_key_file = "cle_relais"
        ansible_user                 = "operateur"
    }
}
```

Question : ces deux ressources ont-elles changé quelque chose sur la VM ?

**Réponse :**

Non. Elles n'existent que dans le state. C'est tout leur rôle : décrire la
machine pour Ansible.

## 📚 5. Lire l'inventaire depuis le state

Créez `inventory.yml`, d'une seule ligne, qui désigne le plugin :

```text
plugin: cloud.terraform.terraform_provider
```

Prédisez ce que montre le graphe de l'inventaire :

```bash
ansible-inventory -i inventory.yml --graph
```

**Réponse :**

```text
@all:
  |--@ungrouped:
  |--@ateliers:
  |  |--relais
```

Le groupe et l'hôte viennent du state.

À vous : affichez les variables de l'hôte `relais`, avec l'option `--host`.

**Réponse :**

```bash
ansible-inventory -i inventory.yml --host relais
```

```text
{
    "ansible_host": "192.168.122.236",
    "ansible_ssh_common_args": "-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null",
    "ansible_ssh_private_key_file": "cle_relais",
    "ansible_user": "operateur"
}
```

## 📚 6. Le chemin de clé relatif, lancé d'ailleurs

Le plugin lit le state du dossier courant. Pour lancer Ansible depuis un autre
dossier, `inventory.yml` doit désigner le projet Terraform. Ajoutez-lui une
seconde ligne, avec le chemin complet de `~/cours-relais` :

```text
project_path: /home/<vous>/cours-relais
```

Lancez maintenant Ansible depuis un sous-dossier. Le module `ping` vérifie
qu'Ansible se connecte à l'hôte :

```bash
mkdir ailleurs
cd ailleurs
ansible -i ../inventory.yml ateliers -m ansible.builtin.ping
```

Prédisez : la connexion réussit-elle ?

**Réponse :**

```text
no such identity: cle_relais: No such file or directory
operateur@192.168.122.236: Permission denied (publickey).
relais | UNREACHABLE! => {
```

Non. L'inventaire trouve bien `relais`, mais le chemin `cle_relais` est relatif :
SSH le cherche dans le dossier courant, `ailleurs`, où la clé n'est pas.

À vous : corrigez `main.tf` pour que le state porte le chemin absolu de la clé.
La fonction Terraform `abspath()` transforme un chemin relatif en chemin
absolu. Revenez dans `~/cours-relais` pour appliquer.

**Réponse :**

```text
ansible_ssh_private_key_file = abspath(var.cle_privee)
```

```bash
cd ~/cours-relais
terraform apply
cd ailleurs
ansible -i ../inventory.yml ateliers -m ansible.builtin.ping
```

```text
Plan: 0 to add, 1 to change, 0 to destroy.
```

Avant ce résultat, ansible-core 2.21 affiche un avertissement : `[WARNING]: Host 'relais' is using
the discovered Python interpreter at '/usr/bin/python3.12'...`. Ansible a trouvé
Python seul sur la VM et le signale. Il ne gêne rien, et le cours ne le recopie
plus.

```text
relais | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python3.12"
    },
    "changed": false,
    "ping": "pong"
}
```

Le plan ne modifie que l'hôte Ansible, en place : la VM ne bouge pas. Revenez
dans `~/cours-relais` avec `cd ..`.

## 📚 7. Jouer le playbook

Créez `playbook.yml`. Il cible le groupe `ateliers` et pose un fichier témoin
sur la machine :

```yaml
- name: Preparer l'atelier
  hosts: ateliers
  become: true
  tasks:
    - name: Poser le fichier temoin
      ansible.builtin.copy:
        dest: /etc/atelier.txt
        content: "atelier configure par Ansible\n"
        mode: "0644"
```

`become: true` passe en root sur la VM, où `operateur` a le droit `sudo`.
Jouez-le :

```bash
ansible-playbook -i inventory.yml playbook.yml
```

```text
PLAY [Preparer l'atelier] ******************************************************

TASK [Gathering Facts] *********************************************************
ok: [relais]

TASK [Poser le fichier temoin] *************************************************
changed: [relais]

PLAY RECAP *********************************************************************
relais                     : ok=2    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Prédisez : que dira un second passage ?

**Réponse :**

`changed=0` : le fichier existe déjà avec ce contenu, et Ansible ne refait
rien. Un playbook qui ne change plus rien au second passage est idempotent.
Vérifiez sur la VM :

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 cat /etc/atelier.txt
```

```text
atelier configure par Ansible
```

## 📚 8. Un service systemd géré par Ansible

Le challenge demande un service qui tourne et démarre au boot. Le cours en pose
un autre, `atelier-fichiers`, qui sert le dossier `/srv/atelier` sur le port
9000. Trois pièces le composent :

- une **unité** systemd, le fichier `/etc/systemd/system/atelier-fichiers.service`
  qui dit quelle commande lancer ;
- le module `ansible.builtin.systemd_service`, qui démarre le service
  (`state: started`) et l'active au boot (`enabled: true`) ;
- un **handler**, une tâche qui ne tourne que si une autre la prévient par
  `notify`, en fin de play. Ici, il redémarre le service quand l'unité change.

`python3 -m http.server` sert un dossier en HTTP. Il est livré avec Python,
présent sur l'image Ubuntu : aucun paquet à installer.

La page affiche le nom de la machine **tel que l'inventaire le nomme**. Ansible
le donne dans la variable `inventory_hostname` : ici `relais`, le `name` de la
ressource `ansible_host`. À ne pas confondre avec `ansible_host`, qui porte
l'adresse où se connecter.

Créez `service.yml` et complétez les `???` :

```yaml
- name: Servir le dossier de l'atelier
  hosts: ateliers
  become: true
  tasks:
    - name: Creer le dossier servi
      ansible.builtin.file:
        path: /srv/atelier
        state: directory
        mode: "0755"

    - name: Poser la page
      ansible.builtin.copy:
        dest: /srv/atelier/index.html
        content: "atelier servi par systemd sur {{ ??? }}\n"
        mode: "0644"

    - name: Poser l'unite systemd
      ansible.builtin.copy:
        dest: /etc/systemd/system/atelier-fichiers.service
        mode: "0644"
        content: |
          [Unit]
          Description=Fichiers de l'atelier
          After=network-online.target

          [Service]
          ExecStart=/usr/bin/python3 -m http.server 9000 --directory /srv/atelier
          Restart=on-failure

          [Install]
          WantedBy=multi-user.target
      notify: ???

    - name: Activer et demarrer le service
      ansible.builtin.systemd_service:
        name: atelier-fichiers
        enabled: ???
        state: ???
        daemon_reload: true

  handlers:
    - name: Redemarrer le service
      ansible.builtin.systemd_service:
        name: atelier-fichiers
        state: ???
        daemon_reload: true
```

**Réponse :**

`{{ inventory_hostname }}` dans la page, `notify: Redemarrer le service` (le
nom exact du handler), `enabled: true`, `state: started` dans la tâche et
`state: restarted` dans le handler.

Jouez-le deux fois :

```bash
ansible-playbook -i inventory.yml service.yml
ansible-playbook -i inventory.yml service.yml
```

Le premier passage se termine par `RUNNING HANDLER [Redemarrer le service]` et
`changed=5`, le second par `changed=0` : l'unité n'a pas changé, le handler ne
tourne pas. Vérifiez depuis votre poste :

```bash
curl http://192.168.122.236:9000/
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 systemctl is-enabled atelier-fichiers
```

```text
atelier servi par systemd sur relais
enabled
```

Prédisez : qu'afficherait la page avec `{{ ansible_host }}` à la place ?

**Réponse :**

`192.168.122.236`, l'adresse que Terraform a posée dans le state. Le nom vient
de l'inventaire, l'adresse aussi, mais ce ne sont pas les mêmes variables.

À quoi sert `daemon_reload: true` ? Faites l'essai à la main. Connectez-vous à
la VM, changez le port dans l'unité sans recharger systemd, puis redémarrez le
service :

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236
sudo sed -i 's/9000/9001/' /etc/systemd/system/atelier-fichiers.service
sudo systemctl restart atelier-fichiers
sudo ss -ltnp
```

Prédisez : sur quel port écoute `python3` ?

**Réponse :**

Toujours 9000. systemd garde les unités en mémoire, et `restart` relance
l'ancienne version. Il le signale :

```text
Warning: The unit file, source configuration file or drop-ins of atelier-fichiers.service changed on disk. Run 'systemctl daemon-reload' to reload units.
```

`daemon_reload: true` fait ce `systemctl daemon-reload` avant d'agir. Quittez la
VM (`exit`) et rejouez le playbook : `copy` remet l'unité d'origine, et le
handler recharge systemd puis redémarre le service. `curl` répond de nouveau sur
le port 9000.

Dernière preuve, le démarrage au boot. Redémarrez la VM, attendez une vingtaine
de secondes, puis relancez le `curl` :

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 sudo systemctl reboot
curl http://192.168.122.236:9000/
```

La page répond : `enabled: true` a inscrit le service au démarrage.

## 📚 9. Détruire, et l'inventaire avec

Prédisez : combien de ressources la destruction va-t-elle retirer, et que
restera-t-il dans l'inventaire ?

```bash
terraform destroy
```

Répondez `yes`.

**Réponse :**

```text
Plan: 0 to add, 0 to change, 5 to destroy.
Destroy complete! Resources: 5 destroyed.
```

Cinq : les trois ressources de la VM et les deux de l'inventaire. Relisez
l'inventaire, puis la liste des VM :

```bash
ansible-inventory -i inventory.yml --graph
virsh -c qemu:///system list --all --name
```

```text
@all:
  |--@ungrouped:
```

Le groupe et l'hôte ont disparu avec le state, et `relais` n'est plus dans la
liste des VM. L'inventaire ne peut pas mentir sur une machine qui n'existe plus.

## 📚 10. Nettoyer

Retirez le dossier du cours :

```bash
cd
rm -r ~/cours-relais
```

Le challenge n'a pas bougé : vous le retrouvez dans `challenge/work`.

## 🎯 Le challenge

Retournez dans `challenge/work` et suivez l'énoncé (`dsoxlab challenge`).
Quand vous avez fini, lancez `dsoxlab check first-infra-ansible`.

## Dépannage

| Symptôme | Cause | Que faire |
|---|---|---|
| `Volume Creation Failed ... exists already` | un volume de ce nom existe déjà dans le pool | changez `nom_de_la_vm` |
| `ssh: connect to host ... No route to host` | la VM n'a pas fini de démarrer | attendez quelques secondes, puis relancez |
| `get_bin_path() got an unexpected keyword argument 'required'` | collection `cloud.terraform` 4.0.0, trop ancienne pour ansible-core 2.21 | installez la 5.0.0 depuis Git (début du cours) |
| `Could not match supplied host pattern` | le plugin ne trouve aucun state dans le dossier courant | lancez Ansible dans le dossier Terraform, ou posez `project_path` |
| `no such identity` | chemin de clé relatif, Ansible lancé d'ailleurs | `abspath()` sur le chemin de la clé |
| `Run 'systemctl daemon-reload' to reload units` | l'unité a changé sur le disque, systemd garde l'ancienne | `daemon_reload: true` dans `systemd_service` |
| `changed=1` à chaque passage | la tâche ne décrit pas un état stable | un module qui compare l'état, comme `copy` |
