variable "cible" {
  description = "Environnement cible. Seuls dev, staging et prod ont un sens ici."
  type        = string
  default     = "prod"
}

variable "edition" {
  description = "Révision fonctionnelle. La faire bouger doit forcer un remplacement."
  type        = number
  default     = 1
}

variable "message" {
  description = "Contenu du registre applicatif."
  type        = string
  default     = "v1"
}

variable "permissions" {
  description = "Permissions POSIX du registre, au format octal sur quatre chiffres."
  type        = string
  default     = "0644"
}
