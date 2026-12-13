terraform {
  source = "../../../modules/message"
}

inputs = {
  filename = "${get_terragrunt_dir()}/panier.txt"
  content  = "bienvenue sur panier en recette"
}
