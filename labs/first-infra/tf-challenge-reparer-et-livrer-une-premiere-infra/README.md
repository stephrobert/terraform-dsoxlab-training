# Repair a failed apply and deliver a first infrastructure

Challenge of the **First infrastructures** module. It applies the gestures of
the module to a real KVM machine: virtual network, libvirt VM, variables, an
Ansible inventory produced by Terraform, and recovery after a failed apply.
Six checks, pass mark 70, no hint.

| | |
|---|---|
| Workstation | Terraform 1.17 and libvirt (`qemu:///system`), as for the labs of the module; `ansible-playbook` on the PATH |
| Resources | one 768 MiB VM and an isolated network, with a random prefix |
| Duration | about 45 minutes |
| Related page | [Challenge: repair and deliver a first infrastructure](https://www.stephane-robert.info/en/docs/infra-as-code/provisionnement/terraform/challenges/repair-and-deliver-a-first-infrastructure/#put-it-into-practice) |

`dsoxlab run` prepares the ground: it downloads the Ubuntu 24.04 image the
first time (checksum verified), then replays the colleague's apply, which
fails. `dsoxlab clean` removes everything that carries the challenge prefix.

```bash
dsoxlab run    tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab check  tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab submit tf-challenge-reparer-et-livrer-une-premiere-infra
dsoxlab clean  tf-challenge-reparer-et-livrer-une-premiere-infra
```

The brief is in `dsoxlab challenge`.
