variable "prefixe" {
  description = "Préfixe de tout ce que l'atelier crée sur l'hôte libvirt."
  type        = string
}

variable "passerelle" {
  description = "Adresse de l'hôte sur le réseau de l'atelier."
  type        = string
}

variable "masque" {
  description = "Masque du réseau de l'atelier."
  type        = string
}

variable "dhcp_debut" {
  description = "Première adresse distribuée par le DHCP."
  type        = string
}

variable "dhcp_fin" {
  description = "Dernière adresse distribuée par le DHCP."
  type        = string
}

variable "image_de_base" {
  description = "Image cloud en lecture seule, dont le disque de la VM est une copie sur écriture."
  type        = string
}

variable "cle_publique" {
  description = "Clé publique du compte deploiement."
  type        = string
}
