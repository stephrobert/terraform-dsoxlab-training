module "montage" {
  source = "git::file://__DEPOT__/montage.git?ref=v1.0.0"
  nom    = "cours-qualif"
}

resource "random_id" "suffixe" {
  byte_length = 4
}

resource "vault_token" "lecture" {
  display_name = "cours-${random_id.suffixe.hex}"
  policies     = [module.montage.politique]
  ttl          = "24h"
}
