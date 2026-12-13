# Mise à jour en place ou remplacement : le lire dans le plan

Changer une valeur dans le code n'a pas toujours le même effet sur une VM.
Terraform peut la modifier, ou détruire une ressource pour la refaire. Le plan
le dit avant l'apply. Ce cours vous apprend à le lire en JSON, à vérifier
après coup ce qui s'est vraiment passé, et à déposer un fichier dans la VM
avec cloud-init.

Le cours crée une VM `carnet`, qui reçoit au démarrage un petit script
`bonjour`. Le challenge vous demandera une autre VM, sans cloud-init, et d'autres
modifications.

Page associée : [Créer une VM avec libvirt](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/vm-libvirt/).

## 🔧 Avant de commencer

Ce lab crée une vraie machine virtuelle sur votre poste. Il lui faut :

- libvirt joignable en `qemu:///system`, avec le pool `default` et le réseau
  `default` (`192.168.122.0/24`) ;
- l'image cloud Ubuntu 24.04 dans `/var/tmp/dsoxlab-images/` ;
- Terraform 1.17 et `jq`, qui lit du JSON en ligne de commande.

Vérifiez chaque point :

```bash
virsh -c qemu:///system net-list
ls /var/tmp/dsoxlab-images/
terraform version
jq --version
```

Si l'image manque, téléchargez-la :

```bash
mkdir -p /var/tmp/dsoxlab-images
curl -fsSL -o /var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img
```

Lancez ensuite le lab depuis votre poste, s'il ne l'est pas déjà dans l'espace
de formation (TUI) :

```bash
dsoxlab run first-infra-vm-libvirt
```

Vous êtes dans `challenge/work`, le répertoire du challenge. N'y touchez pas
pendant le cours.

## 📚 Exercice 1 : écrire la VM et son cloud-init

Le cours travaille dans un répertoire à part :

```bash
mkdir ~/essai-carnet
cd ~/essai-carnet
ssh-keygen -t ed25519 -f cle_carnet -N "" -q
```

`ssh-keygen` crée la paire de clés du cours : `cle_carnet`, la clé privée, et
`cle_carnet.pub`, que cloud-init posera dans la VM.

Créez `versions.tf`. Il déclare le provider libvirt et l'adresse de libvirt :

```hcl
terraform {
  required_version = ">= 1.11.0"

  required_providers {
    libvirt = {
      source  = "dmacvicar/libvirt"
      version = "~> 0.9.0"
    }
  }
}

provider "libvirt" {
  uri = "qemu:///system"
}
```

Créez `network-config.yaml`. cloud-init y lit l'adresse fixe de la VM,
`192.168.122.237`, sa passerelle et son serveur DNS :

```yaml
version: 2
ethernets:
  enp1s0:
    addresses:
      - 192.168.122.237/24
    routes:
      - to: default
        via: 192.168.122.1
    nameservers:
      addresses:
        - 192.168.122.1
```

Le cours va recréer la VM plusieurs fois. Avec une adresse fixe, vous la
joignez toujours au même endroit. En DHCP, chaque disque neuf reçoit une
nouvelle adresse.

Créez `cloud-init.yaml`. La première partie crée le compte `operateur` avec votre
clé. La seconde, `write_files`, dépose un script dans la VM. Complétez les
trous : le script doit appartenir à `root` (utilisateur et groupe), et tout le
monde doit pouvoir le lire et le lancer, seul `root` peut le modifier.

```yaml
#cloud-config
users:
  - name: operateur
    sudo: ALL=(ALL) NOPASSWD:ALL
    groups: sudo
    shell: /bin/bash
    ssh_authorized_keys:
      - ${cle}
write_files:
  - path: /usr/local/bin/bonjour
    content: |
      #!/bin/sh
      echo "Bonjour depuis carnet"
    owner: ____:____
    permissions: '____'
```

**Réponse :**

`owner: root:root` et `permissions: '0755'`. Gardez les guillemets autour du
mode : l'exercice 8 montre pourquoi. `${cle}` n'est pas du YAML : Terraform le
remplacera par le contenu de la clé publique.

Créez enfin `main.tf`. Il décrit trois ressources : le disque de la VM, l'image
ISO qui porte la configuration cloud-init, et la VM elle-même. Complétez les
quatre trous :

```hcl
resource "libvirt_volume" "disque" {
  name          = "carnet.qcow2"
  pool          = "default"
  capacity      = 4
  capacity_unit = "GiB"

  target = {
    format = { type = "qcow2" }
  }

  backing_store = {
    path   = "/var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img"
    format = { type = "qcow2" }
  }
}

resource "libvirt_cloudinit_disk" "init" {
  name = "carnet-init.iso"

  user_data = templatefile("_______________", {
    cle = trimspace(file("cle_carnet.pub"))
  })
  network_config = file("___________________")
  meta_data = yamlencode({
    instance-id    = "carnet"
    local-hostname = "carnet"
  })
}

resource "libvirt_domain" "vm" {
  name        = "carnet"
  type        = "kvm"
  memory      = 1024
  memory_unit = "MiB"
  vcpu        = 1
  running     = true

  os = {
    type         = "hvm"
    type_arch    = "x86_64"
    type_machine = "q35"
  }

  devices = {
    disks = [
      {
        driver = { name = "qemu", type = "qcow2" }
        source = { file = { file = libvirt_volume.disque.____ } }
        target = { dev = "vda", bus = "virtio" }
      },
      {
        device    = "cdrom"
        driver    = { name = "qemu", type = "raw" }
        source    = { file = { file = libvirt_cloudinit_disk.init.____ } }
        target    = { dev = "sda", bus = "sata" }
        read_only = true
      },
    ]
    interfaces = [{
      model  = { type = "virtio" }
      source = { network = { network = "default" } }
    }]
  }
}

output "uuid" {
  value = libvirt_domain.vm.uuid
}
```

**Réponse :**

`cloud-init.yaml`, `network-config.yaml`, puis `path` deux fois.
`templatefile()` lit le fichier et remplace `${cle}`, `file()` le lit tel quel.
Les deux disques sont branchés par le chemin de leur fichier.

`backing_store` fait du disque une copie de l'image cloud qui ne stocke que les
différences : l'image n'est jamais modifiée, et recréer un disque prend une
seconde.

## 📚 Exercice 2 : créer la VM

Initialisez le répertoire :

```bash
terraform init
```

Prédisez : combien de ressources `terraform apply` va-t-il créer ?

```bash
terraform apply
```

Répondez `yes` à la question.

**Réponse :**

```text
Plan: 3 to add, 0 to change, 0 to destroy.
libvirt_cloudinit_disk.init: Creation complete after 0s [id=cd929e4fafb18b9c]
libvirt_volume.disque: Creation complete after 0s [id=/srv/vm-labs/images/carnet.qcow2]
libvirt_domain.vm: Creation complete after 1s [name=carnet]
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
```

Trois : l'ISO cloud-init, le disque et la VM. L'`id` de l'ISO, le chemin du
disque et la valeur de `uuid` diffèrent chez vous.

## 📚 Exercice 3 : prouver que la VM a démarré

Regardez l'état de la VM, deux fois, à une vingtaine de secondes d'écart :

```bash
virsh -c qemu:///system dominfo carnet
```

```text
State:          running
CPU time:       0,5s
```

```text
State:          running
CPU time:       10,2s
```

Seules ces deux lignes nous intéressent ici. `running` dit qu'un processus
existe pour la VM, pas qu'un système a démarré : une VM dont le disque n'est pas
amorçable est `running` elle aussi. Ce qui les distingue, c'est le temps CPU.
Une VM qui démarre en consomme plusieurs secondes. Une VM qui cherche un disque
en vain reste autour de 0,3 s.

La vraie preuve est une connexion. Créez `ssh.cfg`, qui regroupe les réglages
de connexion à la VM :

```text
Host carnet
  HostName 192.168.122.237
  User operateur
  IdentityFile cle_carnet
  StrictHostKeyChecking no
  UserKnownHostsFile /dev/null
  LogLevel ERROR
```

Les trois dernières lignes évitent de mémoriser l'empreinte d'une VM que le
cours va recréer. `-F` dit à `ssh` d'utiliser ce fichier :

```bash
ssh -F ssh.cfg carnet hostname
ssh -F ssh.cfg carnet bonjour
```

```text
carnet
Bonjour depuis carnet
```

Si la connexion est refusée, la VM démarre encore : attendez quelques secondes
et relancez.

À vous : vérifiez le mode, le propriétaire et le groupe du script avec `stat`.
Le format `%a %U %G` les affiche dans cet ordre.

**Réponse :**

```bash
ssh -F ssh.cfg carnet "stat -c '%a %U %G' /usr/local/bin/bonjour"
```

```text
755 root root
```

## 📚 Exercice 4 : un plan sans changement

Juste après un apply, le code et la VM disent la même chose. L'option
`-detailed-exitcode` traduit le résultat du plan en code de retour, que
`echo $?` affiche :

```bash
terraform plan -detailed-exitcode
echo $?
```

```text
No changes. Your infrastructure matches the configuration.
0
```

`0` : rien à faire. `2` voudrait dire qu'un changement attend, `1` que le plan a
échoué. Un script peut tester ce code sans lire la sortie.

## 📚 Exercice 5 : lire le plan en JSON

Dans `cloud-init.yaml`, changez le message : `Bonjour depuis carnet, v2`.
Enregistrez le plan dans un fichier avec `-out`, puis convertissez-le en JSON :

```bash
terraform plan -detailed-exitcode -out=tfplan
echo $?
terraform show -json tfplan > plan.json
```

Le code vaut `2` : un changement attend. Le JSON liste chaque ressource dans
`resource_changes`. Affichez leurs adresses, puis l'action prévue pour chacune :

```bash
jq '.resource_changes[].address' plan.json
jq '.resource_changes[].change.actions' plan.json
```

Prédisez les trois actions avant de lire la réponse.

**Réponse :**

```text
"libvirt_cloudinit_disk.init"
"libvirt_domain.vm"
"libvirt_volume.disque"
```

```text
[
  "delete",
  "create"
]
[
  "update"
]
[
  "no-op"
]
```

Les deux listes vont dans le même ordre. L'ISO est **remplacée** : détruite puis
recréée. La VM est **modifiée en place**, parce que le chemin de la nouvelle ISO
change. Le disque n'est **pas touché**.

À vous : quand une ressource est remplacée, le champ `replace_paths` désigne
l'attribut qui l'a forcé. Affichez-le pour les trois ressources.

**Réponse :**

```bash
jq '.resource_changes[].change.replace_paths' plan.json
```

```text
[
  [
    "user_data"
  ]
]
null
null
```

C'est `user_data` qui force le remplacement de l'ISO. Les deux autres ressources
ne sont pas remplacées, donc leur champ vaut `null`.

## 📚 Exercice 6 : vérifier ce que la mise à jour a fait

Avant d'appliquer, relevez le numéro et l'UUID de la VM :

```bash
virsh -c qemu:///system domid carnet
virsh -c qemu:///system domuuid carnet
```

Appliquez le plan enregistré. Un plan enregistré s'applique sans question :

```bash
terraform apply tfplan
```

```text
Apply complete! Resources: 1 added, 1 changed, 1 destroyed.
```

Relancez les deux commandes `virsh`. Prédisez : qu'est-ce qui a changé ?

**Réponse :**

Le numéro a changé, l'UUID non. Le numéro (`domid`) est donné à chaque
démarrage : la mise à jour a redémarré la VM. L'UUID est l'identité de la VM, et
une mise à jour en place la conserve. C'est l'UUID qu'il faut comparer pour
savoir si une machine a été remplacée.

Attendez une trentaine de secondes que la VM redémarre. Prédisez : quel message
affiche `bonjour` maintenant ?

```bash
ssh -F ssh.cfg carnet bonjour
```

**Réponse :**

```text
Bonjour depuis carnet
```

L'ancien message. La nouvelle ISO est bien branchée, mais cloud-init ne rejoue
pas `write_files` sur une machine où il l'a déjà joué. Son journal le dit :

```bash
ssh -F ssh.cfg carnet "sudo grep -o 'config-write_files already ran.*' /var/log/cloud-init.log"
```

```text
config-write_files already ran (freq=once-per-instance)
```

`-o` n'affiche que la partie de la ligne qui correspond au motif.
`once-per-instance` : une fois par machine. Le plan disait vrai, la VM a bien été
modifiée, mais cela ne suffit pas à appliquer la nouvelle configuration.

## 📚 Exercice 7 : repartir d'une VM neuve

cloud-init garde la trace de ce qu'il a fait **sur le disque**. Pour qu'il
rejoue tout, il faut un disque neuf. L'option `-replace` demande à Terraform de
remplacer une ressource même si son code n'a pas changé. Essayez d'abord sur le
disque seul, et relevez le numéro de la VM avant et après :

```bash
virsh -c qemu:///system domid carnet
terraform apply -replace=libvirt_volume.disque
```

Lisez le plan avant de répondre `yes`.

```text
  # libvirt_domain.vm will be updated in-place
  # libvirt_volume.disque will be replaced, as requested
Plan: 1 to add, 1 to change, 1 to destroy.
```

Le disque est remplacé « à la demande » (`as requested`), et la VM doit être
modifiée. Prédisez : la VM va-t-elle redémarrer sur le disque neuf ?

**Réponse :**

```text
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

Non. Regardez le résumé : `0 changed`, alors que le plan annonçait une
modification. Le disque neuf porte le même nom que l'ancien, donc le même
chemin : au moment de l'appliquer, le provider ne trouve rien à changer dans la
VM. `virsh domid carnet` rend le même numéro qu'avant, et `bonjour` affiche
toujours l'ancien message. La VM tourne encore sur l'ancien disque, effacé mais
toujours ouvert.

Le plan est une prévision, le résumé de l'apply dit ce qui a été fait. Pour
repartir vraiment de zéro, remplacez le disque **et** la VM :

```bash
terraform apply -replace=libvirt_volume.disque -replace=libvirt_domain.vm
```

```text
  # libvirt_domain.vm will be replaced, as requested
  # libvirt_volume.disque will be replaced, as requested
Plan: 2 to add, 0 to change, 2 to destroy.
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

Attendez une trentaine de secondes, puis :

```bash
ssh -F ssh.cfg carnet bonjour
terraform output uuid
```

```text
Bonjour depuis carnet, v2
```

Le nouveau message est là, et l'UUID a changé : c'est une autre machine. Tout ce
qui était sur l'ancienne est perdu.

## 📚 Exercice 8 : un mode écrit sans guillemets

Dans `cloud-init.yaml`, écrivez le mode sans zéro et sans guillemets :

```yaml
    permissions: 755
```

Repartez d'une VM neuve pour que cloud-init l'applique, puis lancez le script :

```bash
terraform apply -replace=libvirt_volume.disque -replace=libvirt_domain.vm
ssh -F ssh.cfg carnet bonjour
```

Le plan remplace cette fois les trois ressources : l'ISO change aussi. Prédisez :
le script se lance-t-il ?

**Réponse :**

```text
/bin/sh: 0: cannot open /usr/local/bin/bonjour: Permission denied
```

Non. Regardez le mode reçu :

```bash
ssh -F ssh.cfg carnet "stat -c '%a %A' /usr/local/bin/bonjour"
```

```text
1363 --wxrw--wt
```

Sans zéro devant, YAML lit `755` comme un nombre décimal. cloud-init le prend
comme un mode, et 755 en décimal vaut 1363 en octal : plus personne n'a le droit
de lire le script. Un mode écrit `0755`, avec le zéro, est lu en octal et arrive
juste. Les guillemets lèvent toute ambiguïté.

À vous : corrigez le mode, repartez d'une VM neuve, et vérifiez que `stat`
affiche de nouveau `755`.

**Réponse :**

```yaml
    permissions: '0755'
```

```bash
terraform apply -replace=libvirt_volume.disque -replace=libvirt_domain.vm
ssh -F ssh.cfg carnet "stat -c '%a %A' /usr/local/bin/bonjour"
```

```text
755 -rwxr-xr-x
```

## 🧹 Nettoyage

Détruisez la VM du cours. Prédisez le nombre de ressources détruites :

```bash
terraform destroy
```

Répondez `yes`.

**Réponse :**

```text
Destroy complete! Resources: 3 destroyed.
```

Supprimez ensuite le répertoire d'essai. La dernière commande compte les
répertoires d'essai qui restent :

```bash
cd ~
rm -rf ~/essai-carnet
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Quittez la session du lab et remettez le lab à zéro. `dsoxlab reset` recopie
les fichiers de départ du challenge dans `challenge/work`. Il vous demande de
confirmer : répondez `y`.

```bash
exit
dsoxlab reset first-infra-vm-libvirt
dsoxlab check first-infra-vm-libvirt
```

```text
╭─ Résultat : first-infra-vm-libvirt ─╮
│  0 / 100 pts                        │
│  ░░░░░░░░░░░░░░░░░░░░  0/7 tests    │
╰─────────────────────────────────────╯
```

0 sur 7 : c'est le résultat attendu. Le challenge vous attend, intact.

## 🎯 Le challenge

À vous, seul cette fois : décrire une autre VM, puis prédire par le plan
quelles modifications la gardent et lesquelles la remplacent.

```bash
dsoxlab run first-infra-vm-libvirt
dsoxlab challenge first-infra-vm-libvirt
```

## Dépannage

| Symptôme | Cause | Que faire |
|---|---|---|
| `Volume Creation Failed ... exists already` | un volume de ce nom existe déjà dans le pool | changez le nom du disque, ou retirez l'ancien volume |
| `No route to host` juste après un apply | la VM démarre encore | attendez quelques secondes, puis relancez |
| `No route to host` qui dure, VM en DHCP | une mise à jour du domaine a changé l'adresse MAC, et Ubuntu lie son réseau à la MAC du premier démarrage | une adresse fixe dans `network_config`, comme dans ce cours |
| `bonjour` garde l'ancien message | cloud-init ne rejoue pas `write_files` | `-replace` sur le disque **et** la VM |
| `0 changed` alors que le plan annonçait `1 to change` | le disque remplacé garde le même chemin | `-replace` sur le disque **et** la VM |
| `Permission denied` sur le script | mode écrit sans zéro ni guillemets | `permissions: '0755'` |
