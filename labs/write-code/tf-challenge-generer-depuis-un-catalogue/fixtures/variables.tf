variable "roles" {
  description = "Catalogue des rôles de serveur : actif ou non, et les paquets à installer."
  type = map(object({
    actif   = bool
    paquets = list(string)
  }))
}
