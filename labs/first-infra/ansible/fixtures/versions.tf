# Fourni, complet. Les deux providers sont épinglés sur les versions mesurées
# pour ce lab : un `~>` laisserait passer une série dont le schéma a changé.

terraform {
  required_version = ">= 1.11.0"

  required_providers {
    libvirt = {
      source  = "dmacvicar/libvirt"
      version = "0.9.9"
    }
    ansible = {
      source  = "ansible/ansible"
      version = "1.5.2"
    }
  }
}

provider "libvirt" {
  uri = "qemu:///system"
}
