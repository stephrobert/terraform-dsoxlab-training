# La stack « plateforme » : elle publie ce dont les environnements ont besoin.

terraform {
  required_version = ">= 1.15.0"

  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

resource "random_pet" "zone" {
  length = 2
}

resource "random_password" "admin" {
  length  = 20
  special = false
}

output "domaine" {
  value = "${random_pet.zone.id}.lab"
}

output "mot_de_passe_admin" {
  value     = random_password.admin.result
  sensitive = true
}
