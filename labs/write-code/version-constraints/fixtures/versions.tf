terraform {
  # ??? : contraindre Terraform a AU MOINS 1.15.0. La contrainte du bloc
  # terraform est forcement un LITTERAL (aucune variable, aucun local n'y est
  # accepte : « Variables not allowed »).
  required_version = ???

  required_providers {
    local = {
      source = "hashicorp/local"
      # ??? : la version 2.5.1 du provider local, et aucune autre.
      version = ???
    }
    random = {
      source = "hashicorp/random"
      # ??? : toute la serie 3 a partir de 3.6, corrections comprises, mais
      # JAMAIS une 4.
      version = ???
    }
  }
}
