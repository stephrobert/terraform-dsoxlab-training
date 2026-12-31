# Challenge: run a playbook on the VM Terraform creates

**Exam objective: 1e (read the state to know what is really managed), supported by 2e (consume configuration values).**

## The starting point

`challenge/work` holds a virtual machine that is already described, but that Ansible does not know yet.

Complete files, do not edit them: `versions.tf`, `variables.tf`, `cloud-init.cfg` and `network-config.cfg`.

In `main.tf`, the disk, the cloud-init and the VM are provided. The end of the file holds a `???`: that is where you declare the inventory. `inventory.yml` and `playbook.yml` do not exist, you write them.

The lab's SSH key pair does not exist either. Generate it in `challenge/work` under the name `cle_lab` (the public file will be called `cle_lab.pub`).

## The objective

Have Terraform create a VM, make it known to Ansible through the state, then run a playbook on it that publishes a web page.

## The requirements

1. A VM named `vitrine` is running, created by `terraform apply`, and answers over SSH with the lab key.
2. The state holds an inventory group `pages` and a host `vitrine` that belongs to that group.
3. The host declares the VM address (the one cloud-init sets on it, never copied), the user `operateur`, the **absolute** path of the private key and the SSH options that skip the host key check.
4. The inventory plugin `cloud.terraform.terraform_provider`, configured in `inventory.yml`, lists the VM in the group `pages`.
5. A playbook `playbook.yml`, targeting the group `pages`, runs on the VM without failure.
6. After the playbook, a systemd service named `vitrine-page` is running on the VM and starts at boot.
7. That service serves, on port 8080, a page that contains the host name as the inventory names it.
8. A second run of the playbook changes nothing.
9. After `terraform destroy`, the state is empty, libvirt no longer knows the VM and the inventory no longer lists the host.

## The heart of the matter

Terraform and Ansible only talk through the state. What matters is what each tool knows about the other.

| | Terraform | Ansible |
| --- | --- | --- |
| It knows | the VM, its address, its disk | the inventory hosts and their variables |
| It ignores | what the playbook does | how the VM was created |
| The link | `ansible_host` in the state | the plugin that reads that state |

Two traps decide the result. An address copied by hand into the host is right today and wrong the day the variable changes. A relative key path works from Terraform's directory and fails as soon as Ansible is started from elsewhere.

## Validation

```bash
dsoxlab check first-infra-ansible
```

The test creates the VM, waits for it to answer, then reads the structured state (`terraform show -json`), the inventory (`ansible-inventory --list`) and the VM itself (service, page). It replays the playbook to check it no longer changes anything, then destroys the VM. Allow about a minute.

Prerequisites: libvirt reachable at `qemu:///system`, the `default` pool and network, the cloud image `/var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img`, ansible-core 2.21.7 and the `cloud.terraform` 5.0.0 collection. The lab course gives the commands.
