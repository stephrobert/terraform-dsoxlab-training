terraform {
  required_version = ">= 1.8"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }

    # ??? Il manque ici la declaration du provider INTEGRE `terraform`, dont
    #     une fonction produit local.tfvars_rendu. Sans elle, l'appel echoue
    #     sur « Unknown provider function ».
  }
}
