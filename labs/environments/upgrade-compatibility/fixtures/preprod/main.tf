module "coffre" {
  source = "git::file://__DEPOT__/coffre.git?ref=v1.0.0"
  nom    = "facturation-preprod"
}

resource "random_id" "suffixe" {
  byte_length = 4
}

resource "vault_token" "service" {
  display_name = "facturation-${random_id.suffixe.hex}"
  policies     = [module.coffre.politique]
  ttl          = "720h"
}
