resource "libvirt_network" "atelier" {
  name      = "${var.prefixe}-reseau"
  autostart = false

  forward = {
    mode = "nat"
  }

  ips = [{
    address = var.passerelle
    netmask = var.masque
    dhcp = {
      ranges = [{
        start = var.dhcp_debut
        end   = var.dhcp_fin
      }]
    }
  }]
}

resource "libvirt_volume" "disque" {
  name          = "${var.prefixe}-vm.qcow2"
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

# Essai de la semaine dernière, pour voir si un second disque passait.
resource "libvirt_volume" "brouillon" {
  name          = "${var.prefixe}-brouillon.qcow2"
  pool          = "default"
  capacity      = 1
  capacity_unit = "GiB"

  target = {
    format = { type = "qcow2" }
  }
}

resource "libvirt_cloudinit_disk" "init" {
  name      = "${var.prefixe}-init"
  user_data = <<-EOF
    #cloud-config
    users:
      - name: deploiement
        shell: /bin/bash
        sudo: ALL=(ALL) NOPASSWD:ALL
        ssh_authorized_keys:
          - ${var.cle_publique}
  EOF
  meta_data = <<-EOF
    instance-id: ${var.prefixe}-vm
    local-hostname: ${var.prefixe}-vm
  EOF
}

resource "libvirt_volume" "cloudinit" {
  name   = "${var.prefixe}-init.iso"
  pool   = "default"
  create = { content = { url = libvirt_cloudinit_disk.init.path } }
}

resource "libvirt_domain" "vm" {
  name        = "${var.prefixe}-vm"
  type        = "kvm"
  memory      = 2048
  memory_unit = "MiB"
  vcpu        = 1
  running     = true

  os = {
    type = "hvm"
  }

  devices = {
    disks = [
      {
        device = "disk"
        source = { file = { file = libvirt_volume.disque.path } }
        target = { dev = "vda", bus = "virtio" }
        driver = { name = "qemu", type = "qcow2" }
      },
      {
        device = "cdrom"
        source = { volume = { pool = libvirt_volume.cloudinit.pool, volume = libvirt_volume.cloudinit.name } }
        target = { dev = "sda", bus = "sata" }
      },
    ]
    interfaces = [{
      model       = { type = "virtio" }
      source      = { network = { network = "atelier-reseau" } }
      wait_for_ip = { timeout = 180, source = "lease" }
    }]
  }
}
