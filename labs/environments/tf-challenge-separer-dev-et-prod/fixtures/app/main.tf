# Une seule configuration pour tous les environnements : le workspace choisit
# les valeurs. dev et prod partagent ce dossier, ce code et ce backend.

terraform {
  required_version = ">= 1.15.0"
}

variable "tailles" {
  type = map(object({
    instances  = number
    memoire_mo = number
  }))
  default = {
    dev     = { instances = 1, memoire_mo = 512 }
    prod    = { instances = 3, memoire_mo = 2048 }
    recette = { instances = 1, memoire_mo = 256 }
  }
}

module "service" {
  source = "../modules/service"

  environnement = terraform.workspace
  instances     = var.tailles[terraform.workspace].instances
  memoire_mo    = var.tailles[terraform.workspace].memoire_mo
  domaine       = "plateforme.lab"
  dossier       = "${path.root}/../sorties"
}
