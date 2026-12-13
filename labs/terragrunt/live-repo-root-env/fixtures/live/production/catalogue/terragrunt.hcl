terraform {
  source = "../../../modules/message"
}

inputs = {
  filename = "${get_terragrunt_dir()}/catalogue.txt"
  content  = "bienvenue sur catalogue en production"
}
