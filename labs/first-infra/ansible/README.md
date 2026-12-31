# Terraform calls Ansible for real

Terraform creates the machine, Ansible configures it. Between the two, a single
point of contact: the state. The `ansible/ansible` provider writes the host and
its group there, without creating anything on the machine. On the Ansible side,
the `cloud.terraform.terraform_provider` inventory plugin reads that state and
builds the inventory from it. The playbook then starts from that inventory.

The course creates a VM `relais` at `192.168.122.236`, puts it in an `ateliers`
group and drops a witness file on it. The challenge will ask you for another
VM, another group and a service.

Related page: [Provision with Ansible from Terraform](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/ansible/).

## 🔧 Before you start

This lab creates a real virtual machine on your computer. It needs:

- libvirt reachable at `qemu:///system`, with the `default` pool and the
  `default` network;
- the Ubuntu 24.04 cloud image in `/var/tmp/dsoxlab-images/`;
- ansible-core 2.21.7 and the `cloud.terraform` 5.0.0 collection.

Check each point:

```bash
virsh -c qemu:///system net-list
ls /var/tmp/dsoxlab-images/
ansible --version
ansible-galaxy collection list cloud.terraform
```

If the image is missing, download it:

```bash
mkdir -p /var/tmp/dsoxlab-images
curl -fsSL -o /var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img
```

If ansible-core or the collection are missing, install them:

```bash
pipx install ansible-core==2.21.7
ansible-galaxy collection install \
  git+https://github.com/ansible-collections/cloud.terraform.git,25254bfcad8916f88fe7204d122d133f7dc21d19 \
  --no-deps
```

If pipx answers `already seems to be installed`, it changed nothing: run
`pipx install --force ansible-core==2.21.7` again.

The collection is installed from its Git repository, at the exact commit of its
5.0.0 release: you know precisely which code runs on your computer.
`--no-deps` changes nothing here, `cloud.terraform` 5.0.0 declares no
dependency.

Do not keep the 4.0.0 collection: with ansible-core 2.21, its inventory plugin
fails on `get_bin_path() got an unexpected keyword argument 'required'`.

Then start the lab from your computer, if it is not already started in the
learning workspace (TUI):

```bash
dsoxlab run first-infra-ansible
```

## 📚 1. Prepare a working directory for the course

The course works apart, so as not to touch the challenge. `dsoxlab run` put you
in `challenge/work`, the lab's working directory: it holds the starting files,
where the VM is already described. Check that you are there:

```bash
pwd
ls
```

`pwd` must end with `labs/first-infra/ansible/challenge/work`, and `ls` must
list `main.tf`, `versions.tf`, `variables.tf`, `cloud-init.cfg` and
`network-config.cfg`. Copy them, from this directory, into a directory of your
own:

```bash
mkdir ~/cours-relais
cp versions.tf variables.tf cloud-init.cfg network-config.cfg main.tf ~/cours-relais/
cd ~/cours-relais
```

Open `main.tf`: it ends with a `???` line, the place of the challenge. Delete
that line and the comment before it. Then create `terraform.tfvars`, which
gives this directory its own values:

```text
nom_de_la_vm = "relais"
adresse_ip   = "192.168.122.236"
cle_publique = "cle_relais.pub"
cle_privee   = "cle_relais"
```

Finally generate the course SSH key pair. `-t ed25519` picks the key type, `-f`
the file name, `-N ""` an empty passphrase, `-q` silence:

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

## 📚 2. The two providers

Read `versions.tf`. It declares two providers: `dmacvicar/libvirt`, which
creates the VM, and `ansible/ansible`, which writes the inventory into the
state. Install them:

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

Question: `versions.tf` pins `version = "0.9.9"`, not `~> 0.9`. Why?

**Answer:**

`~> 0.9` would accept any 0.9.x, and a series whose schema changes would break
`main.tf` without warning. An exact version makes the lab replayable as is.

## 📚 3. Create the VM

Predict: how many resources will `terraform apply` create?

```bash
terraform apply
```

Answer `yes` to the question.

**Answer:**

```text
Plan: 3 to add, 0 to change, 0 to destroy.
libvirt_cloudinit_disk.init: Creation complete after 0s [id=22c1f30a99ac50ed]
libvirt_volume.disque: Creation complete after 0s [id=/srv/vm-labs/images/relais.qcow2]
libvirt_domain.vm: Creation complete after 1s [name=relais]
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
```

Three: the cloud-init disk, the VM disk, and the VM. The disk path depends on
how your `default` pool is configured.

The `running` state does not prove that the machine has booted. The proof is
an SSH connection with the course key: it only succeeds if the system has
booted and cloud-init has set the key and the address. Allow about fifteen
seconds after the apply, then:

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 hostname
```

```text
Warning: Permanently added '192.168.122.236' (ED25519) to the list of known hosts.
relais
```

`-o StrictHostKeyChecking=no` accepts the fingerprint of a VM you recreate at
every try. If the connection is refused, wait a few seconds and run it again.

## 📚 4. Declare the host and its group in the state

At the end of `main.tf`, add these two resources, filling the blanks:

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

`ansible_host` is the address Ansible connects to. It comes from the same
variable as the one cloud-init sets on the VM: never copied by hand.

**Answer:**

`ateliers`, `name` and `adresse_ip`. Apply:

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

Question: did these two resources change anything on the VM?

**Answer:**

No. They only exist in the state. That is their whole role: describing the
machine for Ansible.

## 📚 5. Read the inventory from the state

Create `inventory.yml`, a single line that names the plugin:

```text
plugin: cloud.terraform.terraform_provider
```

Predict what the inventory graph shows:

```bash
ansible-inventory -i inventory.yml --graph
```

**Answer:**

```text
@all:
  |--@ungrouped:
  |--@ateliers:
  |  |--relais
```

The group and the host come from the state.

Your turn: print the variables of the `relais` host, with the `--host` option.

**Answer:**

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

## 📚 6. The relative key path, run from elsewhere

The plugin reads the state of the current directory. To run Ansible from
another directory, `inventory.yml` must name the Terraform project. Add a
second line to it, with the full path of `~/cours-relais`:

```text
project_path: /home/<you>/cours-relais
```

Now run Ansible from a subdirectory. The `ping` module checks that Ansible
connects to the host:

```bash
mkdir ailleurs
cd ailleurs
ansible -i ../inventory.yml ateliers -m ansible.builtin.ping
```

Predict: does the connection succeed?

**Answer:**

```text
no such identity: cle_relais: No such file or directory
operateur@192.168.122.236: Permission denied (publickey).
relais | UNREACHABLE! => {
```

No. The inventory does find `relais`, but the path `cle_relais` is relative:
SSH looks for it in the current directory, `ailleurs`, where the key is not.

Your turn: fix `main.tf` so that the state carries the absolute path of the
key. The Terraform function `abspath()` turns a relative path into an absolute
one. Go back to `~/cours-relais` to apply.

**Answer:**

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

Before this result, ansible-core 2.21 prints a warning: `[WARNING]: Host 'relais' is using
the discovered Python interpreter at '/usr/bin/python3.12'...`. Ansible found
Python on its own on the VM and says so. It does no harm, and the course does
not copy it again.

```text
relais | SUCCESS => {
    "ansible_facts": {
        "discovered_interpreter_python": "/usr/bin/python3.12"
    },
    "changed": false,
    "ping": "pong"
}
```

The plan only changes the Ansible host, in place: the VM does not move. Go back
to `~/cours-relais` with `cd ..`.

## 📚 7. Run the playbook

Create `playbook.yml`. It targets the `ateliers` group and drops a witness
file on the machine:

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

`become: true` switches to root on the VM, where `operateur` has `sudo`
rights. Run it:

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

Predict: what will a second run say?

**Answer:**

`changed=0`: the file already exists with this content, and Ansible does
nothing again. A playbook that no longer changes anything on the second run is
idempotent. Check on the VM:

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 cat /etc/atelier.txt
```

```text
atelier configure par Ansible
```

## 📚 8. A systemd service managed by Ansible

The challenge asks for a service that runs and starts at boot. The course sets
up another one, `atelier-fichiers`, which serves the `/srv/atelier` directory
on port 9000. Three pieces make it up:

- a systemd **unit**, the file `/etc/systemd/system/atelier-fichiers.service`
  that says which command to run;
- the `ansible.builtin.systemd_service` module, which starts the service
  (`state: started`) and enables it at boot (`enabled: true`);
- a **handler**, a task that runs only when another one warns it with
  `notify`, at the end of the play. Here, it restarts the service when the unit
  changes.

`python3 -m http.server` serves a directory over HTTP. It ships with Python,
present on the Ubuntu image: no package to install.

The page shows the machine's name **as the inventory names it**. Ansible gives
it in the `inventory_hostname` variable: here `relais`, the `name` of the
`ansible_host` resource. Do not mix it up with `ansible_host`, which holds the
address to connect to.

Create `service.yml` and fill in the `???`:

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

**Answer:**

`{{ inventory_hostname }}` in the page, `notify: Redemarrer le service` (the
exact name of the handler), `enabled: true`, `state: started` in the task and
`state: restarted` in the handler.

Run it twice:

```bash
ansible-playbook -i inventory.yml service.yml
ansible-playbook -i inventory.yml service.yml
```

The first run ends with `RUNNING HANDLER [Redemarrer le service]` and
`changed=5`, the second with `changed=0`: the unit did not change, the handler
does not run. Check from your computer:

```bash
curl http://192.168.122.236:9000/
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 systemctl is-enabled atelier-fichiers
```

```text
atelier servi par systemd sur relais
enabled
```

Predict: what would the page show with `{{ ansible_host }}` instead?

**Answer:**

`192.168.122.236`, the address Terraform put in the state. The name comes from
the inventory, and so does the address, but they are not the same variables.

What is `daemon_reload: true` for? Try it by hand. Log in to the VM, change the
port in the unit without reloading systemd, then restart the service:

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236
sudo sed -i 's/9000/9001/' /etc/systemd/system/atelier-fichiers.service
sudo systemctl restart atelier-fichiers
sudo ss -ltnp
```

Predict: which port does `python3` listen on?

**Answer:**

Still 9000. systemd keeps units in memory, and `restart` starts the old version
again. It says so:

```text
Warning: The unit file, source configuration file or drop-ins of atelier-fichiers.service changed on disk. Run 'systemctl daemon-reload' to reload units.
```

`daemon_reload: true` runs that `systemctl daemon-reload` before acting. Leave
the VM (`exit`) and run the playbook again: `copy` puts the original unit back,
and the handler reloads systemd then restarts the service. `curl` answers on
port 9000 again.

Last proof, starting at boot. Reboot the VM, wait about twenty seconds, then run
the `curl` again:

```bash
ssh -i cle_relais -o StrictHostKeyChecking=no operateur@192.168.122.236 sudo systemctl reboot
curl http://192.168.122.236:9000/
```

The page answers: `enabled: true` registered the service at boot.

## 📚 9. Destroy, and the inventory with it

Predict: how many resources will the destruction remove, and what will remain
in the inventory?

```bash
terraform destroy
```

Answer `yes`.

**Answer:**

```text
Plan: 0 to add, 0 to change, 5 to destroy.
Destroy complete! Resources: 5 destroyed.
```

Five: the three resources of the VM and the two of the inventory. Read the
inventory again, then the list of VMs:

```bash
ansible-inventory -i inventory.yml --graph
virsh -c qemu:///system list --all --name
```

```text
@all:
  |--@ungrouped:
```

The group and the host are gone with the state, and `relais` is no longer in
the list of VMs. The inventory cannot lie about a machine that no longer
exists.

## 📚 10. Clean up

Remove the course directory:

```bash
cd
rm -r ~/cours-relais
```

The challenge has not moved: you find it in `challenge/work`.

## 🎯 The challenge

Go back to `challenge/work` and follow the statement (`dsoxlab challenge`).
When you are done, run `dsoxlab check first-infra-ansible`.

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Volume Creation Failed ... exists already` | a volume with this name already exists in the pool | change `nom_de_la_vm` |
| `ssh: connect to host ... No route to host` | the VM has not finished booting | wait a few seconds, then run it again |
| `get_bin_path() got an unexpected keyword argument 'required'` | `cloud.terraform` 4.0.0 collection, too old for ansible-core 2.21 | install 5.0.0 from Git (start of the course) |
| `Could not match supplied host pattern` | the plugin finds no state in the current directory | run Ansible in the Terraform directory, or set `project_path` |
| `no such identity` | relative key path, Ansible run from elsewhere | `abspath()` on the key path |
| `Run 'systemctl daemon-reload' to reload units` | the unit changed on disk, systemd keeps the old one | `daemon_reload: true` in `systemd_service` |
| `changed=1` on every run | the task does not describe a stable state | a module that compares the state, like `copy` |
