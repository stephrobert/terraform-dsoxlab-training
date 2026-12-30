# Level B exam: operating the state

This exam closes level B of the Terraform course. It is not a lesson: on a new
scenario, it measures four skills worked in the State, Environments and
Automate modules.

| Skill | What is checked |
| --- | --- |
| `state` | another run's lock is waited for, never forced; a backup precedes every write |
| `refactor` | the incident is repaired without recreating any machine, production plan at 0 |
| `environment` | `dev` and `prod` have distinct states; a change on dev leaves prod untouched |
| `automate` | `chaine.sh` returns 0, 2 or 1, never prompts, applies the reviewed plan |

Workstation prerequisites: Terraform 1.17, libvirt (`qemu:///system`) and Incus,
as for the First infrastructures labs. The preparation downloads the cloud image
and the S3 store the first time, with verified checksums.

The S3 store runs in an Incus instance, `tfexam-s3`, that the preparation
launches from the `images:debian/13` image and plugs into the `incusbr0` bridge.
Incus must therefore be initialised, and usable without `sudo`:

```bash
sudo usermod -aG incus-admin $USER   # then open a new session
incus admin init --minimal           # creates the incusbr0 bridge and the default storage
incus network show incusbr0          # the bridge exists
```

The workstation must reach the instance on port 8333. If the preparation stops
at "Attendre l'API S3", its message says whether SeaweedFS did not start in the
instance, or a workstation firewall filters `incusbr0`, and shows the service
log.

This exam also requires a `dsoxlab` that plays the `setup.yaml` of a
`shell` lab: that is what builds the ground (dsoxlab issue #298). With an
earlier version, `dsoxlab run` leaves an empty working directory, and
nothing says why.

The mission is in `dsoxlab challenge`.
