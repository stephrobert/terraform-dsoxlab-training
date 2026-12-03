variable "service" {
  description = "Le service à décrire, tel que l'équipe le déclare"
  type = object({
    nom           = string
    plage         = string
    environnement = string
    contact       = optional(string)
  })
}
