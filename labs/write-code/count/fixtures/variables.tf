variable "sites" {
  type        = list(string)
  description = "Les sites a materialiser, un fichier par site."
  default     = ["intranet", "extranet", "wiki"]
}

variable "runners" {
  type        = number
  description = "Nombre de runners interchangeables a generer."
  default     = 3
}

variable "audit" {
  type        = bool
  description = "Genere (ou non) le fichier audit optionnel."
  default     = false
}
