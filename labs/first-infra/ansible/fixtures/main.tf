# La machine : fournie, complète. Terraform la crée ; ce que vous écrivez la
# rend connue d'Ansible.

resource "libvirt_volume" "disque" {
  name          = "${var.nom_de_la_vm}.qcow2"
  pool          = "default"
  capacity      = 4
  capacity_unit = "GiB"

  target = {
    format = { type = "qcow2" }
  }

  backing_store = {
    path   = var.image_de_base
    format = { type = "qcow2" }
  }
}

resource "libvirt_cloudinit_disk" "init" {
  name = "${var.nom_de_la_vm}-cloud-init.iso"

  user_data = templatefile("${path.module}/cloud-init.cfg", {
    cle_publique = trimspace(file(var.cle_publique))
  })
  network_config = templatefile("${path.module}/network-config.cfg", {
    adresse_ip = var.adresse_ip
  })
  meta_data = jsonencode({
    instance-id    = var.nom_de_la_vm
    local-hostname = var.nom_de_la_vm
  })
}

resource "libvirt_domain" "vm" {
  name        = var.nom_de_la_vm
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
        source = { file = { file = libvirt_volume.disque.path } }
        target = { dev = "vda", bus = "virtio" }
      },
      {
        device    = "cdrom"
        driver    = { name = "qemu", type = "raw" }
        source    = { file = { file = libvirt_cloudinit_disk.init.path } }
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

# A compléter : l'inventaire, dans le state.
#
# Deux ressources du provider `ansible/ansible`, qui ne créent rien sur la
# machine et n'écrivent que dans le state :
#
#   - un groupe nommé `pages` ;
#   - un hôte qui porte le nom de la VM, appartient à ce groupe, et déclare ses
#     variables de connexion : l'adresse de la VM (celle que cloud-init lui
#     pose, jamais recopiée), l'utilisateur `operateur`, le chemin ABSOLU de la
#     clé privée, et les options SSH qui évitent de vérifier l'empreinte d'une
#     VM qu'on recrée à chaque essai.
???
