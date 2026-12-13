# Update in place or replacement: read it in the plan

Changing a value in the code does not always have the same effect on a VM.
Terraform can modify it, or destroy a resource and build it again. The plan says
which before the apply. This course teaches you to read it as JSON, to check
afterwards what really happened, and to drop a file into the VM with cloud-init.

The course creates a VM named `carnet`, which receives a small `bonjour` script
at boot. The challenge will ask you for another VM, without cloud-init, and for
other changes.

Related lesson: [Create a VM with libvirt](https://www.stephane-robert.info/docs/infra-as-code/provisionnement/terraform/premieres-infras/vm-libvirt/) (in French)

## 🔧 Before you start

This lab creates a real virtual machine on your workstation. It needs:

- libvirt reachable at `qemu:///system`, with the `default` pool and the
  `default` network (`192.168.122.0/24`);
- the Ubuntu 24.04 cloud image in `/var/tmp/dsoxlab-images/`;
- Terraform 1.17 and `jq`, which reads JSON on the command line.

Check each point:

```bash
virsh -c qemu:///system net-list
ls /var/tmp/dsoxlab-images/
terraform version
jq --version
```

If the image is missing, download it:

```bash
mkdir -p /var/tmp/dsoxlab-images
curl -fsSL -o /var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img
```

Then start the lab from your workstation, unless it is already running in the
training workspace (TUI):

```bash
dsoxlab run first-infra-vm-libvirt
```

You are in `challenge/work`, the challenge directory. Do not touch it during the
course.

## 📚 Exercise 1: write the VM and its cloud-init

The course works in a separate directory:

```bash
mkdir ~/essai-carnet
cd ~/essai-carnet
ssh-keygen -t ed25519 -f cle_carnet -N "" -q
```

`ssh-keygen` creates the course key pair: `cle_carnet`, the private key, and
`cle_carnet.pub`, which cloud-init will install in the VM.

Create `versions.tf`. It declares the libvirt provider and the libvirt address:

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

Create `network-config.yaml`. cloud-init reads the fixed address of the VM from
it, `192.168.122.237`, with its gateway and DNS server:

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

The course will rebuild the VM several times. With a fixed address, you always
reach it at the same place. With DHCP, every fresh disk gets a new address.

Create `cloud-init.yaml`. The first part creates the `operateur` account with
your key. The second part, `write_files`, drops a script into the VM. Fill in the
blanks: the script must belong to `root` (user and group), everyone must be able
to read and run it, and only `root` can modify it.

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

**Answer:**

`owner: root:root` and `permissions: '0755'`. Keep the quotes around the mode:
exercise 8 shows why. `${cle}` is not YAML: Terraform will replace it with the
content of the public key.

Finally, create `main.tf`. It describes three resources: the VM disk, the ISO
image that carries the cloud-init configuration, and the VM itself. Fill in the
four blanks:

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

**Answer:**

`cloud-init.yaml`, `network-config.yaml`, then `path` twice. `templatefile()`
reads the file and replaces `${cle}`, `file()` reads it as is. Both disks are
attached by the path of their file.

`backing_store` makes the disk a copy of the cloud image that only stores the
differences: the image is never modified, and recreating a disk takes one
second.

## 📚 Exercise 2: create the VM

Initialise the directory:

```bash
terraform init
```

Predict: how many resources will `terraform apply` create?

```bash
terraform apply
```

Answer `yes` to the question.

**Answer:**

```text
Plan: 3 to add, 0 to change, 0 to destroy.
libvirt_cloudinit_disk.init: Creation complete after 0s [id=cd929e4fafb18b9c]
libvirt_volume.disque: Creation complete after 0s [id=/srv/vm-labs/images/carnet.qcow2]
libvirt_domain.vm: Creation complete after 1s [name=carnet]
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
```

Three: the cloud-init ISO, the disk and the VM. The ISO `id`, the disk path and
the `uuid` value differ on your machine.

## 📚 Exercise 3: prove the VM booted

Look at the VM state twice, about twenty seconds apart:

```bash
virsh -c qemu:///system dominfo carnet
```

```text
State:          running
CPU time:       0.5s
```

```text
State:          running
CPU time:       10.2s
```

Only these two lines matter here. `running` says a process exists for the VM, not
that a system has booted: a VM whose disk cannot boot is `running` too. What
tells them apart is CPU time. A VM that boots uses several seconds. A VM that
looks for a disk in vain stays around 0.3 s.

The real proof is a connection. Create `ssh.cfg`, which groups the connection
settings for the VM:

```text
Host carnet
  HostName 192.168.122.237
  User operateur
  IdentityFile cle_carnet
  StrictHostKeyChecking no
  UserKnownHostsFile /dev/null
  LogLevel ERROR
```

The last three lines avoid recording the fingerprint of a VM the course is about
to rebuild. `-F` tells `ssh` to use this file:

```bash
ssh -F ssh.cfg carnet hostname
ssh -F ssh.cfg carnet bonjour
```

```text
carnet
Bonjour depuis carnet
```

If the connection is refused, the VM is still booting: wait a few seconds and
try again.

Your turn: check the mode, owner and group of the script with `stat`. The
`%a %U %G` format prints them in that order.

**Answer:**

```bash
ssh -F ssh.cfg carnet "stat -c '%a %U %G' /usr/local/bin/bonjour"
```

```text
755 root root
```

## 📚 Exercise 4: a plan with no change

Right after an apply, the code and the VM say the same thing. The
`-detailed-exitcode` option turns the result of the plan into an exit code,
which `echo $?` prints:

```bash
terraform plan -detailed-exitcode
echo $?
```

```text
No changes. Your infrastructure matches the configuration.
0
```

`0`: nothing to do. `2` would mean a change is pending, `1` that the plan failed.
A script can test this code without reading the output.

## 📚 Exercise 5: read the plan as JSON

In `cloud-init.yaml`, change the message to `Bonjour depuis carnet, v2`. Save
the plan to a file with `-out`, then convert it to JSON:

```bash
terraform plan -detailed-exitcode -out=tfplan
echo $?
terraform show -json tfplan > plan.json
```

The code is `2`: a change is pending. The JSON lists every resource under
`resource_changes`. Print their addresses, then the planned action for each:

```bash
jq '.resource_changes[].address' plan.json
jq '.resource_changes[].change.actions' plan.json
```

Predict the three actions before reading the answer.

**Answer:**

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

Both lists come in the same order. The ISO is **replaced**: destroyed then
created again. The VM is **updated in place**, because the path of the new ISO
changes. The disk is **not touched**.

Your turn: when a resource is replaced, the `replace_paths` field names the
attribute that forced it. Print it for the three resources.

**Answer:**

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

`user_data` forces the ISO replacement. The other two resources are not
replaced, so their field is `null`.

## 📚 Exercise 6: check what the update did

Before applying, note the number and the UUID of the VM:

```bash
virsh -c qemu:///system domid carnet
virsh -c qemu:///system domuuid carnet
```

Apply the saved plan. A saved plan applies without a question:

```bash
terraform apply tfplan
```

```text
Apply complete! Resources: 1 added, 1 changed, 1 destroyed.
```

Run both `virsh` commands again. Predict: what has changed?

**Answer:**

The number changed, the UUID did not. The number (`domid`) is given at every
start: the update restarted the VM. The UUID is the identity of the VM, and an
update in place keeps it. The UUID is what you compare to know whether a machine
was replaced.

Wait about thirty seconds for the VM to restart. Predict: which message does
`bonjour` print now?

```bash
ssh -F ssh.cfg carnet bonjour
```

**Answer:**

```text
Bonjour depuis carnet
```

The old message. The new ISO is attached, but cloud-init does not replay
`write_files` on a machine where it already ran it. Its log says so:

```bash
ssh -F ssh.cfg carnet "sudo grep -o 'config-write_files already ran.*' /var/log/cloud-init.log"
```

```text
config-write_files already ran (freq=once-per-instance)
```

`-o` prints only the part of the line that matches the pattern.
`once-per-instance`: once per machine. The plan told the truth, the VM was
indeed modified, but that is not enough to apply the new configuration.

## 📚 Exercise 7: start again from a fresh VM

cloud-init records what it did **on the disk**. To make it replay everything,
you need a fresh disk. The `-replace` option asks Terraform to replace a resource
even though its code has not changed. Try it on the disk alone first, and note
the VM number before and after:

```bash
virsh -c qemu:///system domid carnet
terraform apply -replace=libvirt_volume.disque
```

Read the plan before answering `yes`.

```text
  # libvirt_domain.vm will be updated in-place
  # libvirt_volume.disque will be replaced, as requested
Plan: 1 to add, 1 to change, 1 to destroy.
```

The disk is replaced on request (`as requested`), and the VM is to be modified.
Predict: will the VM restart on the fresh disk?

**Answer:**

```text
Apply complete! Resources: 1 added, 0 changed, 1 destroyed.
```

No. Look at the summary: `0 changed`, although the plan announced a change. The
fresh disk has the same name as the old one, so the same path: when it applies,
the provider finds nothing to change in the VM. `virsh domid carnet` returns the
same number as before, and `bonjour` still prints the old message. The VM still
runs on the old disk, deleted but still open.

The plan is a forecast, the apply summary says what was done. To really start
from scratch, replace the disk **and** the VM:

```bash
terraform apply -replace=libvirt_volume.disque -replace=libvirt_domain.vm
```

```text
  # libvirt_domain.vm will be replaced, as requested
  # libvirt_volume.disque will be replaced, as requested
Plan: 2 to add, 0 to change, 2 to destroy.
Apply complete! Resources: 2 added, 0 changed, 2 destroyed.
```

Wait about thirty seconds, then:

```bash
ssh -F ssh.cfg carnet bonjour
terraform output uuid
```

```text
Bonjour depuis carnet, v2
```

The new message is there, and the UUID has changed: this is another machine.
Everything that was on the old one is lost.

## 📚 Exercise 8: a mode written without quotes

In `cloud-init.yaml`, write the mode without a leading zero and without quotes:

```yaml
    permissions: 755
```

Start again from a fresh VM so that cloud-init applies it, then run the script:

```bash
terraform apply -replace=libvirt_volume.disque -replace=libvirt_domain.vm
ssh -F ssh.cfg carnet bonjour
```

This time the plan replaces all three resources: the ISO changes too. Predict:
does the script run?

**Answer:**

```text
/bin/sh: 0: cannot open /usr/local/bin/bonjour: Permission denied
```

No. Look at the mode it received:

```bash
ssh -F ssh.cfg carnet "stat -c '%a %A' /usr/local/bin/bonjour"
```

```text
1363 --wxrw--wt
```

Without a leading zero, YAML reads `755` as a decimal number. cloud-init takes it
as a mode, and 755 in decimal is 1363 in octal: nobody may read the script any
more. A mode written `0755`, with the zero, is read as octal and arrives right.
Quotes remove any doubt.

Your turn: fix the mode, start again from a fresh VM, and check that `stat`
prints `755` again.

**Answer:**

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

## 🧹 Cleanup

Destroy the course VM. Predict how many resources are destroyed:

```bash
terraform destroy
```

Answer `yes`.

**Answer:**

```text
Destroy complete! Resources: 3 destroyed.
```

Then remove the practice directory. The last command counts the practice
directories left:

```bash
cd ~
rm -rf ~/essai-carnet
ls -d ~/essai-* 2>/dev/null | wc -l
```

```text
0
```

Leave the lab session and reset the lab. `dsoxlab reset` copies the starting
files of the challenge back into `challenge/work`. It asks you to confirm:
answer `y`.

```bash
exit
dsoxlab reset first-infra-vm-libvirt
dsoxlab check first-infra-vm-libvirt
```

```text
╭─ Result: first-infra-vm-libvirt ──╮
│  0 / 100 pts                      │
│  ░░░░░░░░░░░░░░░░░░░░  0/7 tests  │
╰───────────────────────────────────╯
```

0 out of 7: that is the expected result. The challenge is waiting for you,
untouched.

## 🎯 The challenge

Your turn, on your own this time: describe another VM, then predict from the plan
which changes keep it and which replace it.

```bash
dsoxlab run first-infra-vm-libvirt
dsoxlab challenge first-infra-vm-libvirt
```

## Troubleshooting

| Symptom | Cause | What to do |
|---|---|---|
| `Volume Creation Failed ... exists already` | a volume with that name already exists in the pool | change the disk name, or remove the old volume |
| `No route to host` right after an apply | the VM is still booting | wait a few seconds, then try again |
| `No route to host` that lasts, VM on DHCP | an update of the domain changed the MAC address, and Ubuntu ties its network to the MAC of the first boot | a fixed address in `network_config`, as in this course |
| `bonjour` keeps the old message | cloud-init does not replay `write_files` | `-replace` on the disk **and** the VM |
| `0 changed` although the plan announced `1 to change` | the replaced disk keeps the same path | `-replace` on the disk **and** the VM |
| `Permission denied` on the script | mode written without a zero or quotes | `permissions: '0755'` |
