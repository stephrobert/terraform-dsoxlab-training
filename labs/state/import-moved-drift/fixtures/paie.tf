# Contrat de gestion de la paie, écrit d'après la documentation de l'équipe.
# Le montage, son secret et sa politique existent déjà dans Vault : ils ont été
# créés à la main, avant Terraform.
module "paie" {
  source = "./modules/coffre"
  chemin = "paie"
}

resource "vault_policy" "paie_lecture" {
  name   = "paie-lecture"
  policy = file("${path.module}/politiques/paie-lecture.hcl")
}
