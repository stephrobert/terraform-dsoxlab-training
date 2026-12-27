# FOURNI, complet, a ne pas modifier.
#
# Cinq ressources, une seule variable.

variable "etiquette" {
  type        = string
  description = "Marque portee par toutes les ressources du projet."
}

resource "terraform_data" "configuration" {
  input = var.etiquette
}

resource "terraform_data" "jeton" {
  triggers_replace = [var.etiquette]
  input            = var.etiquette
}

resource "local_file" "rapport" {
  content  = "etiquette : ${var.etiquette}\n"
  filename = "${path.module}/rapport.txt"
}

resource "random_string" "cle" {
  length  = 10
  special = false

  keepers = {
    etiquette = var.etiquette
  }
}

resource "null_resource" "empreinte" {
  triggers = {
    etiquette = var.etiquette
  }
}
