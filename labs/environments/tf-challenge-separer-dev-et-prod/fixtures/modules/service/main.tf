# Module partagé du service. Il ne sait rien de l'environnement qui l'appelle :
# tout arrive par ses variables. Rien à modifier ici.

terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

variable "environnement" {
  type = string
}

variable "instances" {
  type = number
}

variable "memoire_mo" {
  type = number
}

variable "domaine" {
  type = string
}

variable "dossier" {
  description = "Dossier où écrire la configuration, un sous-dossier par environnement."
  type        = string
}

resource "random_pet" "nom" {
  prefix = var.environnement
}

resource "local_file" "conf" {
  filename        = "${var.dossier}/${var.environnement}/service.conf"
  file_permission = "0644"
  content         = <<-EOT
    service = ${random_pet.nom.id}
    instances = ${var.instances}
    memoire_mo = ${var.memoire_mo}
    domaine = ${var.domaine}
  EOT
}

output "nom" {
  value = random_pet.nom.id
}
