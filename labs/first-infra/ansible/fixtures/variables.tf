# Fourni, complet.

variable "nom_de_la_vm" {
  description = "Nom de la VM, repris comme nom d'hôte dans l'inventaire."
  type        = string
  default     = "vitrine"
}

variable "adresse_ip" {
  description = "Adresse fixe de la VM sur le réseau libvirt default."
  type        = string
  default     = "192.168.122.233"
}

variable "image_de_base" {
  description = "Image cloud Ubuntu, jamais modifiée : le disque de la VM en est un dérivé."
  type        = string
  default     = "/var/tmp/dsoxlab-images/noble-server-cloudimg-amd64.img"
}

variable "cle_publique" {
  description = "Clé publique SSH que cloud-init autorise sur la VM."
  type        = string
  default     = "cle_lab.pub"
}

variable "cle_privee" {
  description = "Clé privée SSH qu'Ansible utilise pour se connecter."
  type        = string
  default     = "cle_lab"
}
