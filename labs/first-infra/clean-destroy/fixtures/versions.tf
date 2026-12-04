# Fourni, complet. Aucun cloud, aucune VM, aucun appel reseau : tout est
# deterministe et rejouable.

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
