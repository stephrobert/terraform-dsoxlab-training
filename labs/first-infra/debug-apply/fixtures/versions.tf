# Fourni, complet. Aucun cloud, aucune VM, aucun acces reseau : l'echec est
# DETERMINISTE et se reproduit a l'identique sur n'importe quel poste.

terraform {
  required_version = ">= 1.11.0"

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
